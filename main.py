"""Řešení problému batohu 0-1 metodou hrubé síly."""

from __future__ import annotations

import csv
import math
import os
import random
import statistics
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
from time import perf_counter
from typing import Any, Sequence, TypedDict

import yaml


class Item(TypedDict):
    """Jeden předmět načtený ze vstupního CSV."""

    Id: int
    Nazev: str
    Objem: int
    Cena: int


class HistoryEntry(TypedDict):
    """Jeden bod historie konvergence simulovaného žíhání."""

    temperature: float
    fes: int
    best_value: int
    best_volume: int


@dataclass(frozen=True)
class SAParameters:
    """Nastavení algoritmu simulovaného žíhání."""

    initial_temperature: float
    min_temperature: float
    cooling_rate: float
    metropolis_iterations: int
    max_fes: int
    random_seed: int


@dataclass(frozen=True)
class SAProfile:
    """Pojmenované nastavení simulovaného žíhání."""

    name: str
    label: str
    parameters: SAParameters


@dataclass(frozen=True)
class SearchResult:
    """Výsledek jednoho běhu heuristického algoritmu."""

    combination: tuple[int, ...]
    total_value: int
    total_volume: int
    fes: int
    history: list[HistoryEntry]


def load_config(config_path: Path) -> dict[str, Any]:
    """Načte a zkontroluje YAML konfiguraci."""
    with config_path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Kořen konfigurace musí být YAML objekt.")

    if not isinstance(config.get("capacity"), int) or config["capacity"] <= 0:
        raise ValueError("'capacity' musí být kladné celé číslo.")
    if not isinstance(config.get("items_file"), str):
        raise ValueError("'items_file' musí být relativní cesta k CSV souboru.")

    return config


