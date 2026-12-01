"""Walidacja jakości danych bazy żywności (S-110).

Sprawdza wartości wszystkich wariantów produktów – zmierzone z USDA i wyliczone dla obróbki
termicznej (S-106) – i zapisuje raport `docs/data/quality_report.md`:

- energia a makroskładniki: kcal liczone współczynnikami Atwatera z białka, tłuszczu, węglowodanów
  (ogółem, „by difference”) i alkoholu; odchylenie od kcal w bazie powyżej 15% = do przeglądu.
  Współczynniki specyficzne dla produktu z USDA (`food_calorie_conversion_factor.csv`) – tymi USDA
  liczy energię w SR Legacy; wariant wyliczony bierze współczynniki swojego wariantu bazowego.
  Gdy USDA ich nie podaje – ogólne 4 / 9 / 4 kcal/g. Alkohol zawsze 7 kcal/g.
- braki wartości: per składnik odżywczy i per kategoria, oraz warianty bez żadnych wartości,
- outliery w kategorii: zmodyfikowany z-score (mediana i MAD, Iglewicz i Hoaglin) w grupie
  kategoria × wariant obróbki – wynik informacyjny, do przejrzenia.

Oznaczenia nie są błędem skryptu: kod wyjścia 1 tylko wtedy, gdy nie da się wczytać danych.

Uruchomienie: `make quality` (wymaga danych z `make fetch-usda` i `mapping.csv`).
"""

from __future__ import annotations

import statistics
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

import cooking
from build_sr_wide import RAW_DIR
from categories import CategoriesError, load_categories
from cooking import CookingError, CookingResult, Variant
from fetch_usda import REPO_ROOT
from nutrients import Nutrient

QUALITY_REPORT = REPO_ROOT / "docs" / "data" / "quality_report.md"
CALORIE_FACTOR_FILE = "food_calorie_conversion_factor.csv"
CONVERSION_FACTOR_FILE = "food_nutrient_conversion_factor.csv"

ENERGY = "energy_kcal"
PROTEIN = "protein_g"
FAT = "total_lipid_fat_g"
CARBOHYDRATE = "carbohydrate_by_difference_g"
ALCOHOL = "alcohol_ethyl_g"

# Odchylenie kcal od sumy z makroskładników, powyżej którego wariant idzie do przeglądu
KCAL_TOLERANCE = 0.15
# Poniżej tej energii (kcal/100 g) próg jest bezwzględny: 15% z 10 kcal = 1,5 kcal –
# inaczej produkty prawie bez energii (sól, woda, przyprawy) dawałyby duże odchylenia względne
KCAL_TOLERANCE_FLOOR = 10.0
ALCOHOL_KCAL_PER_G = 7.0

# Outliery: składniki z minimalnym MAD, próg |z| i minimalna liczebność grupy kategoria × wariant
# obróbki. Minimalny MAD (kcal albo g na 100 g) chroni przed grupami o prawie identycznych
# wartościach (np. węglowodany w mięsie ≈ 0), w których każda drobna różnica dawałaby duże |z|
OUTLIER_MIN_MAD = {ENERGY: 20.0, PROTEIN: 2.0, FAT: 2.0, CARBOHYDRATE: 2.0}
OUTLIER_Z = 3.5
OUTLIER_MIN_GROUP = 5
# Stała zmodyfikowanego z-score: MAD rozkładu normalnego = 0,6745 σ
MAD_SCALE = 0.6745

USDA_SOURCE_PREFIX = "usda_sr_legacy:"


class QualityError(Exception):
    """Danych do walidacji nie da się wczytać."""


# --- Współczynniki Atwatera ---


@dataclass(frozen=True)
class AtwaterFactors:
    """Współczynniki energii (kcal/g) białka, tłuszczu i węglowodanów; `source`: usda / ogólne."""

    protein: float
    fat: float
    carbohydrate: float
    source: str


GENERAL_FACTORS = AtwaterFactors(4.0, 9.0, 4.0, "ogólne")


def _float(text: str | None) -> float | None:
    return float(text) if text not in (None, "") else None


