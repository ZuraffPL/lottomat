"""Porównanie obu generatorów bez zapisywania prób w archiwum."""
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from random import Random
from threading import Event

from generator_profile import GeneratorProfile
from statistical_generator import History, StatisticalGenerator, TicketSet


type Matches = tuple[int, int]
INITIAL_DRAWS = 50


@dataclass(frozen=True)
class SimulationResult:
    first_day: str
    last_day: str
    draws: int
    trials: int
    statistical: Counter[Matches]
    random: Counter[Matches]


def _random_set(game: str, rng: Random) -> TicketSet:
    if game == "Lotto":
        return tuple(sorted(rng.sample(range(1, 50), 6))), ()
    return tuple(sorted(rng.sample(range(1, 51), 5))), tuple(sorted(rng.sample(range(1, 13), 2)))


def simulate(
    game: str, history: History, profile: GeneratorProfile, sets: int, repeats: int,
    *, seed: int | None = None, cancel: Event | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> SimulationResult | None:
    """Dla celu nr i obie metody dostają tyle samo prób, trening kończy się na i−1."""
    if game not in ("Lotto", "Eurojackpot") or not 1 <= sets <= 10 or not 1 <= repeats <= 100:
        raise ValueError("Wybierz grę, od 1 do 10 zestawów i od 1 do 100 powtórzeń.")
    ordered = sorted((day, draw) for day, draw in history if day)
    steps = len(ordered) - INITIAL_DRAWS
    if steps < 1:
        raise ValueError(f"Potrzeba co najmniej {INITIAL_DRAWS + 1} losowań z jednoznaczną datą. Dostępnych jest {len(ordered)}.")

    source = Random(seed)
    stat_rng = Random(source.getrandbits(64))
    baseline_rng = Random(source.getrandbits(64))
    statistical: Counter[Matches] = Counter()
    baseline: Counter[Matches] = Counter()
    for i in range(INITIAL_DRAWS, len(ordered)):
        if cancel and cancel.is_set():
            return None
        past: History = list(reversed(ordered[:i]))
        pools = StatisticalGenerator.prepare(game, past, profile)
        main, extra = map(set, ordered[i][1])
        for _ in range(repeats):
            if cancel and cancel.is_set():
                return None
            previous: list[TicketSet] = []
            random_ticket: set[TicketSet] = set()
            for _ in range(sets):
                candidate = StatisticalGenerator.pick(pools, previous, stat_rng)
                previous.append(candidate)
                control = _random_set(game, baseline_rng)
                while control in random_ticket:
                    control = _random_set(game, baseline_rng)
                random_ticket.add(control)
                for counter, row in ((statistical, candidate), (baseline, control)):
                    counter[len(main.intersection(row[0])), len(extra.intersection(row[1]))] += 1
        if progress:
            progress(i - INITIAL_DRAWS + 1, steps)

    return SimulationResult(
        ordered[INITIAL_DRAWS][0], ordered[-1][0], steps, steps * repeats * sets, statistical, baseline
    )
