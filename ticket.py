"""Zakłady z różnych źródeł na jednym kuponie."""
from database import SOURCE_CUSTOM
from draw_results import parse_bet_numbers


type Bet = tuple[list[int], list[int], str]  # liczby główne, gwiazdy, źródło


class Ticket:
    MAX_BETS = 10

    def __init__(self, game: str) -> None:
        self.game = game
        self.bets: list[Bet] = []

    def add(self, main: list[int], stars: list[int], source: str) -> None:
        if len(self.bets) >= self.MAX_BETS:
            raise ValueError(f"Maksymalnie {self.MAX_BETS} zestawów w kuponie!")
        numbers, extra = sorted(main), sorted(stars)
        if any(m == numbers and s == extra for m, s, _ in self.bets):
            raise ValueError("Ten zestaw już jest na kuponie.")
        self.bets.append((numbers, extra, source))

    def add_custom(self, main: str, stars: str) -> None:
        numbers, extra = parse_bet_numbers(self.game, main, stars)
        self.add(numbers, extra, SOURCE_CUSTOM)
