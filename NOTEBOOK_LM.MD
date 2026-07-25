Zde je kompletní "Master" záznam rozdělený do tří logických fází:
Fáze 1: Příprava dat a metoda Hrubé síly (Brute Force)
Tento prompt řeší základní nastavení projektu, načítání dat a povinnou zkoušku řešitelnosti úlohy pomocí hrubé síly na malé instanci problému
.
Prompt pro agenta:
"Vytvoř mi do sdílené složky projektu sadu souborů v Pythonu pro řešení klasického problému batohu (0-1 Knapsack Problem). Projekt bude obsahovat config.yaml, items.csv a main.py.
Data: Vygeneruj items.csv s 15 předměty. Sloupce: 'Id', 'Objem', 'Cena' (hodnoty objemu a ceny náhodně 1 až 50)
.
Konfigurace: Vytvoř config.yaml, kde bude kapacita batohu 100
 a cesta k CSV.
Skript (main.py): Načti data do vhodných vektorů/struktur
. Vytvoř účelovou funkci, která maximalizuje cenu a hlídá nepřekročení kapacity batohu
.
Hrubá síla: Naimplementuj algoritmus Brute force, který projde všechny myslitelné kombinace (2^15) a najde absolutně nejlepší platné řešení
. Vypiš vybrané předměty, jejich cenu, objem a celkový čas výpočtu
."
Fáze 2: Implementace Heuristiky (Simulované žíhání)
Tento prompt rozšiřuje kód o hlavní cíl úlohy – vytvoření heuristického algoritmu, který najde kvalitní řešení rychleji než hrubá síla
.
Prompt pro agenta:
"Rozšiř soubor main.py o algoritmus Simulované žíhání (Simulated Annealing - SA)
.
Hodnocení: Využij stávající účelovou funkci, neplatná řešení (přes kapacitu) zahazuj nebo penalizuj.
Sousední řešení: Vytvoř funkci pro generování okolí, která v aktuálním řešení (vektoru bitů 0 a 1) invertuje bit s pravděpodobností 1 / počet_předmětů
.
Parametry: Nastav proměnné pro počáteční/minimální teplotu a koeficient ochlazování
.
Limit maxFES: Zaveď počítadlo ohodnocení účelové funkce (FES). Heuristika nesmí překročit počet kombinací hrubé síly (maxFES <= 32 768)
.
Výstup: Po proběhnutí SA vypiš jeho nejlepší nalezené řešení, čas výpočtu a spotřebované FES pro srovnání s Hrubou silou
."
Fáze 3: Statistiky, Baseline a Vizualizace
Tento finální prompt doplňuje kód o opakované spouštění, statistické vyhodnocení, porovnávací metodu Random Search a vykreslení grafů, což tvoří jádro reportu pro odevzdání
.
Prompt pro agenta:
"Doplň kód o finální statistické vyhodnocení, vizualizaci a odhad výkonu stroje:
Random Search (RS): Naimplementuj čistě náhodné vyhledávání jako baseline metodu
. Omez ho stejným limitem maxFES jako Simulované žíhání
.
30 spuštění a Statistika: Uprav kód tak, aby se SA i RS spustily ve smyčce přesně 30x
. Zaznamenávej nejlepší ceny a na konci vypiš statistiku: Min, Max, Mean (průměr), Median a Std. Dev. (směrodatná odchylka) pro oba algoritmy
.
Konvergenční grafy: Během běhu algoritmů ukládej průběh nejlepší ceny v závislosti na FES. Pomocí matplotlib vykresli konvergenční graf (osa X = FES, osa Y = cena)
. Zobraz křivku SA, křivku RS a horizontální čáru znázorňující absolutní maximum z Hrubé síly
.
Odhad limitu stroje: Na základě času změřeného pro 15 předmětů (např. 0.045s) naprogramuj matematický odhad (na bázi exponenciální složitosti 2^N). Spočítej a vypiš, jaký maximální počet předmětů (N) by tento stroj zvládl vyřešit hrubou silou za 1 hodinu (3600 sekund)
."
