"""Model jednej puli, przygotowywany raz dla całej serii zestawów."""
from collections import Counter
from itertools import combinations
from math import comb, exp
from random import Random
from statistics import fmean, pstdev

from generator_profile import GeneratorProfile


type Numbers = tuple[int, ...]


def _standardize(values: list[float]) -> list[float]:
    """Nadaje cechom tę samą skalę, także gdy wszystkie wartości są równe."""
    mean = fmean(values)
    spread = pstdev(values)
    return [(v - mean) / spread for v in values] if spread else [0.0] * len(values)


def _relative(counts: Counter[int]) -> dict[int, float]:
    peak = max(counts.values(), default=1)
    return {value: n / peak for value, n in counts.items()}


class NumberPool:
    """Najpierw wyniki datowane od najnowszego, potem wyniki bez ustalonej daty."""

    SHORTLIST_SIZE = 25

    def __init__(
        self, history: list[Numbers], dated: int, pool: int, profile: GeneratorProfile,
    ) -> None:
        self.profile = profile
        self.pool = pool
        self.size = len(history[0])
        self.weights = self._number_weights(history, dated)
        self.pairs = Counter(pair for draw in history for pair in combinations(draw, 2))
        self.triples = Counter(group for draw in history for group in combinations(draw, 3))
        self.pair_scale = max(self.pairs.values(), default=1) * comb(self.size, 2)
        self.triple_scale = max(self.triples.values(), default=1) * max(1, comb(self.size, 3))

        features = [self._features(row) for row in history]
        self.distributions = [_relative(Counter(col)) for col in zip(*features)]
        self.gaps = _relative(Counter(b - a for row in history for a, b in zip(row, row[1:])))
        self.last = set(history[0]) if dated else set()
        self.repeats = _relative(Counter(
            len(set(history[i]).intersection(history[i + 1])) for i in range(dated - 1)
        ))

    def _number_weights(self, history: list[Numbers], dated: int) -> list[float]:
        # Krótsze okresy obejmują tylko losowania z ustaloną kolejnością.
        periods = (min(10, dated), min(30, dated), min(60, dated), len(history))
        frequency = [0.0] * self.pool
        for length, weight in zip(periods, self.profile.windows):
            if length and weight:
                hits = Counter(n for row in history[:length] for n in row)
                for i in range(self.pool):
                    frequency[i] += weight * hits[i + 1] / length
        # Brak dat uniemożliwia ustalenie przerwy od poprzedniego wystąpienia.
        gaps = [dated] * self.pool
        for i in range(dated):
            for number in history[i]:
                if gaps[number - 1] == dated:
                    gaps[number - 1] = i
        freq_z = _standardize(frequency)
        gap_z = _standardize([float(gap) for gap in gaps])
        share = self.profile.frequency / 100
        return [
            exp(0.55 * max(-3.0, min(3.0, share * freq + (1 - share) * gap)))
            for freq, gap in zip(freq_z, gap_z)
        ]

    def _features(self, numbers: Numbers) -> Numbers:
        # Przedziały 1–9, 10–19, ... (ostatni obejmuje też 50, jeśli występuje).
        bands = [0] * (self.pool // 10 + 1)
        for n in numbers:
            bands[n // 10] += 1
        return (
            sum(n % 2 for n in numbers),
            sum(n <= self.pool // 2 for n in numbers),
            sum(numbers) // max(1, self.pool // 4),
            sum(b - a == 1 for a, b in zip(numbers, numbers[1:])),
            *bands,
        )

    def _score(self, numbers: Numbers, pending: list[set[int]]) -> float:
        """Każdy poprawny zestaw ma dodatnią szansę wyboru."""
        features = self._features(numbers)
        structure = sum(dist.get(v, 0.0) for dist, v in zip(self.distributions, features))
        structure += sum(self.gaps.get(b - a, 0.0) for a, b in zip(numbers, numbers[1:])) / (self.size - 1)
        if self.repeats:
            structure += self.repeats.get(len(self.last.intersection(numbers)), 0.0)
        structure /= len(features) + 1 + bool(self.repeats)
        pairs = sum(self.pairs[p] for p in combinations(numbers, 2)) / self.pair_scale
        triples = sum(self.triples[t] for t in combinations(numbers, 3)) / self.triple_scale
        # Dwie wspólne liczby powtarzają również jedną parę, trzy – trzy pary.
        overlap = 0.0
        for other in pending:
            common = len(other.intersection(numbers))
            overlap += common * 0.6 + comb(common, 2)
        p = self.profile
        return exp((p.structure * 4 * structure + p.pairs * 3 * pairs
                    + p.triples * 2 * triples - p.diversity * overlap) / 100)

    def pick(self, rng: Random, pending: list[Numbers]) -> Numbers:
        """Losowanie ważone bez zwracania i miękka ocena kandydatów."""
        blocked = set(pending)
        previous = [set(row) for row in pending]
        candidates: list[Numbers] = []
        population = range(1, self.pool + 1)
        for _ in range(self.SHORTLIST_SIZE):
            ranked = sorted(population, key=lambda n: rng.random() ** (1 / self.weights[n - 1]), reverse=True)
            numbers = tuple(sorted(ranked[:self.size]))
            if numbers not in blocked:
                candidates.append(numbers)
        if not candidates:
            # Na kuponie jest maksymalnie 10 zestawów, najmniejsza pula ma 66 par.
            candidates = [next(row for row in combinations(population, self.size) if row not in blocked)]
        scores = [self._score(row, previous) for row in candidates]
        return rng.choices(candidates, weights=scores, k=1)[0]