def _parse_sa_parameters(
    section: dict[str, Any], item_count: int
) -> SAParameters:
    """Převede a ověří jednu sadu parametrů SA."""
    try:
        parameters = SAParameters(
            initial_temperature=float(section["initial_temperature"]),
            min_temperature=float(section["min_temperature"]),
            cooling_rate=float(section["cooling_rate"]),
            metropolis_iterations=int(section["metropolis_iterations"]),
            max_fes=int(section["maxFES"]),
            random_seed=int(section["random_seed"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Parametry simulovaného žíhání nejsou platné.") from error

    if parameters.initial_temperature <= parameters.min_temperature:
        raise ValueError(
            "Počáteční teplota musí být větší než minimální teplota."
        )
    if parameters.min_temperature <= 0:
        raise ValueError("Minimální teplota musí být kladná.")
    if not 0 < parameters.cooling_rate < 1:
        raise ValueError("Koeficient ochlazování musí ležet mezi 0 a 1.")
    if parameters.metropolis_iterations <= 0:
        raise ValueError("Počet Metropolisových iterací musí být kladný.")
    if not 0 < parameters.max_fes <= 2**item_count:
        raise ValueError(
            "'maxFES' musí být kladné a nesmí překročit počet všech kombinací."
        )

    return parameters


def load_sa_profiles(
    config: dict[str, Any], item_count: int
) -> list[SAProfile]:
    """Načte přesně tři srovnávané profily simulovaného žíhání."""
    section = config.get("simulated_annealing_profiles")
    if not isinstance(section, dict) or len(section) != 3:
        raise ValueError(
            "Sekce 'simulated_annealing_profiles' musí obsahovat tři profily."
        )

    profiles: list[SAProfile] = []
    for name, profile_data in section.items():
        if not isinstance(name, str) or not isinstance(profile_data, dict):
            raise ValueError("Každý profil SA musí být pojmenovaný YAML objekt.")
        label = profile_data.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"Profil SA '{name}' nemá platný popisek.")
        profiles.append(
            SAProfile(
                name=name,
                label=label,
                parameters=_parse_sa_parameters(profile_data, item_count),
            )
        )

    if len({profile.parameters.max_fes for profile in profiles}) != 1:
        raise ValueError("Všechny profily SA musí mít stejný limit maxFES.")

    return profiles


def load_items(csv_path: Path) -> list[Item]:
    """Načte předměty z CSV do seznamu slovníků."""
    items: list[Item] = []
    with csv_path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required_columns = {"Id", "Nazev", "Objem", "Cena"}
        if reader.fieldnames is None or not required_columns.issubset(
            reader.fieldnames
        ):
            raise ValueError(
                "CSV musí obsahovat sloupce 'Id', 'Nazev', 'Objem' a 'Cena'."
            )

        for row_number, row in enumerate(reader, start=2):
            try:
                item: Item = {
                    "Id": int(row["Id"]),
                    "Nazev": row["Nazev"].strip(),
                    "Objem": int(row["Objem"]),
                    "Cena": int(row["Cena"]),
                }
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Neplatná číselná hodnota na řádku {row_number}."
                ) from error

            if not item["Nazev"]:
                raise ValueError(
                    f"Název předmětu nesmí být prázdný (řádek {row_number})."
                )
            if item["Objem"] <= 0 or item["Cena"] <= 0:
                raise ValueError(
                    f"Objem a cena musí být kladné (řádek {row_number})."
                )
            items.append(item)

    return items


def create_neighbor(
    current_solution: Sequence[int], rng: random.Random
) -> tuple[int, ...]:
    """Invertuje každý bit s pravděpodobností 1 / počet předmětů."""
    if not current_solution:
        raise ValueError("Řešení musí obsahovat alespoň jeden předmět.")
    if any(bit not in (0, 1) for bit in current_solution):
        raise ValueError("Řešení smí obsahovat pouze hodnoty 0 a 1.")

    mutation_probability = 1 / len(current_solution)
    return tuple(
        1 - bit if rng.random() < mutation_probability else bit
        for bit in current_solution
    )


def evaluate_solution(
    combination: Sequence[int], items: Sequence[Item], capacity: int
) -> tuple[int, int] | None:
    """Vrátí (celková cena, celkový objem), nebo None při překročení kapacity."""
    if len(combination) != len(items):
        raise ValueError("Kombinace musí mít stejnou délku jako seznam předmětů.")
    if any(bit not in (0, 1) for bit in combination):
        raise ValueError("Kombinace smí obsahovat pouze hodnoty 0 a 1.")

    total_value = sum(
        item["Cena"] for bit, item in zip(combination, items) if bit
    )
    total_volume = sum(
        item["Objem"] for bit, item in zip(combination, items) if bit
    )

    if total_volume > capacity:
        return None
    return total_value, total_volume


def brute_force(
    items: Sequence[Item], capacity: int
) -> tuple[tuple[int, ...], int, int]:
    """Projde všech 2^n kombinací a vrátí absolutně nejlepší řešení."""
    best_combination = tuple(0 for _ in items)
    best_value = 0
    best_volume = 0

    for combination in product((0, 1), repeat=len(items)):
        result = evaluate_solution(combination, items, capacity)
        if result is None:
            continue

        total_value, total_volume = result
        if total_value > best_value:
            best_combination = combination
            best_value = total_value
            best_volume = total_volume

    return best_combination, best_value, best_volume


def simulated_annealing(
    items: Sequence[Item],
    capacity: int,
    parameters: SAParameters,
) -> SearchResult:
    """Najde kvalitní řešení problému batohu pomocí simulovaného žíhání."""
    rng = random.Random(parameters.random_seed)
    fes = 0

    # Náhodná řešení generujeme tak dlouho, dokud nenajdeme platné.
    current_solution: tuple[int, ...]
    current_result: tuple[int, int] | None
    while fes < parameters.max_fes:
        current_solution = tuple(rng.randint(0, 1) for _ in items)
        current_result = evaluate_solution(
            current_solution, items, capacity
        )
        fes += 1
        if current_result is not None:
            break
    else:
        raise RuntimeError(
            "V limitu maxFES se nepodařilo vytvořit platné počáteční řešení."
        )

    current_value, current_volume = current_result
    best_solution = current_solution
    best_value = current_value
    best_volume = current_volume
    temperature = parameters.initial_temperature
    history: list[HistoryEntry] = []

    while (
        temperature > parameters.min_temperature
        and fes < parameters.max_fes
    ):
        for _ in range(parameters.metropolis_iterations):
            if fes >= parameters.max_fes:
                break

            neighbor = create_neighbor(current_solution, rng)
            neighbor_result = evaluate_solution(neighbor, items, capacity)
            fes += 1

            # Neplatný soused je zahozen, ale jeho vyhodnocení se počítá do FES.
            if neighbor_result is None:
                continue

            neighbor_value, neighbor_volume = neighbor_result
            value_difference = neighbor_value - current_value
            accepted = value_difference >= 0 or rng.random() < math.exp(
                value_difference / temperature
            )

            if accepted:
                current_solution = neighbor
                current_value = neighbor_value
                current_volume = neighbor_volume

            if current_value > best_value:
                best_solution = current_solution
                best_value = current_value
                best_volume = current_volume

        temperature *= parameters.cooling_rate
        history.append(
            {
                "temperature": temperature,
                "fes": fes,
                "best_value": best_value,
                "best_volume": best_volume,
            }
        )

    return SearchResult(
        combination=best_solution,
        total_value=best_value,
        total_volume=best_volume,
        fes=fes,
        history=history,
    )


def random_search(
    items: Sequence[Item],
    capacity: int,
    max_fes: int,
    random_seed: int,
) -> SearchResult:
    """Provede náhodné hledání se stejným limitem FES jako SA."""
    if not 0 < max_fes <= 2 ** len(items):
        raise ValueError(
            "'maxFES' musí být kladné a nesmí překročit počet všech kombinací."
        )

    rng = random.Random(random_seed)
    best_solution: tuple[int, ...] | None = None
    best_value = 0
    best_volume = 0
    history: list[HistoryEntry] = []

    for fes in range(1, max_fes + 1):
        candidate = tuple(rng.randint(0, 1) for _ in items)
        candidate_result = evaluate_solution(candidate, items, capacity)

        if candidate_result is not None:
            candidate_value, candidate_volume = candidate_result
            if best_solution is None or candidate_value > best_value:
                best_solution = candidate
                best_value = candidate_value
                best_volume = candidate_volume

        history.append(
            {
                "temperature": 0.0,
                "fes": fes,
                "best_value": best_value,
                "best_volume": best_volume,
            }
        )

    if best_solution is None:
        raise RuntimeError("Random Search nenašel žádné platné řešení.")

    return SearchResult(
        combination=best_solution,
        total_value=best_value,
        total_volume=best_volume,
        fes=max_fes,
        history=history,
    )


def select_typical_run(results: Sequence[SearchResult]) -> SearchResult:
    """Vybere běh s konečnou cenou nejbližší mediánu."""
    if not results:
        raise ValueError("Pro výběr typického běhu je potřeba alespoň jeden běh.")
    median_value = statistics.median(
        result.total_value for result in results
    )
    return min(
        results,
        key=lambda result: abs(result.total_value - median_value),
    )


def print_statistics(label: str, values: Sequence[int]) -> None:
    """Vypíše popisnou statistiku konečných cen."""
    if not values:
        raise ValueError("Statistiku nelze vypočítat z prázdného seznamu.")

    print(f"{label}:")
    print(f"  Min:      {min(values)}")
    print(f"  Max:      {max(values)}")
    print(f"  Mean:     {statistics.mean(values):.2f}")
    print(f"  Median:   {statistics.median(values):.2f}")
    print(f"  Std. Dev: {statistics.pstdev(values):.2f}")


def save_convergence_plot(
    sa_results: Sequence[tuple[str, SearchResult]],
    rs_result: SearchResult,
    exact_optimum: int,
    output_path: Path,
) -> None:
    """Uloží konvergenční graf tří typických běhů SA a jednoho RS."""
    cache_dir = output_path.parent / ".cache"
    cache_dir.mkdir(exist_ok=True)
    os.environ.setdefault(
        "MPLCONFIGDIR", str(cache_dir / "matplotlib")
    )
    os.environ.setdefault("XDG_CACHE_HOME", str(cache_dir))

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator

    rs_fes = [0, *(entry["fes"] for entry in rs_result.history)]
    rs_values = [0, *(entry["best_value"] for entry in rs_result.history)]
    sa_series = [
        (
            label,
            [0, *(entry["fes"] for entry in result.history)],
            [0, *(entry["best_value"] for entry in result.history)],
        )
        for label, result in sa_results
    ]
    max_fes = max(
        rs_fes[-1],
        *(fes_values[-1] for _, fes_values, _ in sa_series),
    )
    max_value = max(
        exact_optimum,
        max(rs_values),
        *(max(values) for _, _, values in sa_series),
    )
    y_max = math.ceil(max_value * 1.05 / 10) * 10

    figure, axis = plt.subplots(figsize=(12, 7))
    for label, fes_values, best_values in sa_series:
        axis.step(
            fes_values,
            best_values,
            where="post",
            label=label,
            linewidth=2,
        )
    axis.step(
        rs_fes,
        rs_values,
        where="post",
        label="Random Search (RS)",
        linewidth=1.8,
    )
    axis.axhline(
        exact_optimum,
        color="black",
        linestyle="--",
        label=f"Optimum hrubou silou ({exact_optimum})",
    )
    axis.set_title("Konvergence heuristických algoritmů")
    axis.set_xlabel("Počet ohodnocení (FES, logaritmické měřítko od 100)")
    axis.set_ylabel("Nejlepší nalezená cena")
    axis.set_xscale(
        "symlog",
        base=10,
        linthresh=100,
        linscale=1,
    )
    axis.set_xlim(0, max_fes)
    axis.set_ylim(0, y_max)
    axis.margins(x=0, y=0)
    x_tick_candidates = (
        0,
        20,
        40,
        60,
        80,
        100,
        200,
        500,
        1000,
        2000,
        5000,
        10000,
    )
    x_ticks = [tick for tick in x_tick_candidates if tick <= max_fes]
    if max_fes not in x_ticks:
        x_ticks.append(max_fes)
    axis.set_xticks(x_ticks)
    axis.set_xticklabels(
        [f"{tick:,}".replace(",", " ") for tick in x_ticks]
    )
    axis.yaxis.set_major_locator(MultipleLocator(10))
    axis.yaxis.set_minor_locator(MultipleLocator(5))
    axis.grid(which="major", alpha=0.24, linewidth=0.75)
    axis.grid(
        which="minor",
        axis="y",
        alpha=0.12,
        linewidth=0.5,
    )
    axis.legend(loc="lower right")
    figure.tight_layout()
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def estimate_brute_force_limit(
    measured_item_count: int,
    measured_time: float,
    time_limit_seconds: float,
) -> int:
    """Odhadne největší N řešitelné hrubou silou v časovém limitu."""
    if measured_item_count <= 0 or measured_time <= 0:
        raise ValueError("Naměřený počet předmětů a čas musí být kladné.")
    if time_limit_seconds <= 0:
        raise ValueError("Časový limit musí být kladný.")

    additional_items = math.floor(
        math.log2(time_limit_seconds / measured_time)
    )
    return max(0, measured_item_count + additional_items)


def format_selected_items(
    combination: Sequence[int], items: Sequence[Item]
) -> str:
    """Připraví čitelný seznam vybraných předmětů."""
    selected = [
        f"{item['Id']}: {item['Nazev']}"
        for bit, item in zip(combination, items)
        if bit
    ]
    return ", ".join(selected) if selected else "žádné"


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    config_path = script_dir / "config.yaml"
    config = load_config(config_path)

    items_path = Path(config["items_file"])
    if items_path.is_absolute():
        raise ValueError("'items_file' musí být relativní cesta.")
    items = load_items(config_path.parent / items_path)
    sa_profiles = load_sa_profiles(config, len(items))
    experiment = config["experiment"]
    runs = int(experiment["runs"])
    if runs <= 0:
        raise ValueError("Počet experimentálních běhů musí být kladný.")
    rs_base_seed = int(experiment["random_search_seed"])
    plot_path = script_dir / str(experiment["convergence_plot"])
    time_limit_seconds = float(
        experiment["brute_force_time_limit_seconds"]
    )

    brute_force_start = perf_counter()
    bf_combination, bf_value, bf_volume = brute_force(
        items, config["capacity"]
    )
    brute_force_time = perf_counter() - brute_force_start

    sa_experiments: list[
        tuple[SAProfile, list[SearchResult], float]
    ] = []
    for profile in sa_profiles:
        sa_start = perf_counter()
        profile_results = [
            simulated_annealing(
                items,
                config["capacity"],
                replace(
                    profile.parameters,
                    random_seed=(
                        profile.parameters.random_seed + run_index
                    ),
                ),
            )
            for run_index in range(runs)
        ]
        sa_experiments.append(
            (profile, profile_results, perf_counter() - sa_start)
        )

    shared_max_fes = sa_profiles[0].parameters.max_fes
    rs_start = perf_counter()
    rs_results = [
        random_search(
            items,
            config["capacity"],
            shared_max_fes,
            rs_base_seed + run_index,
        )
        for run_index in range(runs)
    ]
    rs_time = perf_counter() - rs_start

    rs_values = [result.total_value for result in rs_results]
    typical_rs = select_typical_run(rs_results)
    best_rs = max(rs_results, key=lambda result: result.total_value)

    typical_sa_results = [
        (profile.label, select_typical_run(results))
        for profile, results, _ in sa_experiments
    ]
    save_convergence_plot(
        typical_sa_results, typical_rs, bf_value, plot_path
    )
    estimated_n = estimate_brute_force_limit(
        len(items), brute_force_time, time_limit_seconds
    )

    print("=== Hrubá síla ===")
    print(f"Vybrané předměty: {format_selected_items(bf_combination, items)}")
    print(f"Celková cena: {bf_value}")
    print(f"Celkový objem: {bf_volume} / {config['capacity']}")
    print(f"Čas výpočtu: {brute_force_time:.6f} s")

    print(f"Počet vyhodnocených kombinací: {2 ** len(items)}")

    for profile, results, elapsed_time in sa_experiments:
        values = [result.total_value for result in results]
        best_result = max(results, key=lambda result: result.total_value)
        print(f"\n=== {profile.label}: {runs} běhů ===")
        print(
            "Nejlepší nalezené předměty: "
            f"{format_selected_items(best_result.combination, items)}"
        )
        print(f"Nejlepší cena: {best_result.total_value}")
        print(
            f"Objem nejlepšího řešení: "
            f"{best_result.total_volume} / {config['capacity']}"
        )
        print(
            "Parametry: "
            f"T0={profile.parameters.initial_temperature:g}, "
            f"α={profile.parameters.cooling_rate:g}, "
            f"Metropolis={profile.parameters.metropolis_iterations}"
        )
        print(f"Celkový čas: {elapsed_time:.6f} s")
        print(f"Průměrný čas běhu: {elapsed_time / runs:.6f} s")
        print_statistics("Statistika konečných cen", values)

    print(f"\n=== Random Search: {runs} běhů ===")
    print(
        "Nejlepší nalezené předměty: "
        f"{format_selected_items(best_rs.combination, items)}"
    )
    print(f"Nejlepší cena: {best_rs.total_value}")
    print(
        f"Objem nejlepšího řešení: "
        f"{best_rs.total_volume} / {config['capacity']}"
    )
    print(f"Celkový čas: {rs_time:.6f} s")
    print(f"Průměrný čas běhu: {rs_time / runs:.6f} s")
    print(f"FES na jeden běh: {shared_max_fes}")
    print_statistics("Statistika konečných cen", rs_values)

    print("\n=== Výstupy a odhad výkonu ===")
    print(f"Konvergenční graf: {plot_path}")
    print(
        f"Odhad maxima pro hrubou sílu do "
        f"{time_limit_seconds:.0f} s: N = {estimated_n}"
    )


if __name__ == "__main__":
    main()
