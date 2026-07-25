"""Automatické testy řešení problému batohu."""

import unittest
from pathlib import Path

from main import (
    brute_force,
    estimate_brute_force_limit,
    evaluate_solution,
    load_config,
    load_items,
    load_sa_profiles,
    random_search,
    select_typical_run,
    simulated_annealing,
)


PROJECT_DIR = Path(__file__).resolve().parents[1]


class KnapsackTests(unittest.TestCase):
    def setUp(self) -> None:
        config = load_config(PROJECT_DIR / "config.yaml")
        self.capacity = config["capacity"]
        self.items = load_items(PROJECT_DIR / config["items_file"])
        self.expected = config["expected_solution"]
        self.sa_profiles = load_sa_profiles(config, len(self.items))
        self.sa_parameters = self.sa_profiles[0].parameters

    def test_input_contains_expected_number_of_items(self) -> None:
        self.assertEqual(len(self.items), self.expected["item_count"])
        self.assertTrue(all(item["Nazev"] for item in self.items))

    def test_over_capacity_solution_is_invalid(self) -> None:
        combination = tuple(1 for _ in self.items)
        self.assertIsNone(
            evaluate_solution(combination, self.items, self.capacity)
        )

    def test_brute_force_finds_expected_optimum(self) -> None:
        combination, total_value, total_volume = brute_force(
            self.items, self.capacity
        )
        selected_ids = [
            item["Id"]
            for bit, item in zip(combination, self.items)
            if bit
        ]

        self.assertEqual(selected_ids, self.expected["selected_ids"])
        self.assertEqual(total_value, self.expected["total_value"])
        self.assertEqual(total_volume, self.expected["total_volume"])

    def test_simulated_annealing_respects_limits(self) -> None:
        result = simulated_annealing(
            self.items, self.capacity, self.sa_parameters
        )
        evaluated = evaluate_solution(
            result.combination, self.items, self.capacity
        )

        self.assertIsNotNone(evaluated)
        self.assertLessEqual(result.fes, self.sa_parameters.max_fes)
        self.assertTrue(result.history)
        self.assertEqual(result.history[-1]["fes"], result.fes)

    def test_three_sa_profiles_have_same_fes_limit(self) -> None:
        self.assertEqual(len(self.sa_profiles), 3)
        self.assertEqual(
            len(
                {
                    profile.parameters.max_fes
                    for profile in self.sa_profiles
                }
            ),
            1,
        )

    def test_random_search_uses_same_fes_limit(self) -> None:
        result = random_search(
            self.items,
            self.capacity,
            self.sa_parameters.max_fes,
            random_seed=1,
        )

        self.assertEqual(result.fes, self.sa_parameters.max_fes)
        self.assertEqual(len(result.history), self.sa_parameters.max_fes)
        self.assertIsNotNone(
            evaluate_solution(
                result.combination, self.items, self.capacity
            )
        )

    def test_typical_run_and_brute_force_estimate(self) -> None:
        results = [
            random_search(self.items, self.capacity, 100, seed)
            for seed in range(3)
        ]
        typical = select_typical_run(results)
        estimate = estimate_brute_force_limit(15, 0.05, 3600)

        self.assertIn(typical, results)
        self.assertGreaterEqual(estimate, 15)


if __name__ == "__main__":
    unittest.main()
