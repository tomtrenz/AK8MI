# Dokumentace projektu: problém batohu 0-1

## 1. Účel projektu

Projekt demonstruje a porovnává přesný a heuristické přístupy k řešení
klasického problému batohu 0-1:

1. hrubou sílu (Brute Force),
2. simulované žíhání (Simulated Annealing, SA) ve třech nastaveních,
3. náhodné hledání (Random Search, RS).

Program načítá data z CSV a parametry z YAML, provede experiment, vypíše
statistický report a uloží společný konvergenční graf.

## 2. Formulace problému

Pro každý předmět `i` je známa cena `p_i` a objem `w_i`. Rozhodovací
proměnná `x_i` nabývá hodnoty 1, pokud je předmět vybrán, jinak 0.

Cílem je maximalizovat:

```text
Σ p_i · x_i
```

při omezení:

```text
Σ w_i · x_i ≤ kapacita batohu
```

Řešení je reprezentované vektorem bitů. Pro testovací instanci je kapacita
batohu 100 a počet předmětů 15.

## 3. Vstupní data

Soubor `items.csv` obsahuje:

| Sloupec | Význam |
|---|---|
| `Id` | Jedinečný číselný identifikátor |
| `Nazev` | Čitelný název předmětu |
| `Objem` | Velikost příspěvku do kapacity |
| `Cena` | Hodnota maximalizovaná algoritmem |

Program kontroluje přítomnost všech sloupců, číselné hodnoty a neprázdný
název. Objem i cena musí být kladné.

## 4. Konfigurace

Veškeré důležité parametry jsou v `config.yaml`.

### Základní část

```yaml
capacity: 100
items_file: items.csv
```

Cesta k CSV je relativní vůči umístění konfigurace, takže program lze
spustit i z jiného pracovního adresáře.

### Referenční řešení

Sekce `expected_solution` obsahuje známé optimum malé instance. Používají ji
automatické testy; konkrétní očekávané hodnoty proto nejsou natvrdo zapsané
v testovacím kódu.

### Profily SA

Sekce `simulated_annealing_profiles` musí obsahovat přesně tři profily.
Každý profil definuje:

| Parametr | Význam |
|---|---|
| `initial_temperature` | Počáteční teplota |
| `min_temperature` | Teplota ukončující algoritmus |
| `cooling_rate` | Koeficient geometrického ochlazování α |
| `metropolis_iterations` | Počet pokusů při jedné teplotě |
| `maxFES` | Nejvyšší povolený počet ohodnocení |
| `random_seed` | Semínko pseudonáhodného generátoru |

Profily rychlé, vyvážené a pomalé mění pouze `cooling_rate`. Ostatní
parametry zůstávají shodné, takže experiment sleduje především vliv
rychlosti ochlazování.

### Experiment

```yaml
experiment:
  runs: 300
  random_search_seed: 4242
  convergence_plot: convergence.png
  brute_force_time_limit_seconds: 3600
```

Hodnota `runs` určuje počet opakování každého profilu SA i Random Search.
Pro variantu experimentu s přesně 30 běhy ji lze změnit na `30`.

## 5. Účelová funkce

Funkce `evaluate_solution` přijímá bitový vektor, seznam předmětů a
kapacitu. Vrací dvojici:

```text
(celková cena, celkový objem)
```

Pokud kombinace překročí kapacitu, vrací `None`. Stejnou účelovou funkci
používají všechny tři algoritmy.

## 6. Použité algoritmy

### 6.1 Hrubá síla

Hrubá síla projde všech `2^N` kombinací. Pro 15 předmětů jde o:

```text
2^15 = 32 768 kombinací
```

Výhodou je záruka absolutního optima. Nevýhodou je exponenciální časová
složitost `O(2^N)`.

### 6.2 Simulované žíhání

SA začne náhodným platným řešením. Soused vzniká tak, že každý bit je
nezávisle invertován s pravděpodobností:

```text
1 / počet předmětů
```

Lepší soused je přijat vždy. Horší platný soused je přijat s
Metropolisovou pravděpodobností:

```text
exp((nová_cena - aktuální_cena) / teplota)
```

Neplatný soused je zahozen, jeho ohodnocení se však započítá do FES.
Teplota se po vnitřním cyklu násobí koeficientem α. Algoritmus končí při
dosažení minimální teploty nebo limitu `maxFES`.

### 6.3 Random Search

Random Search nezávisle generuje náhodné bitové vektory. Každý ohodnotí
stejnou účelovou funkcí a uchovává nejlepší platné řešení. Slouží jako
jednoduchá baseline bez využití sousednosti nebo teploty.

## 7. Function Evaluations

FES představuje počet volání účelové funkce. Do FES se počítají:

- platná řešení,
- neplatná řešení,
- počáteční řešení SA,
- každý soused SA,
- každý kandidát Random Search.

Všechny profily SA a RS mají shodný horní limit 10 000 FES. Validace navíc
zakazuje hodnotu větší než počet kombinací hrubé síly.

## 8. Statistické vyhodnocení