def load_calorie_factors(raw_dir: Path = RAW_DIR) -> dict[int, AtwaterFactors]:
    """Współczynniki specyficzne USDA SR Legacy według `fdc_id`.

    Brak jednego współczynnika w USDA = współczynnik ogólny dla tego makroskładnika
    (źródło „usda + ogólne”).
    """
    try:
        calorie = pl.read_csv(raw_dir / CALORIE_FACTOR_FILE, infer_schema_length=0)
        conversion = pl.read_csv(raw_dir / CONVERSION_FACTOR_FILE, infer_schema_length=0)
    except (OSError, pl.exceptions.PolarsError) as error:
        raise QualityError(f"brak współczynników energii USDA: {error}; make fetch-usda") from error
    joined = calorie.join(
        conversion, left_on="food_nutrient_conversion_factor_id", right_on="id", how="inner"
    )
    factors: dict[int, AtwaterFactors] = {}
    for row in joined.iter_rows(named=True):
        fdc_id = int(row["fdc_id"])
        if fdc_id in factors:
            raise QualityError(f"kilka zestawów współczynników energii dla fdc_id {fdc_id}")
        values = (
            _float(row["protein_value"]),
            _float(row["fat_value"]),
            _float(row["carbohydrate_value"]),
        )
        if all(v is None for v in values):
            continue
        protein, fat, carbohydrate = values
        factors[fdc_id] = AtwaterFactors(
            protein if protein is not None else GENERAL_FACTORS.protein,
            fat if fat is not None else GENERAL_FACTORS.fat,
            carbohydrate if carbohydrate is not None else GENERAL_FACTORS.carbohydrate,
            "usda" if None not in values else "usda + ogólne",
        )
    return factors


# --- Warianty z wartościami ---


@dataclass(frozen=True)
class VariantRecord:
    """Wariant produktu z wartościami składników (na 100 g) i rekordem USDA, z którego pochodzą."""

    variant: Variant
    flag: str
    source_fdc_id: int
    values: dict[str, float | None]


def records_from_table(variants: Sequence[Variant], table: pl.DataFrame) -> list[VariantRecord]:
    """Zamienia tabelę wartości z S-106 (format długi) na warianty z wartościami."""
    by_id = {v.variant_id: v for v in variants}
    collected: dict[int, tuple[str, str, dict[str, float | None]]] = {}
    for row in table.iter_rows(named=True):
        flag, source, values = collected.setdefault(
            row["variant_id"], (row["flag"], row["source"], {})
        )
        if (row["flag"], row["source"]) != (flag, source):
            raise QualityError(f"wariant {row['variant_id']}: różne flagi lub źródła wartości")
        values[row["nutrient"]] = row["value"]
    records: list[VariantRecord] = []
    for variant_id, (flag, source, values) in sorted(collected.items()):
        if not source.startswith(USDA_SOURCE_PREFIX):
            raise QualityError(f"wariant {variant_id}: nieznane źródło wartości {source!r}")
        records.append(
            VariantRecord(by_id[variant_id], flag, int(source[len(USDA_SOURCE_PREFIX) :]), values)
        )
    return records


# --- Energia a makroskładniki ---


def atwater_kcal(values: Mapping[str, float | None], factors: AtwaterFactors) -> float | None:
    """Energia (kcal/100 g) z makroskładników; None, gdy brakuje białka, tłuszczu albo węglowodanów.

    Brak alkoholu = 0 g (w SR Legacy podawany zwykle tylko tam, gdzie występuje).
    """
    protein, fat, carbohydrate = values.get(PROTEIN), values.get(FAT), values.get(CARBOHYDRATE)
    if protein is None or fat is None or carbohydrate is None:
        return None
    alcohol = values.get(ALCOHOL) or 0.0
    return (
        factors.protein * protein
        + factors.fat * fat
        + factors.carbohydrate * carbohydrate
        + ALCOHOL_KCAL_PER_G * alcohol
    )


