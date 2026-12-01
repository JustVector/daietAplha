"""Testy walidacji jakości danych (quality.py) – S-110.

Kontrole na sztucznych danych (energia, progi, outliery, braki), a na końcu prawdziwe dane USDA:
współczynniki energii, wynik walidacji i aktualność raportu w repo (REQUIRE_USDA=1: brak danych
to błąd, nie pominięcie).
"""

import os

import polars as pl
import pytest
import quality
from quality import (
    GENERAL_FACTORS,
    AtwaterFactors,
    EnergyCheck,
    QualityError,
    VariantRecord,
    atwater_kcal,
    check_energy,
    find_outliers,
    missing_by_category,
    missing_by_nutrient,
    records_from_table,
    variants_without_values,
)

from cooking import CookingResult, SkippedVariant, Variant
from nutrients import Nutrient

USDA_FACTORS = AtwaterFactors(2.44, 8.37, 3.57, "usda")


def _variant(variant_id: int, category: str = "vegetables", preparation: str = "surowy") -> Variant:
    return Variant(variant_id, variant_id, f"produkt {variant_id}", preparation, category, "sub", 1)


def _record(
    variant_id: int,
    values: dict[str, float | None],
    category: str = "vegetables",
    fdc_id: int = 1,
) -> VariantRecord:
    return VariantRecord(_variant(variant_id, category), "measured", fdc_id, values)


def _macros(
    kcal: float | None, protein: float, fat: float, carbohydrate: float
) -> dict[str, float | None]:
    return {
        "energy_kcal": kcal,
        "protein_g": protein,
        "total_lipid_fat_g": fat,
        "carbohydrate_by_difference_g": carbohydrate,
    }  # fmt: skip


# --- Energia a makroskładniki ---


def test_atwater_general_and_alcohol() -> None:
    values = _macros(100, 10, 5, 20) | {"alcohol_ethyl_g": 2}
    # 4×10 + 9×5 + 4×20 + 7×2 = 179
    assert atwater_kcal(values, GENERAL_FACTORS) == pytest.approx(179)


def test_atwater_specific_factors_and_missing_macro() -> None:
    # 2,44×1 + 8,37×0,2 + 3,57×10 = 39,814; brak alkoholu = 0
    assert atwater_kcal(_macros(40, 1, 0.2, 10), USDA_FACTORS) == pytest.approx(39.814)
    assert atwater_kcal({"protein_g": 1.0, "total_lipid_fat_g": 0.2}, USDA_FACTORS) is None


def test_energy_flag_at_15_percent() -> None:
    record = _record(1, {})
    ok = EnergyCheck(record, GENERAL_FACTORS, kcal=100, atwater=86)
    flagged = EnergyCheck(record, GENERAL_FACTORS, kcal=100, atwater=84)
    assert ok.deviation == pytest.approx(0.14)
    assert not ok.flagged
    assert flagged.flagged
    assert EnergyCheck(record, GENERAL_FACTORS, kcal=100, atwater=116).flagged


def test_energy_absolute_threshold_below_10_kcal() -> None:
    record = _record(1, {})
    # sól: 0 kcal i 0 z makro – bez odchylenia względnego, bez oznaczenia
    salt = EnergyCheck(record, GENERAL_FACTORS, kcal=0, atwater=0)
    assert salt.deviation is None
    assert not salt.flagged
    # 4 kcal: 1 kcal różnicy to 25%, ale poniżej progu 1,5 kcal
    assert not EnergyCheck(record, GENERAL_FACTORS, kcal=4, atwater=5).flagged
    assert EnergyCheck(record, GENERAL_FACTORS, kcal=4, atwater=6).flagged


def test_check_energy_uses_usda_factors_with_general_fallback() -> None:
    records = [
        _record(1, _macros(40, 1, 0.2, 10), fdc_id=10),  # USDA: 39,8 kcal – zgodne
        _record(2, _macros(40, 1, 0.2, 10), fdc_id=20),  # ogólne: 45,8 kcal – zgodne (14,5%)
        _record(3, _macros(18, 0, 0, 0.04), fdc_id=20),  # ocet: kwas octowy spoza makro
        _record(4, _macros(None, 1, 0, 1), fdc_id=20),  # brak kcal – bez sprawdzenia
    ]
    checks, unchecked = check_energy(records, {10: USDA_FACTORS})
    assert [c.factors.source for c in checks] == ["usda", "ogólne", "ogólne"]
    assert [c.record.variant.variant_id for c in checks if c.flagged] == [3]
    assert [r.variant.variant_id for r in unchecked] == [4]


# --- Outliery ---


def test_outliers_modified_z_score() -> None:
    fats = [0.2, 0.3, 0.4, 0.5, 0.3, 14.7]
    records = [_record(i, {"total_lipid_fat_g": f}) for i, f in enumerate(fats, start=1)]
    outliers = find_outliers(records, min_mad={"total_lipid_fat_g": 0.1})
    assert [(o.record.variant.variant_id, o.nutrient) for o in outliers] == [
        (6, "total_lipid_fat_g")
    ]
    # mediana 0,35, MAD 0,1 → z = 0,6745 × 14,35 / 0,1
    assert outliers[0].median == pytest.approx(0.35)
    assert outliers[0].z == pytest.approx(0.6745 * 14.35 / 0.1)
    assert outliers[0].group_size == 6


