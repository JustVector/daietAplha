# Jakość danych bazy żywności – raport

Wygenerowane przez `make quality` (S-110) z wartości wariantów produktów (S-106: zmierzone z USDA SR Legacy i wyliczone dla obróbki termicznej) – nie edytuj ręcznie. Wartości na 100 g części jadalnej.

## Podsumowanie

| | Liczba |
| --- | --- |
| warianty produktów na liście | 636 |
| z wartościami (`measured` / `calculated`) | 564 (482 / 82) |
| bez wartości | 72 |
| sprawdzona energia | 564 |
| **energia do przeglądu (odchylenie > 15%)** | 1 |
| energii nie da się sprawdzić (brak kcal lub makro) | 0 |
| składniki z brakami wartości | 30 z 38 |
| warianty z outlierem w kategorii (informacyjnie) | 58 |

## Energia a makroskładniki (współczynniki Atwatera)

Energia z makroskładników = B × białko + T × tłuszcz + W × węglowodany ogółem + 7 × alkohol. Współczynniki B / T / W (kcal/g) – specyficzne dla produktu z USDA SR Legacy (`food_calorie_conversion_factor.csv`; tymi USDA liczy energię), dla wariantu wyliczonego – z jego wariantu bazowego; gdy USDA ich nie podaje – ogólne 4 / 9 / 4. Węglowodany ogółem zawierają błonnik, który współczynniki specyficzne uwzględniają (np. 2,7–3,8 kcal/g dla warzyw).

Do przeglądu: |kcal − Atwater| > 15% kcal; poniżej 10 kcal próg bezwzględny 1.5 kcal. Odchylenie = (kcal − Atwater) / kcal. Typowe przyczyny: składnik energetyczny spoza makro (kwasy organiczne, poliole), błąd w źródle albo w przeliczeniu obróbki.

| Współczynniki | Sprawdzone warianty |
| --- | --- |
| ogólne | 47 |
| usda | 509 |
| usda + ogólne | 8 |

### Do przeglądu (1)

| variant_id | Produkt | Wariant | Kategoria | Flaga | kcal | Atwater kcal | Odchylenie | B / T / W | fdc_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 633 | ocet spirytusowy | gotowy | inne | measured | 18 | 0.2 | +99% | 4 / 9 / 4 (ogólne) | 172237 |

## Braki wartości per składnik

Wśród 564 wariantów z wartościami; brak = `null` (zero ze źródła to wartość). Składniki bez braków pominięte.

| Składnik | Jednostka | Braki | % wariantów |
| --- | --- | --- | --- |
| Cukry | g | 83 | 15% |
| Błonnik pokarmowy | g | 9 | 2% |
| Kwasy tłuszczowe nasycone | g | 7 | 1% |
| Kwasy tłuszczowe jednonienasycone | g | 8 | 1% |
| Kwasy tłuszczowe wielonienasycone | g | 8 | 1% |
| Kwas linolenowy (18:3, głównie ALA) | g | 9 | 2% |
| Kwas eikozapentaenowy (EPA) | g | 53 | 9% |
| Kwas dokozaheksaenowy (DHA) | g | 56 | 10% |
| Kwasy tłuszczowe trans | g | 239 | 42% |
| Cholesterol | mg | 9 | 2% |
| Potas | mg | 3 | 1% |
| Magnez | mg | 3 | 1% |
| Fosfor | mg | 3 | 1% |
| Cynk | mg | 4 | 1% |
| Miedź | mg | 4 | 1% |
| Mangan | mg | 15 | 3% |
| Selen | ug | 16 | 3% |
| Witamina A (RAE) | ug | 18 | 3% |
| Witamina D (D2 + D3) | ug | 90 | 16% |
| Witamina E (alfa-tokoferol) | mg | 77 | 14% |
| Witamina K (filochinon) | ug | 91 | 16% |
| Witamina C | mg | 14 | 2% |
| Tiamina (witamina B1) | mg | 8 | 1% |
| Ryboflawina (witamina B2) | mg | 8 | 1% |
| Niacyna (witamina B3) | mg | 8 | 1% |
| Witamina B6 | mg | 10 | 2% |
| Foliany (DFE) | ug | 17 | 3% |
| Witamina B12 | ug | 17 | 3% |
| Alkohol etylowy | g | 81 | 14% |
| Kofeina | mg | 97 | 17% |

