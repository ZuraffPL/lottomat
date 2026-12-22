"""Generator statystyczny oraz wspólna historia dla archiwum i symulatora."""
from collections import Counter
from datetime import date
import logging
from random import Random

from database import LottomatDatabase, Record
from draw_results import parse_draw_numbers
from generator_profile import GeneratorProfile
from number_pool import NumberPool, Numbers

type Draw = tuple[str, str | None]
type TicketSet = tuple[Numbers, Numbers]
type History = list[tuple[str | None, TicketSet]]
type Pools = tuple[NumberPool, NumberPool | None]


class StatisticalGenerator:
    MIN_DRAWS = 10

    def __init__(self, database: LottomatDatabase) -> None:
        self.database = database
        self.profile = GeneratorProfile()
        self.rng = Random()

    @staticmethod
    def histories(database: LottomatDatabase, all_records: list[Record] | None = None) -> dict[str, History]:
        """Jedno losowanie na wynik. Nie używa daty dodania kuponu jako daty losowania."""
        records = database.get_all_records() if all_records is None else all_records
        dates: dict[str, dict[TicketSet, set[str]]] = {"Lotto": {}, "Eurojackpot": {}}

        def register(game: str, day: str | None, main: str, extra: str | None) -> None:
            if game not in dates:
                return
            try:
                numbers, stars = parse_draw_numbers(game, main, extra or "")
            except ValueError:
                logging.warning("Pominięto niepoprawny wynik gry %s (%s)", game, day)
                return
            key = (tuple(map(int, numbers.split(","))), tuple(map(int, stars.split(","))) if stars else ())
            days = dates[game].setdefault(key, set())
            if day:
                try:
                    parsed = date.fromisoformat(day)
                except ValueError:
                    logging.warning("Niepoprawna data wyniku %s", day)
                    return
                if parsed <= date.today():
                    days.add(parsed.isoformat())

        for _, game, day, main, extra in database.get_draw_results():
            register(game, day, main, extra)
        for rec in records:
            if rec[4]:
                register(rec[1], rec[11], rec[4], rec[5])

        result: dict[str, History] = {}
        for game, items in dates.items():
            uses = Counter(day for days in items.values() for day in days)
            rows: History = []
            for numbers, days in items.items():
                day = next(iter(days)) if len(days) == 1 else None
                # Sprzeczne daty zachowujemy tylko w statystykach ogólnych.
                rows.append((day if day and uses[day] == 1 else None, numbers))
            result[game] = sorted(rows, key=lambda row: row[0] or "", reverse=True)
        return result

    @classmethod
    def collect_draws(cls, database: LottomatDatabase, all_records: list[Record] | None = None) -> dict[str, list[Draw]]:
        return {
            game: [(",".join(map(str, main)), ",".join(map(str, stars)) or None)
                   for _, (main, stars) in rows]
            for game, rows in cls.histories(database, all_records).items()
        }

    @staticmethod
    def prepare(game: str, history: History, profile: GeneratorProfile) -> Pools:
        """Historia przekazywana od najnowszego wyniku, bez odczytów z bazy."""
        dated = sum(day is not None for day, _ in history)
        main = [numbers for _, (numbers, _) in history]
        if game == "Lotto":
            return NumberPool(main, dated, 49, profile), None
        stars = [extra for _, (_, extra) in history]
        return NumberPool(main, dated, 50, profile), NumberPool(stars, dated, 12, profile)

    @staticmethod
    def pick(pools: Pools, pending: list[TicketSet], rng: Random) -> TicketSet:
        main, stars = pools
        numbers = main.pick(rng, [row[0] for row in pending])
        extra = stars.pick(rng, [row[1] for row in pending]) if stars else ()
        return numbers, extra

    def _generate(self, game: str, pending: list[TicketSet]) -> TicketSet | None:
        history = self.histories(self.database)[game]
        if len(history) < self.MIN_DRAWS:
            return None
        return self.pick(self.prepare(game, history, self.profile), pending, self.rng)

    def generate_lotto(self, pending: list[list[int]] | None = None) -> list[int] | None:
        previous: list[TicketSet] = [(tuple(sorted(row)), ()) for row in pending or []]
        result = self._generate("Lotto", previous)
        return list(result[0]) if result else None

    def generate_eurojackpot(
        self, pending: list[tuple[list[int], list[int]]] | None = None
    ) -> tuple[list[int], list[int]] | None:
        previous = [(tuple(sorted(main)), tuple(sorted(stars))) for main, stars in pending or []]
        result = self._generate("Eurojackpot", previous)
        return (list(result[0]), list(result[1])) if result else None
