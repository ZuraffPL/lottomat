"""Walidacja liczb na kuponach oraz wyników losowań."""
from datetime import date, datetime


type DrawEntry = tuple[str, str, str | None]  # data ISO, liczby główne, gwiazdy


def _parse_group(text: str, count: int, max_value: int, label: str) -> list[int]:
    """Sprawdza i porządkuje jedną pulę liczb."""
    try:
        nums = [int(x) for x in text.replace(",", " ").split()]
    except ValueError:
        raise ValueError("Wprowadź poprawne liczby całkowite oddzielone spacjami!") from None
    if len(nums) != count:
        raise ValueError(f"{label}: wymagane dokładnie {count} liczb!")
    if any(n < 1 or n > max_value for n in nums):
        raise ValueError(f"{label}: liczby muszą być z zakresu 1-{max_value}!")
    if len(set(nums)) != count:
        raise ValueError(f"{label}: liczby nie mogą się powtarzać!")
    return sorted(nums)


def parse_bet_numbers(game: str, main: str, extra: str) -> tuple[list[int], list[int]]:
    if game == "Lotto":
        return _parse_group(main, 6, 49, "Liczby"), []
    return _parse_group(main, 5, 50, "Liczby główne"), _parse_group(extra, 2, 12, "Gwiazdy")


def parse_draw_numbers(game: str, main: str, extra: str) -> tuple[str, str | None]:
    numbers, stars = parse_bet_numbers(game, main, extra)
    return ",".join(map(str, numbers)), ",".join(map(str, stars)) or None


def parse_lotto_file(text: str) -> tuple[list[DrawEntry], int]:
    """Czyta datę DD.MM.RRRR i sześć liczb po przecinku."""
    return _parse_draw_file(text, "Lotto")


def parse_eurojackpot_file(text: str) -> tuple[list[DrawEntry], int]:
    """Czyta datę DD-MM-RRRR, pięć liczb głównych i dwie gwiazdy."""
    return _parse_draw_file(text, "Eurojackpot")


def _parse_draw_file(text: str, game: str) -> tuple[list[DrawEntry], int]:
    """Zwraca poprawne wyniki i liczbę błędnych wierszy. Pomija puste linie."""
    entries: list[DrawEntry] = []
    invalid = 0
    today = date.today()
    is_lotto = game == "Lotto"
    date_format = "%d.%m.%Y" if is_lotto else "%d-%m-%Y"
    main_count, extra_count = (6, 0) if is_lotto else (5, 2)
    for line in text.splitlines():
        if not line.strip():
            continue
        if is_lotto:
            date_text, _, numbers = line.partition(",")
            fields = numbers.split()
        else:
            date_text, *fields = line.split()
        if len(fields) != main_count + extra_count or not all(n.isdecimal() for n in fields):
            invalid += 1
            continue
        try:
            draw_date = datetime.strptime(date_text.strip(), date_format).date()
            main, stars = parse_draw_numbers(
                game,
                " ".join(fields[:main_count]),
                " ".join(fields[main_count:]),
            )
        except ValueError:
            invalid += 1
            continue
        if draw_date > today:
            invalid += 1
            continue
        entries.append((draw_date.isoformat(), main, stars))
    return entries, invalid