## Braki wartości per kategoria

Liczba wariantów bez wartości składnika w kategorii; w nagłówku – liczba wariantów kategorii z wartościami. „–” = brak braków.

| Składnik | warzywa (129) | owoce (48) | zboża i kasze (67) | nabiał (25) | jaja (9) | mięso (148) | ryby i owoce morza (60) | rośliny strączkowe (27) | orzechy i nasiona (26) | tłuszcze (11) | inne (14) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cukry | 11 | 4 | 10 | 1 | – | 34 | 14 | 6 | 3 | – | – |
| Błonnik pokarmowy | 1 | 2 | – | – | – | – | 5 | 1 | – | – | – |
| Kwasy tłuszczowe nasycone | 4 | 1 | 2 | – | – | – | – | – | – | – | – |
| Kwasy tłuszczowe jednonienasycone | 5 | 1 | 2 | – | – | – | – | – | – | – | – |
| Kwasy tłuszczowe wielonienasycone | 5 | 1 | 2 | – | – | – | – | – | – | – | – |
| Kwas linolenowy (18:3, głównie ALA) | 5 | 1 | 3 | – | – | – | – | – | – | – | – |
| Kwas eikozapentaenowy (EPA) | 15 | 4 | 8 | 1 | – | 14 | – | 8 | 3 | – | – |
| Kwas dokozaheksaenowy (DHA) | 15 | 4 | 8 | 1 | – | 17 | – | 8 | 3 | – | – |
| Kwasy tłuszczowe trans | – | 5 | 50 | 18 | 7 | 88 | 41 | – | 15 | 7 | 8 |
| Cholesterol | 4 | 1 | 3 | – | – | – | – | 1 | – | – | – |
| Potas | – | – | – | – | – | 3 | – | – | – | – | – |
| Magnez | – | – | – | – | – | 3 | – | – | – | – | – |
| Fosfor | – | – | – | – | – | 3 | – | – | – | – | – |
| Cynk | 1 | – | – | – | – | 3 | – | – | – | – | – |
| Miedź | 1 | – | – | – | – | 3 | – | – | – | – | – |
| Mangan | 2 | 2 | 1 | 2 | – | 4 | – | – | 1 | 3 | – |
| Selen | 3 | 3 | 1 | – | – | 3 | 5 | – | 1 | – | – |
| Witamina A (RAE) | 4 | – | 3 | – | – | 1 | 6 | 3 | 1 | – | – |
| Witamina D (D2 + D3) | – | 3 | 9 | 1 | – | 59 | 15 | – | 2 | – | 1 |
| Witamina E (alfa-tokoferol) | 13 | 2 | 5 | 1 | – | 32 | 15 | 7 | 2 | – | – |
| Witamina K (filochinon) | 12 | 4 | 9 | 1 | – | 38 | 15 | 7 | 5 | – | – |
| Witamina C | 3 | – | 4 | – | – | – | 5 | 1 | – | – | 1 |
| Tiamina (witamina B1) | – | – | – | – | – | 3 | 5 | – | – | – | – |
| Ryboflawina (witamina B2) | – | – | – | – | – | 3 | 5 | – | – | – | – |
| Niacyna (witamina B3) | – | – | – | – | – | 3 | 5 | – | – | – | – |
| Witamina B6 | – | – | – | – | – | 3 | 5 | 1 | 1 | – | – |
| Foliany (DFE) | 2 | 1 | 2 | – | – | 5 | 5 | – | 1 | – | 1 |
| Witamina B12 | 4 | – | 4 | – | – | 3 | 5 | – | 1 | – | – |
| Alkohol etylowy | 16 | 3 | 11 | 1 | – | 26 | 13 | 6 | 4 | – | 1 |
| Kofeina | 17 | 5 | 17 | 1 | – | 32 | 15 | 6 | 4 | – | – |

## Warianty bez wartości (72)

