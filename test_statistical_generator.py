"""Testy generatora i symulacji na oddzielnej, tymczasowej bazie."""
from datetime import date, timedelta
from itertools import combinations, islice
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from database import LottomatDatabase
from draw_results import DrawEntry
from generator_profile import GeneratorProfile
from number_pool import NumberPool
from simulation import simulate
from statistical_generator import History, StatisticalGenerator


def history_for(game: str, size: int) -> History:
    start = date(2020, 1, 1)
    rng = Random(23)
    rows: History = []
    for index in range(size):
        day = (start + timedelta(days=index)).isoformat()
        if game == "Lotto":
            row = (tuple(sorted(rng.sample(range(1, 50), 6))), ())
        else:
            row = (tuple(sorted(rng.sample(range(1, 51), 5))), tuple(sorted(rng.sample(range(1, 13), 2))))
        rows.append((day, row))
    return rows[::-1]


class GeneratorTests(unittest.TestCase):
    def test_conflicting_dates_do_not_enter_chronological_history(self) -> None:
        with TemporaryDirectory() as folder:
            db = LottomatDatabase(str(Path(folder) / "calendar.db"))
            main = [[1, 2, 3, 4, 5]]
            first = db.add_eurojackpot_record(main, [[1, 2]])
            second = db.add_eurojackpot_record(main, [[3, 4]])
            db.update_actual_result(first, "5,4,3,2,1", "2,1", "2020-05-01")
            db.update_actual_result(second, "1,2,3,4,5", "1,2", "2020-05-01")
            history = StatisticalGenerator.histories(db)["Eurojackpot"]
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0][0], "2020-05-01")
            db.update_actual_result(second, "1,2,3,4,5", "3,4", "2020-05-01")
            history = StatisticalGenerator.histories(db)["Eurojackpot"]
            self.assertEqual([day for day, _ in history], [None, None])
            db.update_actual_result(second, "1,2,3,4,5", "1,2", "2020-05-02")
            history = StatisticalGenerator.histories(db)["Eurojackpot"]
            self.assertEqual([day for day, _ in history], [None])

    def test_import_only_fills_unambiguous_missing_dates(self) -> None:
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "test.db")
            db = LottomatDatabase(path)
            a = db.add_lotto_record([[10, 11, 12, 13, 14, 15]])
            b = db.add_lotto_record([[1, 2, 3, 4, 5, 6]])
            db.update_actual_result(a, "6,5,4,3,2,1")
            db.update_actual_result(b, "2,3,4,5,6,7")
            initial = db.get_all_records()
            self.assertTrue(all(day is None for day, _ in StatisticalGenerator.histories(db)["Lotto"]))
            rows: list[DrawEntry] = [
                ("2020-02-01", "1,2,3,4,5,6", None),
                ("2020-02-03", "2,3,4,5,6,7", None),
                ("2020-02-04", "2,3,4,5,6,7", None),
            ]
            self.assertEqual(db.import_draw_results("Lotto", rows), ([], 1))
            self.assertEqual(db.import_draw_results("Lotto", rows), ([], 0))
            db = LottomatDatabase(path)
            self.assertEqual([r[:11] for r in initial], [r[:11] for r in db.get_all_records()])
            self.assertEqual({r[0]: r[11] for r in db.get_all_records()}, {a: "2020-02-01", b: None})
            db.update_actual_result(b, "2,3,4,5,6,7", draw_date="2020-02-05")
            self.assertEqual(db.import_draw_results("Lotto", rows[:2]), ([], 0))
            self.assertEqual([d for d, _ in StatisticalGenerator.histories(db)["Lotto"]],
                             ["2020-02-05", "2020-02-01"])
            self.assertIsNone(db.add_draw_result("Lotto", "2020-02-06", "1,2,3,4,5,6"))
            self.assertEqual(db.get_draw_results(), [])

    def test_all_profiles_make_distinct_sets(self) -> None:
        for name in GeneratorProfile.PRESETS:
            profile = GeneratorProfile.preset(name)
            for game in ("Lotto", "Eurojackpot"):
                pools = StatisticalGenerator.prepare(game, history_for(game, 40), profile)
                ticket = []
                rng = Random(100)
                for _ in range(10):
                    row = StatisticalGenerator.pick(pools, ticket, rng)
                    self.assertNotIn(row, ticket)
                    main, stars = row
                    self.assertEqual(len(set(main)), 6 if game == "Lotto" else 5)
                    self.assertTrue(1 <= main[0] <= main[-1] <= (49 if game == "Lotto" else 50))
                    if game == "Eurojackpot":
                        self.assertEqual(len(set(stars)), 2)
                        self.assertTrue(1 <= stars[0] < stars[1] <= 12)
                        self.assertNotIn(stars, [pair for _, pair in ticket])
                    ticket.append(row)

    def test_soft_scoring_and_custom_weights(self) -> None:
        pairs = list(islice(combinations(range(1, 13), 2), 60))
        profile = GeneratorProfile("Własny", frequency=100, recent_10=100, recent_30=0, recent_60=0, entire=0)
        model = NumberPool(pairs, 60, 12, profile)
        self.assertGreater(model.weights[0], model.weights[-1])
        self.assertEqual(model.weights[1], model.weights[10])
        self.assertTrue(all(model._score(pair, []) > 0 for pair in combinations(range(1, 13), 2)))
        self.assertLess(model._score((1, 2), [{1, 3}]), model._score((1, 2), []))
        with self.assertRaises(ValueError):
            GeneratorProfile(recent_10=0, recent_30=0, recent_60=0, entire=0)

    def test_each_step_only_uses_earlier_results(self) -> None:
        profile = GeneratorProfile()
        for game in ("Lotto", "Eurojackpot"):
            history = history_for(game, 54)
            history.append((None, history[0][1]))
            with patch.object(StatisticalGenerator, "prepare", wraps=StatisticalGenerator.prepare) as prepare:
                result = simulate(game, history, profile, sets=2, repeats=3, seed=10)
            assert result is not None
            self.assertEqual(prepare.call_count, 4)
            for offset, call in enumerate(prepare.call_args_list):
                self.assertEqual(call.args[1], history[4 - offset:-1])
            self.assertEqual(result.draws, 4)
            self.assertEqual(result.statistical.total(), 24)
            self.assertEqual(result.random.total(), 24)
            self.assertEqual(result, simulate(game, history, profile, sets=2, repeats=3, seed=10))

    def test_minimum_history_and_cancellation(self) -> None:
        history = history_for("Lotto", 51)
        with self.assertRaises(ValueError):
            simulate("Lotto", history[1:], GeneratorProfile(), 1, 1)
        cancel = Event()
        cancel.set()
        self.assertIsNone(simulate("Lotto", history, GeneratorProfile(), 1, 1, cancel=cancel))
