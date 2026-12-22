"""Parametry wspólne dla generatora i testów historycznych."""
from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class GeneratorProfile:
    name: str = "Zrównoważony"
    frequency: int = 50  # reszta do 100 to waga przerwy od wystąpienia
    structure: int = 50
    pairs: int = 40
    triples: int = 10
    diversity: int = 40
    recent_10: int = 20
    recent_30: int = 30
    recent_60: int = 20
    entire: int = 30

    PRESETS: ClassVar[dict[str, tuple[int, int, int, int, int]]] = {
        "Zrównoważony": (50, 50, 40, 10, 40),
        "Gorące liczby": (85, 35, 30, 5, 35),
        "Zimne liczby": (15, 35, 30, 5, 35),
        "Historyczny": (60, 90, 85, 15, 30),
        "Zróżnicowany": (50, 35, 25, 5, 100),
    }

    @classmethod
    def preset(cls, name: str) -> GeneratorProfile:
        return cls(name, *cls.PRESETS[name])

    @property
    def windows(self) -> tuple[int, int, int, int]:
        return self.recent_10, self.recent_30, self.recent_60, self.entire

    @property
    def values(self) -> tuple[int, ...]:
        return (self.frequency, self.structure, self.pairs, self.triples, self.diversity, *self.windows)

    def __post_init__(self) -> None:
        if any(type(v) is not int or not 0 <= v <= 100 for v in self.values):
            raise ValueError("Wagi muszą mieścić się w zakresie 0–100.")
        if not sum(self.windows):
            raise ValueError("Nadaj dodatnią wagę przynajmniej jednemu okresowi.")