Do uzupełnienia z drugiego źródła (Ciqual, Fineli) albo po weryfikacji mapowania (S-104); warianty obróbki – powód z S-106 ([cooking_coverage.md](cooking_coverage.md)).

| Kategoria | Warianty | Bez wartości |
| --- | --- | --- |
| warzywa | 160 | 31 |
| owoce | 51 | 3 |
| zboża i kasze | 69 | 2 |
| nabiał | 39 | 14 |
| jaja | 9 | 0 |
| mięso | 153 | 5 |
| ryby i owoce morza | 72 | 12 |
| rośliny strączkowe | 32 | 5 |
| orzechy i nasiona | 26 | 0 |
| tłuszcze | 11 | 0 |
| inne | 14 | 0 |

| variant_id | Produkt | Wariant | Kategoria | Powód |
| --- | --- | --- | --- | --- |
| 13 | marchew | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 16 | burak ćwikłowy | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 17 | pietruszka (korzeń) | surowy | warzywa | brak rekordu USDA w mapping.csv |
| 18 | pietruszka (korzeń) | gotowany | warzywa | brak wariantu bazowego w USDA |
| 21 | seler korzeniowy | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 26 | pasternak | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 33 | cebula | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 34 | cebula czerwona | surowy | warzywa | brak rekordu USDA w mapping.csv |
| 57 | brukselka | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 61 | kalafior | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 65 | brokuł | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 77 | roszponka | surowy | warzywa | brak rekordu USDA w mapping.csv |
| 84 | pomidor | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 92 | papryka czerwona | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 94 | papryka czerwona | grillowany | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 98 | papryka żółta | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 103 | cukinia | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 105 | cukinia | grillowany | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 107 | bakłażan | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 109 | bakłażan | grillowany | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 112 | dynia | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 126 | kukurydza cukrowa (kolba) | grillowany | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 131 | szparagi | grillowany | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 133 | koper włoski (fenkuł) | pieczony | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 143 | szczaw | surowy | warzywa | brak rekordu USDA w mapping.csv |
| 144 | szczaw | gotowany | warzywa | brak wariantu bazowego w USDA |
| 151 | pieczarka | grillowany | warzywa | brak wydajności dla wariantu obróbki w grupie produktu |
| 154 | borowik (prawdziwek) | surowy | warzywa | brak rekordu USDA w mapping.csv |
| 155 | borowik (prawdziwek) | duszony | warzywa | brak wariantu bazowego w USDA |
| 156 | borowik (prawdziwek) | smażony | warzywa | brak wariantu bazowego w USDA |
| 160 | borowik suszony | gotowy | warzywa | brak rekordu USDA w mapping.csv |
| 162 | jabłko | pieczony | owoce | brak wydajności dla wariantu obróbki w grupie produktu |
| 178 | aronia | surowy | owoce | brak rekordu USDA w mapping.csv |
| 211 | sok z cytryny | gotowy | owoce | brak rekordu USDA w mapping.csv |
| 259 | musli | gotowy | zboża i kasze | brak rekordu USDA w mapping.csv |
| 260 | napój owsiany | gotowy | zboża i kasze | brak rekordu USDA w mapping.csv |
| 286 | kefir | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 288 | mleko zsiadłe | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 292 | skyr | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 293 | twaróg chudy | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 294 | twaróg półtłusty | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 295 | twaróg tłusty | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 297 | serek homogenizowany naturalny | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 312 | mascarpone | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 314 | halloumi | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 315 | halloumi | smażony | nabiał | brak wariantu bazowego w USDA |
| 316 | halloumi | grillowany | nabiał | brak wariantu bazowego w USDA |
| 317 | oscypek | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 318 | oscypek | grillowany | nabiał | brak wariantu bazowego w USDA |
| 319 | bryndza | gotowy | nabiał | brak rekordu USDA w mapping.csv |
| 454 | polędwica sopocka | gotowy | mięso | brak rekordu USDA w mapping.csv |
| 455 | szynka z indyka | gotowy | mięso | brak rekordu USDA w mapping.csv |
| 465 | biała kiełbasa | surowy | mięso | brak rekordu USDA w mapping.csv |
| 467 | biała kiełbasa | pieczony | mięso | brak wariantu bazowego w USDA |
| 474 | boczek wędzony | smażony | mięso | brak danych (cold_cuts): brak źródła dla smażenia boczku i wędlin – bez wyliczenia (wydajność bardzo różna od mięsa) |
| 496 | morszczuk | surowy | ryby i owoce morza | brak rekordu USDA w mapping.csv |
| 497 | morszczuk | pieczony | ryby i owoce morza | brak wariantu bazowego w USDA |
| 498 | morszczuk | smażony | ryby i owoce morza | brak wariantu bazowego w USDA |
| 509 | pstrąg wędzony | gotowy | ryby i owoce morza | brak rekordu USDA w mapping.csv |
| 531 | makrela wędzona | gotowy | ryby i owoce morza | brak rekordu USDA w mapping.csv |
| 535 | śledź solony (matjas) | gotowy | ryby i owoce morza | brak rekordu USDA w mapping.csv |
| 537 | szprot wędzony | gotowy | ryby i owoce morza | brak rekordu USDA w mapping.csv |
| 541 | makrela w sosie pomidorowym | gotowy | ryby i owoce morza | brak rekordu USDA w mapping.csv |
| 542 | paluszki rybne | pieczony | ryby i owoce morza | brak wariantu bazowego w USDA |
| 543 | paluszki rybne | smażony | ryby i owoce morza | brak wariantu bazowego w USDA |
| 544 | paluszki surimi | gotowy | ryby i owoce morza | brak rekordu USDA w mapping.csv |
| 550 | kalmary | gotowany | ryby i owoce morza | brak wydajności dla wariantu obróbki w grupie produktu |
| 576 | edamame | gotowany | rośliny strączkowe | brak wariantu bazowego w USDA |
| 578 | tofu naturalne | pieczony | rośliny strączkowe | brak wydajności dla wariantu obróbki w grupie produktu |
| 580 | tofu naturalne | grillowany | rośliny strączkowe | brak wydajności dla wariantu obróbki w grupie produktu |
| 581 | tofu wędzone | gotowy | rośliny strączkowe | brak rekordu USDA w mapping.csv |
| 583 | tempeh | smażony | rośliny strączkowe | brak wydajności dla wariantu obróbki w grupie produktu |