def test_outliers_min_mad_and_group_size() -> None:
    # węglowodany w mięsie ≈ 0: bez minimalnego MAD 1,2 g dałoby ogromne |z|
    carbs = [0.0, 0.0, 0.0, 0.1, 0.0, 1.2]
    records = [
        _record(i, {"carbohydrate_by_difference_g": c}, "meat") for i, c in enumerate(carbs, 1)
    ]
    assert find_outliers(records, min_mad={"carbohydrate_by_difference_g": 2.0}) == []
    assert len(find_outliers(records, min_mad={"carbohydrate_by_difference_g": 0.01})) == 2
    # grupa poniżej 5 wariantów jest pomijana
    assert find_outliers(records[:4], min_mad={"carbohydrate_by_difference_g": 0.01}) == []


def test_outliers_grouped_by_category_and_preparation() -> None:
    raw = [_record(i, {"protein_g": 1.0 + i / 10}) for i in range(1, 6)]
    other = VariantRecord(_variant(9, preparation="gotowany"), "measured", 1, {"protein_g": 50.0})
    assert find_outliers([*raw, other], min_mad={"protein_g": 0.1}) == []


# --- Braki wartości ---


def _nutrient(column: str, order: int) -> Nutrient:
    return Nutrient(
        usda_nutrient_id=order, usda_column=column, name_pl=column, unit="g", order=order
    )


def test_missing_by_nutrient_and_category() -> None:
    nutrients = [_nutrient("protein_g", 1), _nutrient("sugars_total_g", 2)]
    records = [
        _record(1, {"protein_g": 1.0, "sugars_total_g": None}),
        _record(2, {"protein_g": 0.0, "sugars_total_g": 0.0}),  # zero to wartość
        _record(3, {"protein_g": 20.0}, "meat"),  # brak klucza = brak wartości
    ]
    assert missing_by_nutrient(records, nutrients) == {"protein_g": 0, "sugars_total_g": 2}
    assert missing_by_category(records, nutrients) == {
        ("vegetables", "sugars_total_g"): 1,
        ("meat", "sugars_total_g"): 1,
    }


def test_variants_without_values_with_reasons() -> None:
    variants = [_variant(1), _variant(2, preparation="pieczony"), _variant(3)]
    no_record = Variant(3, 3, "produkt 3", "surowy", "vegetables", "sub", None)
    result = CookingResult(
        cooked=[],
        skipped=[SkippedVariant(variants[1], variants[0], "brak wydajności")],
        pairs=[],
        variants=[variants[0], variants[1], no_record],
        nutrients=[],
    )
    missing = variants_without_values(result, [_record(1, {})])
    assert [(m.variant.variant_id, m.reason) for m in missing] == [
        (2, "brak wydajności"),
        (3, "brak rekordu USDA w mapping.csv"),
    ]


def test_records_from_table() -> None:
    table = pl.DataFrame(
        {
            "variant_id": [1, 1, 2],
            "nutrient": ["protein_g", "energy_kcal", "protein_g"],
            "unit": ["g", "kcal", "g"],
            "value": [1.5, None, 3.0],
            "flag": ["measured", "measured", "calculated"],
            "source": ["usda_sr_legacy:100", "usda_sr_legacy:100", "usda_sr_legacy:200"],
            "factor_ref": ["", "", "R6:1"],
        }
    )
    records = records_from_table([_variant(1), _variant(2)], table)
    assert [(r.variant.variant_id, r.flag, r.source_fdc_id) for r in records] == [
        (1, "measured", 100),
        (2, "calculated", 200),
    ]
    assert records[0].values == {"protein_g": 1.5, "energy_kcal": None}
    bad = table.with_columns(pl.lit("ciqual:1").alias("source"))
    with pytest.raises(QualityError, match="nieznane źródło"):
        records_from_table([_variant(1), _variant(2)], bad)


# --- Prawdziwe dane USDA ---


@pytest.fixture(scope="module")
def generated() -> quality.QualityResult:
    try:
        return quality.generate()
    except QualityError as error:
        if os.environ.get("REQUIRE_USDA") == "1":
            raise
        pytest.skip(f"{error}; uruchom make fetch-usda")


def test_usda_calorie_factors() -> None:
    try:
        factors = quality.load_calorie_factors()
    except QualityError as error:
        if os.environ.get("REQUIRE_USDA") == "1":
            raise
        pytest.skip(str(error))
    # ziemniak surowy (Potatoes, flesh and skin, raw) – współczynniki dla ziemniaków
    assert factors[170026] == AtwaterFactors(2.78, 8.37, 4.03, "usda")
    assert all(f.source in ("usda", "usda + ogólne") for f in factors.values())


def test_quality_on_real_data(generated: quality.QualityResult) -> None:
    result = generated
    assert len(result.records) + len(result.missing_variants) == len(result.variants)
    assert len(result.energy) + len(result.unchecked) == len(result.records)
    # przy współczynnikach USDA do przeglądu idą pojedyncze warianty, nie dziesiątki
    assert len(result.flagged_energy) <= 10
    # ocet: energia z kwasu octowego, którego nie ma w makroskładnikach
    assert 633 in {c.record.variant.variant_id for c in result.flagged_energy}
    # wariant wyliczony bierze współczynniki wariantu bazowego (z rekordu USDA w źródle)
    assert any(c.record.flag == "calculated" and c.factors.source == "usda" for c in result.energy)


def test_committed_report_is_up_to_date(generated: quality.QualityResult) -> None:
    committed = quality.QUALITY_REPORT.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert committed == generated.report, "raport jakości nieaktualny – uruchom make quality"
