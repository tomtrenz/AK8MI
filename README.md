# Problém batohu 0-1

Ukázkové řešení klasického problému batohu metodou hrubé síly,
třemi profily simulovaného žíhání a Random Search. Skript porovná
přesnou metodu s opakovanými běhy heuristik, vypíše statistiku,
vytvoří společný konvergenční graf a odhadne limit hrubé síly pro
jednu hodinu výpočtu.

Podrobný popis algoritmů, konfigurace, statistiky a výsledků obsahuje
[DOKUMENTACE.md](DOKUMENTACE.md). Kontext dosavadního vývoje pro navazující
práci je uložený v [MEMORY.md](MEMORY.md).

## Požadavky

- Doporučený Python 3.14.4 (celý projekt vyžaduje Python 3.11 nebo novější)
- `pip`, který je běžnou součástí instalace Pythonu

Virtuální prostředí `.venv` se záměrně nesdílí. Obsahuje binární soubory
konkrétního operačního systému, proto si ho každý vytvoří lokálně ze
stejného souboru `requirements.txt`.

## Instalace a spuštění

### Windows (PowerShell)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Pokud PowerShell blokuje aktivační skript, lze vše spustit bez aktivace:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Linux a macOS

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Pokud je Python 3.14 v systému dostupný pouze jako `python3`, použijte
v prvním příkazu `python3 -m venv .venv`.

Virtuální prostředí se po práci ukončí příkazem:

```text
deactivate
```

## Testy

Testy používají vestavěný modul `unittest`, takže nepotřebují další balíček:

```bash
python -m unittest discover -s tests -v
```

## GitHub Actions

Workflow [.github/workflows/tests.yml](.github/workflows/tests.yml) spouští
testy při každém pushi, pull requestu nebo ručním spuštění. Matice ověřuje
Python 3.11 a 3.14 na Linuxu, Windows i macOS.

## Struktura projektu

- `config.yaml` – kapacita, parametry algoritmů a experimentu
- `items.csv` – vstupní instance s názvy 15 turistických předmětů
- `main.py` – algoritmy, statistické vyhodnocení, graf a odhad výkonu
- `convergence.png` – konvergenční graf vytvořený po spuštění
- `requirements.txt` – přesně připnuté externí závislosti
- `tests/test_main.py` – kontrola účelové funkce a známého optima
- `DOKUMENTACE.md` – finální technická a uživatelská dokumentace
- `MEMORY.md` – stručná paměť rozhodnutí a aktuálního stavu
- `.github/workflows/tests.yml` – multiplatformní CI testy

Konfigurace i cesta k CSV se vyhodnocují vůči umístění `main.py`, takže
program lze spustit i z jiného pracovního adresáře.