## Outliery w kategorii (58 wariantów)

Informacyjnie – wartość odstająca nie musi być błędem (np. awokado wśród owoców). Grupa: kategoria × wariant obróbki; zmodyfikowany z-score z = 0.6745 × (x − mediana) / MAD, oznaczenie przy |z| > 3.5. MAD nie mniejszy niż 20 kcal (energia), 2 g (białko), 2 g (tłuszcz), 2 g (węglowodany ogółem); pomijane grupy poniżej 5 wariantów. Wartości: wariant (mediana grupy, z).

| Kategoria | Wariant | variant_id | Produkt | Flaga | Grupa | Odstające wartości |
| --- | --- | --- | --- | --- | --- | --- |
| warzywa | gotowany | 2 | ziemniak | measured | 29 | Węglowodany ogółem 20 (6.7, +4.5) |
| warzywa | gotowany | 7 | batat | measured | 29 | Węglowodany ogółem 17.7 (6.7, +3.7) |
| warzywa | gotowany | 125 | kukurydza cukrowa (kolba) | measured | 29 | Węglowodany ogółem 21 (6.7, +4.8) |
| warzywa | gotowany na parze | 3 | ziemniak | measured | 7 | Węglowodany ogółem 20 (7.2, +4.3) |
| warzywa | gotowy | 89 | pomidory suszone | measured | 11 | Białko 14.1 (1.2, +4.4); Węglowodany ogółem 55.8 (9, +6.1) |
| warzywa | gotowy | 145 | oliwki zielone | measured | 11 | Tłuszcz 15.3 (0.5, +5.0) |
| warzywa | gotowy | 146 | oliwki czarne | measured | 11 | Tłuszcz 10.9 (0.5, +3.5) |
| warzywa | smażony | 38 | czosnek | calculated | 12 | Energia 274.9 (130.8, +4.9); Węglowodany ogółem 36.6 (6.7, +8.0) |
| warzywa | smażony | 138 | kiełki fasoli mung | measured | 12 | Tłuszcz 0.2 (12.6, -4.2) |
| warzywa | smażony | 150 | pieczarka | measured | 12 | Energia 26 (130.8, -3.5); Tłuszcz 0.3 (12.6, -4.1) |
| warzywa | surowy | 37 | czosnek | measured | 56 | Energia 149 (30, +4.0); Węglowodany ogółem 33.1 (6.2, +7.7) |
| warzywa | surowy | 124 | kukurydza cukrowa (kolba) | measured | 56 | Węglowodany ogółem 18.7 (6.2, +3.6) |
| owoce | surowy | 202 | awokado | measured | 37 | Energia 160 (50, +3.7); Tłuszcz 14.7 (0.3, +4.8) |
| zboża i kasze | gotowy | 258 | płatki kukurydziane | measured | 15 | Węglowodany ogółem 88 (49.6, +4.3) |
| zboża i kasze | gotowy | 280 | wafle ryżowe | measured | 15 | Węglowodany ogółem 81.5 (49.6, +3.6) |
| zboża i kasze | surowy | 256 | otręby owsiane | measured | 30 | Energia 246 (363, -3.9) |
| zboża i kasze | surowy | 257 | otręby pszenne | measured | 30 | Energia 216 (363, -5.0) |
| nabiał | gotowy | 285 | mleko w proszku | measured | 25 | Węglowodany ogółem 38.4 (4, +11.6) |
| nabiał | gotowy | 291 | jogurt owocowy | measured | 25 | Węglowodany ogółem 18.6 (4, +4.9) |
| mięso | duszony | 404 | żeberka wieprzowe | measured | 23 | Energia 397 (201, +6.6); Tłuszcz 30.3 (7.7, +4.7) |
| mięso | duszony | 411 | mięso mielone wieprzowe | calculated | 23 | Energia 355.4 (201, +5.2); Tłuszcz 28.6 (7.7, +4.3) |
| mięso | duszony | 437 | mięso mielone wołowe | calculated | 23 | Energia 373.5 (201, +5.8); Tłuszcz 29.4 (7.7, +4.5) |
| mięso | gotowany | 466 | biała kiełbasa | measured | 13 | Energia 396 (195, +5.2); Białko 13.8 (27.5, -3.9); Tłuszcz 36.2 (7.3, +4.6) |
| mięso | gotowany | 470 | parówki | measured | 13 | Białko 10.3 (27.5, -4.9) |
| mięso | gotowy | 452 | szynka gotowana | measured | 15 | Energia 164 (311, -4.7); Tłuszcz 8.8 (27.6, -5.7) |
| mięso | gotowy | 453 | szynka wędzona | measured | 15 | Energia 162 (311, -4.8); Tłuszcz 8.4 (27.6, -5.8) |
| mięso | gotowy | 456 | pierś z kurczaka wędzona (wędlina) | measured | 15 | Energia 79 (311, -7.5); Tłuszcz 0.4 (27.6, -8.3) |
| mięso | gotowy | 481 | salceson | measured | 15 | Energia 157 (311, -4.9); Tłuszcz 10.9 (27.6, -5.1) |
| mięso | grillowany | 406 | żeberka wieprzowe | calculated | 16 | Tłuszcz 29.1 (7.7, +4.1) |
| mięso | grillowany | 460 | kiełbasa śląska | calculated | 16 | Tłuszcz 34.2 (7.7, +5.1) |
| mięso | grillowany | 464 | kiełbasa wieprzowa wędzona | calculated | 16 | Tłuszcz 33.6 (7.7, +5.0) |
| mięso | grillowany | 480 | kaszanka | calculated | 16 | Energia 451.2 (196.5, +3.6); Tłuszcz 41.1 (7.7, +6.5) |
| mięso | pieczony | 401 | boczek surowy | calculated | 24 | Energia 672.7 (206, +7.1); Białko 12.1 (26.1, -3.6); Tłuszcz 68.8 (9.8, +10.0) |
| mięso | pieczony | 405 | żeberka wieprzowe | measured | 24 | Tłuszcz 30.9 (9.8, +3.6) |
| mięso | pieczony | 462 | kiełbasa wieprzowa wędzona | calculated | 24 | Tłuszcz 33.6 (9.8, +4.0) |
| mięso | pieczony | 478 | kaszanka | calculated | 24 | Energia 451.2 (206, +3.7); Tłuszcz 41.1 (9.8, +5.3) |
| mięso | smażony | 402 | boczek surowy | calculated | 22 | Energia 679.1 (218.5, +9.8); Białko 12.1 (27.4, -3.6); Tłuszcz 69.6 (10.6, +7.8) |
| mięso | smażony | 479 | kaszanka | calculated | 22 | Energia 421.1 (218.5, +4.3); Tłuszcz 38.3 (10.6, +3.7) |
| mięso | surowy | 400 | boczek surowy | measured | 35 | Energia 518 (136, +12.9); Białko 9.3 (20.1, -3.6); Tłuszcz 53 (5.5, +12.6) |
| mięso | surowy | 403 | żeberka wieprzowe | measured | 35 | Energia 277 (136, +4.8); Tłuszcz 23.4 (5.5, +4.7) |
| mięso | surowy | 410 | mięso mielone wieprzowe | measured | 35 | Energia 263 (136, +4.3); Tłuszcz 21.2 (5.5, +4.1) |
| mięso | surowy | 436 | mięso mielone wołowe | measured | 35 | Energia 254 (136, +4.0); Tłuszcz 20 (5.5, +3.8) |
| ryby i owoce morza | pieczony | 529 | makrela | measured | 13 | Energia 262 (128, +3.9); Tłuszcz 17.8 (2.6, +5.1) |
| ryby i owoce morza | smażony | 547 | krewetki | measured | 14 | Węglowodany ogółem 11.5 (0, +3.9) |
| ryby i owoce morza | surowy | 482 | łosoś | measured | 18 | Energia 208 (92.5, +3.9); Tłuszcz 13.4 (1.5, +4.0) |
| ryby i owoce morza | surowy | 528 | makrela | measured | 18 | Energia 205 (92.5, +3.8); Tłuszcz 13.9 (1.5, +4.2) |
| rośliny strączkowe | gotowany | 573 | soja (nasiona) | measured | 10 | Węglowodany ogółem 6.5 (21.9, -4.5) |
| rośliny strączkowe | gotowy | 582 | tempeh | measured | 6 | Białko 19.9 (7.9, +4.1) |
| rośliny strączkowe | gotowy | 585 | hummus | measured | 6 | Tłuszcz 17.8 (3.5, +4.7) |
| rośliny strączkowe | surowy | 561 | bób | measured | 10 | Energia 72 (349.5, -9.4); Białko 5.6 (23.2, -5.9); Węglowodany ogółem 11.7 (62, -17.0) |
| rośliny strączkowe | surowy | 572 | soja (nasiona) | measured | 10 | Białko 36.5 (23.2, +4.5); Tłuszcz 19.9 (1.3, +6.3); Węglowodany ogółem 30.2 (62, -10.7) |
| orzechy i nasiona | surowy | 605 | nasiona chia | measured | 16 | Węglowodany ogółem 42.1 (16.4, +3.5) |
| tłuszcze | gotowy | 612 | masło | measured | 11 | Energia 717 (884, -5.6); Tłuszcz 81.1 (100, -6.4) |
| tłuszcze | gotowy | 621 | margaryna | measured | 11 | Energia 713 (884, -5.8); Tłuszcz 80.2 (100, -6.7) |
| tłuszcze | gotowy | 622 | majonez | measured | 11 | Energia 680 (884, -6.9); Tłuszcz 74.8 (100, -8.5) |
| inne | gotowy | 627 | kakao (proszek) | measured | 13 | Białko 19.6 (0.4, +6.5); Tłuszcz 13.7 (0.1, +4.6) |
| inne | gotowy | 628 | czekolada gorzka (70%) | measured | 13 | Tłuszcz 42.6 (0.1, +14.4) |
| inne | gotowy | 635 | żelatyna | measured | 13 | Białko 85.6 (0.4, +28.7) |