Pro každý profil SA a pro RS program zaznamená konečnou nejlepší cenu ze
všech opakování a vypočítá:

- minimum,
- maximum,
- aritmetický průměr,
- medián,
- populační směrodatnou odchylku.

Výpočty používají standardní knihovnu `statistics`. Typický běh pro graf je
běh, jehož konečná cena je nejblíže mediánu dané metody.

## 9. Konvergenční graf

Soubor `convergence.png` zobrazuje:

- rychlé SA,
- vyvážené SA,
- pomalé SA,
- Random Search,
- horizontální čáru přesného optima.

Osa X představuje FES a používá hybridní měřítko `symlog`. Úsek 0–100 je
lineární, aby bylo možné zobrazit počátek `(0, 0)`. Nad 100 FES pokračuje
osa logaritmicky, což zvýrazňuje ranou konvergenci a současně zachovává
celý rozsah do 10 000 FES. Osa Y představuje nejlepší dosud nalezenou cenu.

Graf se vytváří přes Matplotlib s backendem `Agg`, takže funguje i bez
grafického uživatelského rozhraní a v CI.

## 10. Odhad výkonu hrubé síly

Z naměřeného času `T_N` pro aktuální počet předmětů `N` se odhadne největší
počet předmětů řešitelný v limitu `L`:

```text
N_max = floor(N + log2(L / T_N))
```

Pro časový limit 3 600 sekund a naměřený čas přibližně 0,045 sekundy pro
15 předmětů vychází odhad přibližně:

```text
N_max = 31
```

Jde o extrapolaci založenou na předpokladu stejné rychlosti jednoho
ohodnocení. Skutečný výsledek ovlivňuje hardware, operační systém a zatížení.

## 11. Referenční výsledky

Známé přesné optimum testovací instance:

```text
Vybraná ID: 3, 4, 6, 9, 13, 15
Celková cena: 177
Celkový objem: 97 / 100
```

Referenční statistika posledního experimentu se 300 běhy:

| Metoda | Min | Max | Mean | Median | Std. Dev. |
|---|---:|---:|---:|---:|---:|
| SA rychlé (α = 0.95) | 156 | 177 | 176.47 | 177 | 2.69 |
| SA vyvážené (α = 0.98) | 175 | 177 | 176.99 | 177 | 0.12 |
| SA pomalé (α = 0.995) | 175 | 177 | 176.99 | 177 | 0.16 |
| Random Search | 149 | 177 | 170.75 | 173 | 7.11 |

Časy nejsou přenositelné mezi počítači. Díky pevným semínkům jsou při
stejné verzi Pythonu reprodukovatelné posloupnosti náhodných rozhodnutí.

## 12. Instalace a spuštění

### Windows PowerShell

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

### Linux a macOS

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Použité externí balíčky jsou přesně připnuté v `requirements.txt`.
Virtuální prostředí se nevkládá do verzovacího systému.
Celý projekt vyžaduje Python 3.11 nebo novější; doporučená a otestovaná
verze je 3.14.4.

## 13. Automatické testy

Testy se spustí:

```bash
python -m unittest discover -s tests -v
```

Kontrolují:

1. počet a názvy vstupních předmětů,
2. zamítnutí řešení přesahujícího kapacitu,
3. přesné optimum hrubé síly,
4. platnost a limit FES simulovaného žíhání,
5. přítomnost přesně tří SA profilů se společným limitem,
6. využití celého limitu Random Search,
7. výběr typického běhu a odhad výkonu.

## 14. Struktura projektu

| Soubor | Úloha |
|---|---|
| `main.py` | Algoritmy, statistika, graf a report |
| `config.yaml` | Data experimentu a parametry |
| `items.csv` | Testovací instance |
| `requirements.txt` | Připnuté závislosti |
| `tests/test_main.py` | Automatické testy |
| `convergence.png` | Vygenerovaný konvergenční graf |
| `README.md` | Rychlý návod |
| `MEMORY.md` | Kontext pro další práci |
| `DOKUMENTACE.md` | Tato finální dokumentace |
| `.github/workflows/tests.yml` | Multiplatformní GitHub Actions pipeline |

## 15. Kontinuální integrace

GitHub Actions workflow se spouští při:

- každém pushi,
- každém pull requestu,
- ručním spuštění přes `workflow_dispatch`.

Testovací matice obsahuje šest kombinací:

| Operační systém | Python |
|---|---|
| Ubuntu | 3.11 a 3.14 |
| Windows | 3.11 a 3.14 |
| macOS | 3.11 a 3.14 |

Každá úloha:

1. stáhne repozitář,
2. připraví požadovanou verzi Pythonu,
3. obnoví nebo vytvoří cache balíčků `pip`,
4. nainstaluje `requirements.txt`,
5. zkontroluje syntaxi hlavních Python souborů,
6. spustí kompletní sadu `unittest`.

Workflow má pouze oprávnění ke čtení obsahu repozitáře, jednotlivé úlohy
mají desetiminutový limit a selhání jedné kombinace nezruší ostatní.
