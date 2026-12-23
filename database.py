"""Moduł do zarządzania bazą danych archiwum"""
import sqlite3
from contextlib import closing
from datetime import datetime

from draw_results import DrawEntry

type Record = tuple[int, str, str, str | None, str | None, str | None, str, float | None, str | None, float | None, str, str | None]

# Pochodzenie zakładu w archiwum
SOURCE_GENERATOR = "generator"  # bazowy generator losowy
SOURCE_CUSTOM = "custom"  # własne liczby wpisane ręcznie
SOURCE_STATISTICAL = "statistical"  # generator oparty na statystykach z wyników losowań


type DrawResult = tuple[int, str, str, str, str | None]  # (id, game_type, draw_date, numbers, extra_numbers)
type DrawKey = tuple[tuple[int, ...], tuple[int, ...]]


class LottomatDatabase:
    def __init__(self, db_name: str = "lottomat_archive.db") -> None:
        """Inicjalizacja połączenia z bazą danych"""
        self.db_name = db_name
        self.create_tables()
    
    def create_tables(self) -> None:
        """Tworzenie tabel w bazie danych"""
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS archive (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    game_type TEXT NOT NULL,
                    numbers TEXT NOT NULL,
                    extra_numbers TEXT,
                    actual_numbers TEXT,
                    actual_extra_numbers TEXT,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            # Same wyniki losowań (bez kuponu) – uwzględniane w statystykach
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS draw_results (
                    id INTEGER PRIMARY KEY,
                    game_type TEXT NOT NULL,
                    draw_date TEXT NOT NULL,
                    numbers TEXT NOT NULL,
                    extra_numbers TEXT DEFAULT NULL,
                    UNIQUE (game_type, draw_date)
                )
            """)
            # Migracja: dodaj nowe kolumny jeśli nie istnieją
            self._migrate_database(cursor)
            self._ensure_default_settings(cursor)
    
    def _migrate_database(self, cursor: sqlite3.Cursor) -> None:
        """Migracja bazy danych - dodanie brakujących kolumn"""
        cursor.execute("PRAGMA table_info(archive)")
        columns = [column[1] for column in cursor.fetchall()]

        if 'actual_numbers' not in columns:
            cursor.execute("ALTER TABLE archive ADD COLUMN actual_numbers TEXT")

        if 'actual_extra_numbers' not in columns:
            cursor.execute("ALTER TABLE archive ADD COLUMN actual_extra_numbers TEXT")

        if 'prize_amount' not in columns:
            cursor.execute("ALTER TABLE archive ADD COLUMN prize_amount REAL")

        if 'prize_currency' not in columns:
            cursor.execute("ALTER TABLE archive ADD COLUMN prize_currency TEXT")

        if 'ticket_price' not in columns:
            cursor.execute("ALTER TABLE archive ADD COLUMN ticket_price REAL")
            # Wypełnij istniejące rekordy domyślnymi cenami zakładu
            cursor.execute("UPDATE archive SET ticket_price = 4.0 WHERE game_type = 'Lotto' AND ticket_price IS NULL")
            cursor.execute("UPDATE archive SET ticket_price = 12.5 WHERE game_type = 'Eurojackpot' AND ticket_price IS NULL")

        if 'source' not in columns:
            cursor.execute("ALTER TABLE archive ADD COLUMN source TEXT DEFAULT 'generator'")

        if 'draw_date' not in columns:
            cursor.execute("ALTER TABLE archive ADD COLUMN draw_date TEXT DEFAULT NULL")

    def _ensure_default_settings(self, cursor: sqlite3.Cursor) -> None:
        """Ustawia domyślne wartości w tabeli settings jeśli nie istnieją"""
        defaults = [("lotto_price", "4.0"), ("eurojackpot_price", "12.5")]
        for key, value in defaults:
            cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))

    def get_setting(self, key: str) -> str | None:
        """Pobiera wartość ustawienia"""
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = cursor.fetchone()
            return row[0] if row else None

    def set_setting(self, key: str, value: str) -> None:
        """Zapisuje wartość ustawienia"""
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))

    def get_lotto_price(self) -> float:
        """Pobiera aktualną cenę zakładu Lotto"""
        val = self.get_setting("lotto_price")
        return float(val) if val is not None else 4.0

    def get_eurojackpot_price(self) -> float:
        """Pobiera aktualną cenę zakładu Eurojackpot"""
        val = self.get_setting("eurojackpot_price")
        return float(val) if val is not None else 12.5

    def _get_next_id(self, cursor: sqlite3.Cursor) -> int:
        """Zwraca najniższe wolne ID (wypełnia luki po usuniętych rekordach)"""
        cursor.execute("SELECT id FROM archive ORDER BY id")
        existing: set[int] = {row[0] for row in cursor.fetchall()}
        i = 1
        while i in existing:
            i += 1
        return i
    
    @staticmethod
    def _encode_sources(source: str | list[str], count: int) -> str:
        """Tylko mieszane kupony wymagają listy źródeł w kolejności zestawów."""
        sources = [source] * count if isinstance(source, str) else source
        if not sources or len(sources) != count:
            raise ValueError("Każdy zestaw musi mieć przypisane źródło.")
        if any(s not in (SOURCE_GENERATOR, SOURCE_STATISTICAL, SOURCE_CUSTOM) for s in sources):
            raise ValueError("Nieznane źródło zestawu.")
        return sources[0] if len(set(sources)) == 1 else "|".join(sources)

    @staticmethod
    def get_set_sources(source: str, count: int) -> list[str]:
        """Starsze i jednorodne kupony mają jedno wspólne źródło."""
        if "|" not in source:
            return [source] * count
        return source.split("|")

    def add_lotto_record(
        self, sets: list[list[int]], ticket_price: float | None = None, source: str | list[str] = SOURCE_GENERATOR,
    ) -> int:
        """Dodanie rekordu Lotto do archiwum. `sets` to lista zestawów 6 liczb (maks. 10).
        Format zapisu: zestawy oddzielone '|', liczby wewnątrz zestawu oddzielone ','.
        `source` – wspólne źródło lub lista źródeł kolejnych zestawów.
        """
        sources = self._encode_sources(source, len(sets))
        if ticket_price is None:
            ticket_price = self.get_lotto_price()
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            numbers_str = "|".join(",".join(str(n) for n in s) for s in sets)
            record_id = self._get_next_id(cursor)
            cursor.execute("""
                INSERT INTO archive (id, game_type, numbers, created_date, ticket_price, source)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (record_id, "Lotto", numbers_str, datetime.now().isoformat(timespec='seconds'), ticket_price, sources))
            return record_id

    def add_eurojackpot_record(
        self,
        main_sets: list[list[int]],
        star_sets: list[list[int]],
        ticket_price: float | None = None,
        source: str | list[str] = SOURCE_GENERATOR,
    ) -> int:
        """Dodanie rekordu Eurojackpot do archiwum.
        `main_sets` – lista zestawów liczb głównych; `star_sets` – lista zestawów gwiazd.
        Zestawy main_sets[i] i star_sets[i] tworzą parę. Maks. 10 zestawów.
        `source` – wspólne źródło lub lista źródeł kolejnych zestawów.
        """
        sources = self._encode_sources(source, len(main_sets))
        if ticket_price is None:
            ticket_price = self.get_eurojackpot_price()
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            main_str = "|".join(",".join(str(n) for n in s) for s in main_sets)
            stars_str = "|".join(",".join(str(n) for n in s) for s in star_sets)
            record_id = self._get_next_id(cursor)
            cursor.execute("""
                INSERT INTO archive (id, game_type, numbers, extra_numbers, created_date, ticket_price, source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (record_id, "Eurojackpot", main_str, stars_str, datetime.now().isoformat(timespec='seconds'), ticket_price, sources))
            return record_id

    def get_all_records(self) -> list[Record]:
        """Pobranie wszystkich rekordów z archiwum"""
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, game_type, numbers, extra_numbers, actual_numbers, actual_extra_numbers, created_date,
                       prize_amount, prize_currency, ticket_price, COALESCE(source, 'generator'), draw_date
                FROM archive
                ORDER BY created_date DESC
            """)
            return cursor.fetchall()
    
    def get_records_by_game(self, game_type: str) -> list[Record]:
        """Pobranie rekordów dla konkretnej gry"""
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, game_type, numbers, extra_numbers, actual_numbers, actual_extra_numbers, created_date,
                       prize_amount, prize_currency, ticket_price, COALESCE(source, 'generator'), draw_date
                FROM archive
                WHERE game_type = ?
                ORDER BY created_date DESC
            """, (game_type,))
            return cursor.fetchall()
    
    def delete_record(self, record_id: int) -> None:
        """Usunięcie rekordu z archiwum"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM archive WHERE id = ?", (record_id,))
    
    def clear_all(self) -> None:
        """Wyczyszczenie całego archiwum"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM archive")
    
    @staticmethod
    def _draw_key(numbers: str, extra: str | None) -> DrawKey:
        """Kolejność liczb w każdej z dwóch pul nie ma znaczenia."""
        def sorted_numbers(text: str) -> tuple[int, ...]:
            return tuple(sorted(int(n) for n in text.split(",") if n.strip()))

        return sorted_numbers(numbers), sorted_numbers(extra or "")

    def add_draw_results(self, game_type: str, entries: list[DrawEntry]) -> list[int]:
        """Zapisuje nowe wyniki w jednej transakcji i zwraca przydzielone ID."""
        return self.import_draw_results(game_type, entries, fill_dates=False)[0]

    def import_draw_results(
        self, game_type: str, entries: list[DrawEntry], *, fill_dates: bool = True
    ) -> tuple[list[int], int]:
        """Zwraca ID nowych wyników i liczbę kuponów, którym uzupełniono datę."""
        if not entries:
            return [], 0
        added: list[int] = []
        filled = 0
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            # Zablokuj równoległy zapis na czas sprawdzania i dodawania wyników.
            conn.execute("BEGIN IMMEDIATE")
            rows = conn.execute("""
                SELECT NULL, draw_date, numbers, extra_numbers FROM draw_results WHERE game_type = ?
                UNION ALL
                SELECT id, draw_date, actual_numbers, actual_extra_numbers FROM archive
                WHERE game_type = ? AND actual_numbers IS NOT NULL
            """, (game_type, game_type))
            known: set[DrawKey] = set()
            missing: dict[DrawKey, list[int]] = {}
            dates: dict[DrawKey, set[str]] = {}
            by_date: dict[str, set[DrawKey]] = {}
            for ticket_id, day, main, stars in rows:
                key = self._draw_key(main, stars)
                known.add(key)
                if day:
                    dates.setdefault(key, set()).add(day)
                    by_date.setdefault(day, set()).add(key)
                elif ticket_id is not None:
                    missing.setdefault(key, []).append(ticket_id)

            used_dates = set(by_date)
            if fill_dates and missing:
                imported: set[DrawKey] = set()
                for day, main, stars in entries:
                    key = self._draw_key(main, stars)
                    imported.add(key)
                    dates.setdefault(key, set()).add(day)
                    by_date.setdefault(day, set()).add(key)
                for key, ids in missing.items():
                    # Ani dwa terminy dla jednego wyniku, ani dwa wyniki z tej samej daty
                    # nie pozwalają wiarygodnie przypisać daty do starego kuponu.
                    if key not in imported or len(dates[key]) != 1:
                        continue
                    day = next(iter(dates[key]))
                    if len(by_date[day]) == 1:
                        cursor = conn.executemany(
                            "UPDATE archive SET draw_date = ? WHERE id = ? AND draw_date IS NULL",
                            [(day, ticket_id) for ticket_id in ids],
                        )
                        filled += cursor.rowcount

            # Wypełniaj luki w ID bez ponownego odczytu tabeli dla każdego wiersza.
            used_ids = {row[0] for row in conn.execute("SELECT id FROM draw_results")}
            result_id = 1
            for draw_date, numbers, extra in entries:
                key = self._draw_key(numbers, extra)
                if key in known or draw_date in used_dates:
                    continue
                while result_id in used_ids:
                    result_id += 1
                cursor = conn.execute("""
                    INSERT INTO draw_results (id, game_type, draw_date, numbers, extra_numbers)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(game_type, draw_date) DO NOTHING
                """, (result_id, game_type, draw_date, numbers, extra))
                if cursor.rowcount:
                    known.add(key)
                    added.append(result_id)
                    result_id += 1
        return added, filled

    def add_draw_result(self, game_type: str, draw_date: str, numbers: str, extra_numbers: str | None = None) -> int | None:
        """Zwraca ID lub None, gdy w tej grze istnieje już taki wynik lub wpis z tej daty."""
        added = self.add_draw_results(game_type, [(draw_date, numbers, extra_numbers)])
        return added[0] if added else None

    def get_draw_results(self, game_type: str | None = None) -> list[DrawResult]:
        """Pobranie zapisanych wyników losowań (opcjonalnie dla jednej gry), od najnowszych"""
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            if game_type is None:
                cursor.execute("""
                    SELECT id, game_type, draw_date, numbers, extra_numbers
                    FROM draw_results
                    ORDER BY draw_date DESC, id DESC
                """)
            else:
                cursor.execute("""
                    SELECT id, game_type, draw_date, numbers, extra_numbers
                    FROM draw_results
                    WHERE game_type = ?
                    ORDER BY draw_date DESC, id DESC
                """, (game_type,))
            return cursor.fetchall()

    def delete_draw_result(self, result_id: int) -> None:
        """Usunięcie zapisanego wyniku losowania"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM draw_results WHERE id = ?", (result_id,))

    def update_ticket_numbers(
        self, record_id: int, numbers: str, extra_numbers: str | None = None, *, sources: list[str] | None = None,
    ) -> None:
        """Zapisuje poprawione liczby i odpowiadające im źródła w jednej operacji."""
        source = self._encode_sources(sources, len(numbers.split("|"))) if sources is not None else None
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE archive
                SET numbers = ?, extra_numbers = ?, source = COALESCE(?, source)
                WHERE id = ?
            """, (numbers, extra_numbers, source, record_id))

    def update_actual_result(
        self, record_id: int, actual_numbers: str, actual_extra_numbers: str | None = None,
        draw_date: str | None = None,
    ) -> None:
        """Aktualizacja faktycznego wyniku losowania"""
        with closing(sqlite3.connect(self.db_name)) as conn, conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE archive 
                SET actual_numbers = ?, actual_extra_numbers = ?, draw_date = ?
                WHERE id = ?
            """, (actual_numbers, actual_extra_numbers, draw_date, record_id))

    def update_prize_amount(self, record_id: int, prize_amount: float, prize_currency: str) -> None:
        """Aktualizacja kwoty wygranej dla rekordu"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE archive
                SET prize_amount = ?, prize_currency = ?
                WHERE id = ?
            """, (prize_amount, prize_currency, record_id))