@dataclass(frozen=True)
class EnergyCheck:
    """Porównanie kcal w bazie z energią policzoną współczynnikami Atwatera."""

    record: VariantRecord
    factors: AtwaterFactors
    kcal: float
    atwater: float

    @property
    def deviation(self) -> float | None:
        """Odchylenie względne (kcal − Atwater) / kcal; None przy 0 kcal."""
        return (self.kcal - self.atwater) / self.kcal if self.kcal else None

    @property
    def flagged(self) -> bool:
        """Do przeglądu: różnica ponad 15% kcal (poniżej 10 kcal – ponad 1,5 kcal)."""
        limit = KCAL_TOLERANCE * max(self.kcal, KCAL_TOLERANCE_FLOOR)
        return abs(self.kcal - self.atwater) > limit


def check_energy(
    records: Iterable[VariantRecord], factors: Mapping[int, AtwaterFactors]
) -> tuple[list[EnergyCheck], list[VariantRecord]]:
    """Sprawdzenia energii i warianty, których nie da się sprawdzić (brak kcal lub makro)."""
    checks: list[EnergyCheck] = []
    unchecked: list[VariantRecord] = []
    for record in records:
        used = factors.get(record.source_fdc_id, GENERAL_FACTORS)
        kcal = record.values.get(ENERGY)
        atwater = atwater_kcal(record.values, used)
        if kcal is None or atwater is None:
            unchecked.append(record)
        else:
            checks.append(EnergyCheck(record, used, kcal, atwater))
    return checks, unchecked


# --- Outliery w kategorii ---


@dataclass(frozen=True)
class Outlier:
    record: VariantRecord
    nutrient: str
    value: float
    median: float
    z: float
    group_size: int


def find_outliers(
    records: Iterable[VariantRecord],
    min_mad: Mapping[str, float] = OUTLIER_MIN_MAD,
    threshold: float = OUTLIER_Z,
    min_group: int = OUTLIER_MIN_GROUP,
) -> list[Outlier]:
    """Wartości odstające w grupie kategoria × wariant obróbki (zmodyfikowany z-score).

    z = 0,6745 × (x − mediana) / max(MAD, minimalny MAD składnika); grupy mniejsze niż
    `min_group` są pomijane.
    """
    groups: dict[tuple[str, str], list[VariantRecord]] = {}
    for record in records:
        key = (record.variant.category, record.variant.preparation)
        groups.setdefault(key, []).append(record)
    outliers: list[Outlier] = []
    for group in groups.values():
        for nutrient, floor in min_mad.items():
            present = [(r, v) for r in group if (v := r.values.get(nutrient)) is not None]
            if len(present) < min_group:
                continue
            median = statistics.median(v for _, v in present)
            mad = max(statistics.median(abs(v - median) for _, v in present), floor)
            for record, value in present:
                z = MAD_SCALE * (value - median) / mad
                if abs(z) > threshold:
                    outliers.append(Outlier(record, nutrient, value, median, z, len(present)))
    return outliers


# --- Braki wartości ---


def missing_by_nutrient(
    records: Sequence[VariantRecord], nutrients: Sequence[Nutrient]
) -> dict[str, int]:
    """Liczba wariantów z wartościami, którym brakuje danego składnika."""
    return {
        n.usda_column: sum(1 for r in records if r.values.get(n.usda_column) is None)
        for n in nutrients
    }


def missing_by_category(
    records: Sequence[VariantRecord], nutrients: Sequence[Nutrient]
) -> dict[tuple[str, str], int]:
    """Liczba braków (kod kategorii, kolumna składnika) wśród wariantów z wartościami."""
    result: dict[tuple[str, str], int] = {}
    for record in records:
        for n in nutrients:
            if record.values.get(n.usda_column) is None:
                key = (record.variant.category, n.usda_column)
                result[key] = result.get(key, 0) + 1
    return result


@dataclass(frozen=True)
class MissingVariant:
    variant: Variant
    reason: str


def variants_without_values(
    cooking_result: CookingResult, records: Sequence[VariantRecord]
) -> list[MissingVariant]:
    """Warianty z listy produktów bez żadnych wartości, z powodem."""
    with_values = {r.variant.variant_id for r in records}
    skipped = {s.variant.variant_id: s.reason for s in cooking_result.skipped}
    return [
        MissingVariant(v, skipped.get(v.variant_id, "brak rekordu USDA w mapping.csv"))
        for v in cooking_result.variants
        if v.variant_id not in with_values
    ]


