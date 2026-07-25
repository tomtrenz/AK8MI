# Paměť projektu

Tento soubor shrnuje dosavadní rozhodnutí a aktuální stav projektu pro
budoucí pokračování práce.

## Cíl projektu

Projekt řeší problém batohu 0-1 nad malou instancí s 15 předměty. Obsahuje
přesnou metodu hrubé síly, Random Search a tři profily simulovaného žíhání.
Výsledky heuristik se statisticky vyhodnocují a zobrazují v konvergenčním
grafu.

## Důležitá rozhodnutí

- Komunikace, názvy výstupů a dokumentace jsou v češtině.
- Vstupní CSV má sloupce `Id`, `Nazev`, `Objem` a `Cena`.
- Kapacita batohu je 100.
- Známé optimum není zapsané v testovacím kódu; je v `config.yaml`.
- Přesné optimum instance má cenu 177, objem 97 a ID
  `3, 4, 6, 9, 13, 15`.
- Všechny algoritmy hodnotí řešení funkcí `evaluate_solution`.
- Neplatná řešení překračující kapacitu vracejí `None`.
- FES zahrnuje každé volání účelové funkce, tedy i neplatné kandidáty.
- Random Search a všechny profily SA mají společný limit `maxFES = 10000`.
- Soused SA vzniká nezávislou inverzí každého bitu s pravděpodobností `1/n`.
- Náhodné generátory mají konfigurovatelná semínka kvůli reprodukovatelnosti.
- Typický běh pro graf je běh s konečnou cenou nejbližší mediánu.
- Směrodatná odchylka se počítá jako populační pomocí `statistics.pstdev`.
- Matplotlib používá backend `Agg` a lokální ignorovanou cache `.cache/`.
- Virtuální prostředí `.venv` je lokální a nesmí se sdílet ani verzovat.
- GitHub Actions testují Python 3.11 a 3.14 na Linuxu, Windows a macOS.

## Profily simulovaného žíhání

Profily se liší pouze koeficientem ochlazování, aby bylo možné izolovaně
porovnat jeho vliv:

| Profil | Počáteční teplota | Koeficient α | Minimum | Metropolis |
|---|---:|---:|---:|---:|
| Rychlé | 1000 | 0.95 | 0.01 | 10 |
| Vyvážené | 1000 | 0.98 | 0.01 | 10 |
| Pomalé | 1000 | 0.995 | 0.01 | 10 |

## Konvergenční graf

Výstup je `convergence.png`. Obsahuje:

- tři křivky SA,
- jednu křivku Random Search,
- horizontální čáru přesného optima,
- hybridní osu X typu `symlog`,
- lineární úsek 0–100 FES a logaritmickou část nad 100 FES,
- podrobné značky X a značky ceny po 10 bodech.

Obě heuristiky začínají v grafu bodem `(0, 0)`.

## Aktuální experiment

V `config.yaml` je aktuálně `runs: 300`. Toto nastavení bylo změněno během
práce a nemá se bez výslovného požadavku vracet na 30. Pokud je nutné přesně
splnit původní variantu zadání s 30 běhy, stačí změnit jedinou hodnotu.

Referenční výsledek posledního běhu se 300 opakováními:

| Metoda | Min | Max | Mean | Median | Std. Dev. |
|---|---:|---:|---:|---:|---:|
| SA rychlé | 156 | 177 | 176.47 | 177 | 2.69 |
| SA vyvážené | 175 | 177 | 176.99 | 177 | 0.12 |
| SA pomalé | 175 | 177 | 176.99 | 177 | 0.16 |
| Random Search | 149 | 177 | 170.75 | 173 | 7.11 |

Naměřené časy se mohou mezi počítači lišit. Odhad hrubé síly vycházel pro
limit jedné hodiny přibližně na `N = 31`.

## Ověření

```bash
python main.py
python -m unittest discover -s tests -v
```

Aktuálně existuje sedm testů. Kontrolují vstup, účelovou funkci, přesné
optimum, limity SA a RS, tři společně omezené profily a odhad výkonu.
Stejné testy spouští `.github/workflows/tests.yml` v šesti CI kombinacích.

## Pravidla pro další změny

- Algoritmické a experimentální hodnoty dávat přednostně do `config.yaml`.
- Nevkládat očekávané optimum natvrdo do testovacího nebo produkčního kódu.
- Všechny profily SA musí používat stejný `maxFES`.
- Po změně algoritmu spustit testy i celý report.
- Po změně grafu vždy vizuálně zkontrolovat `convergence.png`.
- Zachovat funkčnost na Windows, Linuxu a macOS.