# --- Wynik i raport ---


@dataclass
class QualityResult:
    variants: list[Variant]
    nutrients: list[Nutrient]
    records: list[VariantRecord]
    energy: list[EnergyCheck]
    unchecked: list[VariantRecord]
    missing_variants: list[MissingVariant]
    outliers: list[Outlier]
    # kod kategorii → polska nazwa, w kolejności z categories.yaml
    categories: dict[str, str] = field(default_factory=dict)
    report: str = ""

    @property
    def flagged_energy(self) -> list[EnergyCheck]:
        return [c for c in self.energy if c.flagged]


def validate(
    cooking_result: CookingResult,
    table: pl.DataFrame,
    factors: Mapping[int, AtwaterFactors],
    categories: Mapping[str, str],
) -> QualityResult:
    """Wszystkie kontrole jakości na wartościach wariantów."""
    records = records_from_table(cooking_result.variants, table)
    energy, unchecked = check_energy(records, factors)
    return QualityResult(
        variants=list(cooking_result.variants),
        nutrients=list(cooking_result.nutrients),
        records=records,
        energy=energy,
        unchecked=unchecked,
        missing_variants=variants_without_values(cooking_result, records),
        outliers=find_outliers(records),
        categories=dict(categories),
    )


def _number(value: float | None, digits: int = 1) -> str:
    """Liczba bez zbędnych zer; brak wartości = „–”."""
    if value is None:
        return "–"
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _percent(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "–"


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _factors_text(factors: AtwaterFactors) -> str:
    return (
        f"{_number(factors.protein, 2)} / {_number(factors.fat, 2)} / "
        f"{_number(factors.carbohydrate, 2)} ({factors.source})"
    )


def render_report(result: QualityResult) -> str:
    """Raport Markdown z wynikami kontroli."""
    names = {n.usda_column: n.name_pl for n in result.nutrients}
    flagged = sorted(
        result.flagged_energy,
        key=lambda c: (-abs(c.kcal - c.atwater), c.record.variant.variant_id),
    )
    by_factor_source: dict[str, int] = {}
    for check in result.energy:
        by_factor_source[check.factors.source] = by_factor_source.get(check.factors.source, 0) + 1
    calculated = sum(1 for r in result.records if r.flag == "calculated")
    per_nutrient = missing_by_nutrient(result.records, result.nutrients)
    per_category = missing_by_category(result.records, result.nutrients)
    category_codes = [
        code
        for code in result.categories
        if any(r.variant.category == code for r in result.records)
    ]
    category_sizes = {
        code: sum(1 for r in result.records if r.variant.category == code)
        for code in category_codes
    }
    incomplete = [n for n in result.nutrients if per_nutrient[n.usda_column]]
    order = list(result.categories)
    outlier_variants: dict[int, list[Outlier]] = {}
    for outlier in result.outliers:
        outlier_variants.setdefault(outlier.record.variant.variant_id, []).append(outlier)
    nutrient_order = list(OUTLIER_MIN_MAD)
    outlier_rows = sorted(
        (sorted(group, key=lambda o: nutrient_order.index(o.nutrient))
         for group in outlier_variants.values()),
        key=lambda g: (
            order.index(g[0].record.variant.category),
            g[0].record.variant.preparation,
            g[0].record.variant.variant_id,
        ),
    )  # fmt: skip

    def category_name(code: str) -> str:
        return result.categories.get(code, code)

    lines = [
        "# Jakość danych bazy żywności – raport",
        "",
        "Wygenerowane przez `make quality` (S-110) z wartości wariantów produktów "
        "(S-106: zmierzone z USDA SR Legacy i wyliczone dla obróbki termicznej) – "
        "nie edytuj ręcznie. "
        "Wartości na 100 g części jadalnej.",
        "",
        "## Podsumowanie",
        "",
        "| | Liczba |",
        "| --- | --- |",
        f"| warianty produktów na liście | {len(result.variants)} |",
        f"| z wartościami (`measured` / `calculated`) | {len(result.records)} "
        f"({len(result.records) - calculated} / {calculated}) |",
        f"| bez wartości | {len(result.missing_variants)} |",
        f"| sprawdzona energia | {len(result.energy)} |",
        f"| **energia do przeglądu (odchylenie > {KCAL_TOLERANCE:.0%})** | {len(flagged)} |",
        f"| energii nie da się sprawdzić (brak kcal lub makro) | {len(result.unchecked)} |",
        f"| składniki z brakami wartości | {len(incomplete)} z {len(result.nutrients)} |",
        f"| warianty z outlierem w kategorii (informacyjnie) | {len(outlier_rows)} |",
        "",
        "## Energia a makroskładniki (współczynniki Atwatera)",
        "",
        "Energia z makroskładników = B × białko + T × tłuszcz + W × węglowodany ogółem "
        f"+ {_number(ALCOHOL_KCAL_PER_G)} × alkohol. Współczynniki B / T / W (kcal/g) – "
        "specyficzne dla produktu z USDA SR Legacy (`food_calorie_conversion_factor.csv`; tymi "
        "USDA liczy energię), dla wariantu wyliczonego – z jego wariantu bazowego; gdy USDA ich "
        "nie podaje – ogólne 4 / 9 / 4. Węglowodany ogółem zawierają błonnik, który współczynniki "
        "specyficzne uwzględniają (np. 2,7–3,8 kcal/g dla warzyw).",
        "",
        f"Do przeglądu: |kcal − Atwater| > {KCAL_TOLERANCE:.0%} kcal; poniżej "
        f"{_number(KCAL_TOLERANCE_FLOOR)} kcal próg bezwzględny "
        f"{_number(KCAL_TOLERANCE * KCAL_TOLERANCE_FLOOR)} kcal. Odchylenie = (kcal − Atwater) / "
        "kcal. Typowe przyczyny: składnik energetyczny spoza makro (kwasy organiczne, poliole), "
        "błąd w źródle albo w przeliczeniu obróbki.",
        "",
        "| Współczynniki | Sprawdzone warianty |",
        "| --- | --- |",
        *[f"| {source} | {count} |" for source, count in sorted(by_factor_source.items())],
        "",
        f"### Do przeglądu ({len(flagged)})",
        "",
        "| variant_id | Produkt | Wariant | Kategoria | Flaga | kcal | Atwater kcal | Odchylenie "
        "| B / T / W | fdc_id |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        *[
            f"| {c.record.variant.variant_id} | {_cell(c.record.variant.name_pl)} | "
            f"{c.record.variant.preparation} | {category_name(c.record.variant.category)} | "
            f"{c.record.flag} | {_number(c.kcal)} | {_number(c.atwater)} | "
            f"{'–' if c.deviation is None else f'{c.deviation:+.0%}'} | "
            f"{_factors_text(c.factors)} | {c.record.source_fdc_id} |"
            for c in flagged
        ],
        "",
    ]
    if result.unchecked:
        lines += [
            f"### Bez sprawdzenia ({len(result.unchecked)})",
            "",
            "| variant_id | Produkt | Wariant | Brakujące wartości |",
            "| --- | --- | --- | --- |",
            *[
                f"| {r.variant.variant_id} | {_cell(r.variant.name_pl)} | "
                f"{r.variant.preparation} | "
                + ", ".join(
                    names[c]
                    for c in (ENERGY, PROTEIN, FAT, CARBOHYDRATE)
                    if r.values.get(c) is None
                )
                + " |"
                for r in result.unchecked
            ],
            "",
        ]
    lines += [
        "## Braki wartości per składnik",
        "",
        f"Wśród {len(result.records)} wariantów z wartościami; brak = `null` (zero ze źródła "
        "to wartość). Składniki bez braków pominięte.",
        "",
        "| Składnik | Jednostka | Braki | % wariantów |",
        "| --- | --- | --- | --- |",
        *[
            f"| {n.name_pl} | {n.unit} | {per_nutrient[n.usda_column]} | "
            f"{_percent(per_nutrient[n.usda_column], len(result.records))} |"
            for n in incomplete
        ],
        "",
        "## Braki wartości per kategoria",
        "",
        "Liczba wariantów bez wartości składnika w kategorii; w nagłówku – liczba wariantów "
        "kategorii z wartościami. „–” = brak braków.",
        "",
        "| Składnik | "
        + " | ".join(f"{category_name(c)} ({category_sizes[c]})" for c in category_codes)
        + " |",
        "| --- |" + " --- |" * len(category_codes),
        *[
            f"| {n.name_pl} | "
            + " | ".join(
                str(per_category[(c, n.usda_column)]) if (c, n.usda_column) in per_category else "–"
                for c in category_codes
            )
            + " |"
            for n in incomplete
        ],
        "",
        f"## Warianty bez wartości ({len(result.missing_variants)})",
        "",
        "Do uzupełnienia z drugiego źródła (Ciqual, Fineli) albo po weryfikacji mapowania (S-104); "
        "warianty obróbki – powód z S-106 ([cooking_coverage.md](cooking_coverage.md)).",
        "",
        "| Kategoria | Warianty | Bez wartości |",
        "| --- | --- | --- |",
        *[
            f"| {name} | {total} | {missing} |"
            for code, name in result.categories.items()
            if (total := sum(1 for v in result.variants if v.category == code))
            for missing in [sum(1 for m in result.missing_variants if m.variant.category == code)]
        ],
        "",
        "| variant_id | Produkt | Wariant | Kategoria | Powód |",
        "| --- | --- | --- | --- | --- |",
        *[
            f"| {m.variant.variant_id} | {_cell(m.variant.name_pl)} | {m.variant.preparation} | "
            f"{category_name(m.variant.category)} | {_cell(m.reason)} |"
            for m in result.missing_variants
        ],
        "",
        f"## Outliery w kategorii ({len(outlier_rows)} wariantów)",
        "",
        "Informacyjnie – wartość odstająca nie musi być błędem (np. awokado wśród owoców). "
        "Grupa: kategoria × wariant obróbki; zmodyfikowany z-score z = "
        f"{MAD_SCALE} × (x − mediana) / MAD, oznaczenie przy |z| > {_number(OUTLIER_Z)}. "
        "MAD nie mniejszy niż "
        + ", ".join(
            f"{_number(floor)} {'kcal' if column == ENERGY else 'g'} ({names[column].lower()})"
            for column, floor in OUTLIER_MIN_MAD.items()
        )
        + f"; pomijane grupy poniżej {OUTLIER_MIN_GROUP} wariantów. Wartości: wariant "
        "(mediana grupy, z).",
        "",
        "| Kategoria | Wariant | variant_id | Produkt | Flaga | Grupa | Odstające wartości |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *[
            f"| {category_name(g[0].record.variant.category)} | "
            f"{g[0].record.variant.preparation} | {g[0].record.variant.variant_id} | "
            f"{_cell(g[0].record.variant.name_pl)} | {g[0].record.flag} | {g[0].group_size} | "
            + "; ".join(
                f"{names[o.nutrient]} {_number(o.value)} ({_number(o.median)}, {o.z:+.1f})"
                for o in g
            )
            + " |"
            for g in outlier_rows
        ],
    ]
    return "\n".join(lines) + "\n"


# --- Uruchomienie ---


def generate() -> QualityResult:
    """Kontrole i raport z danych w repo (bez zapisu plików)."""
    try:
        cooking_result, table = cooking.generate()
        categories = {c.code: c.name_pl for c in load_categories().categories}
    except (CookingError, CategoriesError) as error:
        raise QualityError(str(error)) from error
    result = validate(cooking_result, table, load_calorie_factors(), categories)
    result.report = render_report(result)
    return result


def main() -> int:
    """Zapisuje raport jakości; kod wyjścia 1, gdy danych nie da się wczytać."""
    try:
        result = generate()
    except QualityError as error:
        print(f"Błąd: {error}", file=sys.stderr)
        return 1
    QUALITY_REPORT.write_text(result.report, encoding="utf-8", newline="\n")
    print(
        f"OK: {len(result.records)} wariantów z wartościami, energia do przeglądu "
        f"{len(result.flagged_energy)}, bez wartości {len(result.missing_variants)}, "
        f"outliery {len(result.outliers)}; zapisano {QUALITY_REPORT.name}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
