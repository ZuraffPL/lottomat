import asyncio
import logging
import sqlite3
import subprocess
from pathlib import Path
import flet as ft  # type: ignore
import random
from database import LottomatDatabase, SOURCE_GENERATOR, SOURCE_STATISTICAL
from archive_tab_flet import ArchiveTabFlet
from statistical_generator import StatisticalGenerator
from generator_controls import GeneratorControls
from help_dialog import HelpDialog
from ticket import Ticket
from typing import Any

VERSION = "2.1"


class LottomatApp:
    ERROR_COLOR = "#b91c1c"
    NAV_ICON_COLOR = "#6366f1"
    SPLASH_BACKGROUND = "#160D25"
    SPLASH_TEXT = "#E8DEF4"
    SPLASH_FOOTER = "#C4B5D9"
    SPLASH_MINT = "#70F4CA"
    SPLASH_TRACK = "#36FFFFFF"

    def __init__(self, page: ft.Page):  # type: ignore
        self.page = page
        self.page.title = f"Lottomat v{VERSION} - Generator liczb losowych"
        self.page.window.icon = str(Path(__file__).resolve().parent / "assets" / "lottomat.ico")
        self.page.window_width = 1600  # type: ignore
        self.page.window_height = 1400  # type: ignore
        self.page.window_min_width = 1300  # type: ignore
        self.page.window_min_height = 1300  # type: ignore
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.padding = 0
        self.page.bgcolor = "#ffffff"  # Białe dla jasnego trybu
        
        # Niestandardowy motyw ciemny (grafitowy zamiast czarnego)
        self.page.theme = ft.Theme(
            color_scheme_seed="#6366f1",
        )
        self.page.dark_theme = ft.Theme(
            color_scheme=ft.ColorScheme(
                surface="#1e293b",
                primary="#6366f1",
            )
        )
        
        # Kolory
        self.lotto_color = "#ef4444"
        self.euro_color = "#3b82f6"
        self.star_color = "#fbbf24"
        self.stat_color = "#0d9488"
        
        # Zmienne do przechowywania wylosowanych liczb
        self.lotto_numbers: list[int] = []
        self.euro_main_numbers: list[int] = []
        self.euro_star_numbers: list[int] = []

        # Pochodzenie bieżących liczb przed dodaniem do kuponu
        self.lotto_source = SOURCE_GENERATOR
        self.euro_source = SOURCE_GENERATOR
        self.lotto_source_text = ft.Text("", size=12, color=self.stat_color, weight=ft.FontWeight.BOLD)
        self.euro_source_text = ft.Text("", size=12, color=self.stat_color, weight=ft.FontWeight.BOLD)

        self.lotto_ticket = Ticket("Lotto")
        self.euro_ticket = Ticket("Eurojackpot")

        # Podgląd zakładów przed archiwizacją
        self.lotto_pending_container = ft.Column(spacing=4)
        self.lotto_pending_count_text = ft.Text("Zestawy w kuponie: 0/10", size=12, color="#6b7280")
        self.euro_pending_container = ft.Column(spacing=4)
        self.euro_pending_count_text = ft.Text("Zestawy w kuponie: 0/10", size=12, color="#6b7280")
        
        # Baza danych
        self.database = LottomatDatabase()
        self.stat_generator = StatisticalGenerator(self.database)
        self.stat_controls = GeneratorControls(self.page, self.stat_generator)
        
        self.archive_view = ArchiveTabFlet(self.page, self.database)
        
        # Kontenery na kulki
        self.lotto_balls_container = ft.Row(spacing=10, alignment=ft.MainAxisAlignment.CENTER)
        self.euro_main_balls_container = ft.Row(spacing=10, alignment=ft.MainAxisAlignment.CENTER)
        self.euro_star_balls_container = ft.Row(spacing=10, alignment=ft.MainAxisAlignment.CENTER)
        
        # Tworzenie interfejsu
        self.create_ui()
    
    def create_ball(self, number: int, color: str) -> ft.Container:
        """Tworzenie kulki z numerem"""
        return ft.Container(
            content=ft.Text(
                str(number),
                size=22,
                weight=ft.FontWeight.BOLD,
                color="white",
                text_align=ft.TextAlign.CENTER,
            ),
            width=70,
            height=70,
            border_radius=35,
            bgcolor=color,
            alignment=ft.alignment.Alignment.CENTER,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=8,
                color="#00000040",
                offset=ft.Offset(2, 4),
            ),
        )
    
    def _show_lotto_numbers(self, numbers: list[int], source: str) -> None:
        """Wyświetla wygenerowane liczby Lotto wraz z oznaczeniem ich pochodzenia"""
        self.lotto_numbers = numbers
        self.lotto_source = source
        self.lotto_source_text.value = f"📊 Ze statystyk · {self.stat_generator.profile.name}" if source == SOURCE_STATISTICAL else ""
        self.lotto_balls_container.controls.clear()
        for num in self.lotto_numbers:
            self.lotto_balls_container.controls.append(self.create_ball(num, self.lotto_color))
        self.page.update()  # type: ignore

    def _show_euro_numbers(self, main_numbers: list[int], star_numbers: list[int], source: str) -> None:
        """Wyświetla wygenerowane liczby Eurojackpot wraz z oznaczeniem ich pochodzenia"""
        self.euro_main_numbers = main_numbers
        self.euro_star_numbers = star_numbers
        self.euro_source = source
        self.euro_source_text.value = f"📊 Ze statystyk · {self.stat_generator.profile.name}" if source == SOURCE_STATISTICAL else ""
        self.euro_main_balls_container.controls.clear()
        for num in self.euro_main_numbers:
            self.euro_main_balls_container.controls.append(self.create_ball(num, self.euro_color))
        self.euro_star_balls_container.controls.clear()
        for num in self.euro_star_numbers:
            self.euro_star_balls_container.controls.append(self.create_ball(num, self.star_color))
        self.page.update()  # type: ignore

    def _not_enough_draws_message(self) -> None:
        self.show_snackbar(
            f"Za mało wyników losowań w bazie (min. {StatisticalGenerator.MIN_DRAWS}) – dodaj je w Archiwum → 🎯 Wyniki losowań.",
            "#b91c1c",
        )

    def generate_lotto(self, e: Any) -> None:  # type: ignore
        """Generowanie liczb dla gry Lotto"""
        self._show_lotto_numbers(sorted(random.sample(range(1, 50), 6)), SOURCE_GENERATOR)

    def generate_lotto_statistical(self, e: Any) -> None:  # type: ignore
        """Generowanie liczb Lotto na podstawie statystyk wyników losowań z bazy"""
        try:
            pending = [main for main, _, _ in self.lotto_ticket.bets]
            numbers = self.stat_generator.generate_lotto(pending)
        except sqlite3.Error:
            logging.exception("Błąd odczytu historii Lotto")
            self.show_snackbar("Nie udało się odczytać wyników Lotto.", self.lotto_color)
            return
        if numbers is None:
            self._not_enough_draws_message()
            return
        self._show_lotto_numbers(numbers, SOURCE_STATISTICAL)

    def generate_eurojackpot(self, e: Any) -> None:  # type: ignore
        """Generowanie liczb dla gry Eurojackpot"""
        self._show_euro_numbers(
            sorted(random.sample(range(1, 51), 5)),
            sorted(random.sample(range(1, 13), 2)),
            SOURCE_GENERATOR,
        )

    def generate_eurojackpot_statistical(self, e: Any) -> None:  # type: ignore
        """Generowanie liczb Eurojackpot na podstawie statystyk wyników losowań z bazy"""
        try:
            pending = [(main, stars) for main, stars, _ in self.euro_ticket.bets]
            result = self.stat_generator.generate_eurojackpot(pending)
        except sqlite3.Error:
            logging.exception("Błąd odczytu historii Eurojackpot")
            self.show_snackbar("Nie udało się odczytać wyników Eurojackpot.", self.lotto_color)
            return
        if result is None:
            self._not_enough_draws_message()
            return
        self._show_euro_numbers(result[0], result[1], SOURCE_STATISTICAL)
    
    def _copy_to_clipboard(self, text: str) -> None:
        """Kopiuje tekst do schowka systemowego (Windows)"""
        proc = subprocess.Popen(
            ["clip"],
            stdin=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        proc.communicate(text.encode("utf-16"))

    def copy_lotto_to_clipboard(self, e: Any) -> None:  # type: ignore
        """Kopiowanie liczb Lotto do schowka"""
        if not self.lotto_numbers:
            return
        
        text = " ".join(str(num) for num in self.lotto_numbers)
        self._copy_to_clipboard(text)
        self.show_snackbar("Liczby Lotto skopiowane do schowka! ✓", "#15803d")
    
    def copy_euro_to_clipboard(self, e: Any) -> None:  # type: ignore
        """Kopiowanie liczb Eurojackpot do schowka"""
        if not self.euro_main_numbers or not self.euro_star_numbers:
            return
        
        main_text = " ".join(str(num) for num in self.euro_main_numbers)
        stars_text = " ".join(str(num) for num in self.euro_star_numbers)
        text = f"{main_text} | {stars_text}"
        self._copy_to_clipboard(text)
        self.show_snackbar("Liczby Eurojackpot skopiowane do schowka! ✓", "#15803d")
    
    @staticmethod
    def _pending_ball(number: int, color: str) -> ft.Container:
        return ft.Container(
            content=ft.Text(str(number), size=11, weight=ft.FontWeight.BOLD, color="white"),
            bgcolor=color, width=30, height=30, border_radius=15,
            alignment=ft.alignment.Alignment.CENTER,
        )

    def _remove_pending(self, event: ft.Event[ft.IconButton]) -> None:
        ticket, index = event.control.data
        ticket.bets.pop(index)
        self._refresh_pending(ticket)
        self.page.update()

    def _refresh_pending(self, ticket: Ticket) -> None:
        if ticket.game == "Lotto":
            container, counter = self.lotto_pending_container, self.lotto_pending_count_text
            color = self.lotto_color
        else:
            container, counter = self.euro_pending_container, self.euro_pending_count_text
            color = self.euro_color

        container.controls.clear()
        for i, (main, stars, source) in enumerate(ticket.bets):
            background, accent, label = self.archive_view.source_style(source)
            cells: list[ft.Control] = [
                ft.Text(f"{i + 1}.", size=11, width=18),
                *(self._pending_ball(n, color) for n in main),
            ]
            if stars:
                cells.append(ft.Text("|", size=12))
                cells.extend(self._pending_ball(n, self.star_color) for n in stars)
            cells.extend([
                ft.Text(label, size=11, expand=True, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                ft.IconButton(
                    icon=ft.Icons.CLOSE, icon_size=14, tooltip="Usuń zestaw",
                    data=(ticket, i), on_click=self._remove_pending,
                ),
            ])
            container.controls.append(ft.Container(
                content=ft.Row(cells, spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                bgcolor=background, border=ft.Border.only(left=ft.BorderSide(4, accent)),
                border_radius=6, padding=ft.Padding.symmetric(horizontal=6), tooltip=label,
            ))
        counter.value = f"Zestawy w kuponie: {len(ticket.bets)}/{ticket.MAX_BETS}"

    def _custom_bet_button(self, ticket: Ticket) -> ft.OutlinedButton:
        return ft.OutlinedButton(
            content="✏️ Własne liczby", on_click=lambda: self._show_custom_bet(ticket),
            tooltip=f"Dodaj własny zestaw do kuponu {ticket.game}",
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=16, vertical=12)),
        )

    def _show_custom_bet(self, ticket: Ticket) -> None:
        is_euro = ticket.game == "Eurojackpot"
        main = ft.TextField(
            label="Liczby główne (5 z 1–50)" if is_euro else "Liczby Lotto (6 z 1–49)",
            hint_text="np. 1 12 23 34 45" if is_euro else "np. 1 12 23 34 45 49",
            autofocus=True, width=380,
        )
        stars = ft.TextField(label="Gwiazdy (2 z 1–12)", hint_text="np. 3 7", visible=is_euro, width=380)
        error = ft.Text(visible=False, color=ft.Colors.ERROR)

        def add() -> None:
            try:
                ticket.add_custom(main.value or "", stars.value or "")
            except ValueError as ex:
                error.value = str(ex)
                error.visible = True
                self.page.update()
                return
            self.page.pop_dialog()
            self._refresh_pending(ticket)
            self.page.update()

        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(f"Własne liczby – {ticket.game}"),
            content=ft.Column([main, stars, error], tight=True, spacing=14),
            actions=[
                ft.TextButton(content="Anuluj", on_click=lambda: self.page.pop_dialog()),
                ft.Button(content="Dodaj do kuponu", on_click=add),
            ],
        ))

    def _add_to_lotto_pending(self, e: ft.Event[ft.OutlinedButton]) -> None:
        if not self.lotto_numbers:
            self.show_snackbar("Najpierw wygeneruj liczby!", self.ERROR_COLOR)
            return
        try:
            self.lotto_ticket.add(self.lotto_numbers, [], self.lotto_source)
        except ValueError as ex:
            self.show_snackbar(str(ex), self.lotto_color)
            return
        self._refresh_pending(self.lotto_ticket)
        self.lotto_numbers = []
        self.lotto_source_text.value = ""
        self.lotto_balls_container.controls.clear()
        self.page.update()

    def _add_to_euro_pending(self, e: ft.Event[ft.OutlinedButton]) -> None:
        if not self.euro_main_numbers or not self.euro_star_numbers:
            self.show_snackbar("Najpierw wygeneruj liczby!", self.ERROR_COLOR)
            return
        try:
            self.euro_ticket.add(self.euro_main_numbers, self.euro_star_numbers, self.euro_source)
        except ValueError as ex:
            self.show_snackbar(str(ex), self.lotto_color)
            return
        self._refresh_pending(self.euro_ticket)
        self.euro_main_numbers = []
        self.euro_star_numbers = []
        self.euro_source_text.value = ""
        self.euro_main_balls_container.controls.clear()
        self.euro_star_balls_container.controls.clear()
        self.page.update()

    def _clear_pending(self, ticket: Ticket) -> None:
        ticket.bets.clear()
        self._refresh_pending(ticket)
        self.page.update()

    def archive_lotto(self, e: Any) -> None:  # type: ignore
        """Archiwizuje kupon Lotto (wszystkie zestawy z kuponu lub bieżący)"""
        if self.lotto_ticket.bets:
            sets_to_save = [main for main, _, _ in self.lotto_ticket.bets]
            sources = [source for _, _, source in self.lotto_ticket.bets]
        elif self.lotto_numbers:
            sets_to_save = [self.lotto_numbers[:]]
            sources = [self.lotto_source]
        else:
            self.show_snackbar("Najpierw wygeneruj lub dodaj liczby do kuponu!", "#b91c1c")
            return

        try:
            self.database.add_lotto_record(sets_to_save, source=sources)
        except (sqlite3.Error, ValueError):
            logging.exception("Błąd zapisu kuponu Lotto")
            self.show_snackbar("Nie udało się zapisać kuponu Lotto.", self.ERROR_COLOR)
            return
        self.lotto_ticket.bets.clear()
        self._refresh_pending(self.lotto_ticket)
        self.lotto_numbers = []
        self.lotto_source_text.value = ""
        self.lotto_balls_container.controls.clear()
        n = len(sets_to_save)
        label = f"{n} zestawy" if n in (2, 3, 4) else (f"{n} zestawów" if n > 4 else "1 zestaw")
        self.show_snackbar(f"Kupon Lotto ({label}) dodany do archiwum! 💾", "#1d4ed8")
        self.archive_view.refresh_archive()

    def archive_eurojackpot(self, e: Any) -> None:  # type: ignore
        """Archiwizuje kupon Eurojackpot (wszystkie zestawy z kuponu lub bieżący)"""
        if self.euro_ticket.bets:
            main_sets = [main for main, _, _ in self.euro_ticket.bets]
            star_sets = [stars for _, stars, _ in self.euro_ticket.bets]
            sources = [source for _, _, source in self.euro_ticket.bets]
        elif self.euro_main_numbers and self.euro_star_numbers:
            main_sets = [self.euro_main_numbers[:]]
            star_sets = [self.euro_star_numbers[:]]
            sources = [self.euro_source]
        else:
            self.show_snackbar("Najpierw wygeneruj lub dodaj liczby do kuponu!", "#b91c1c")
            return

        try:
            self.database.add_eurojackpot_record(main_sets, star_sets, source=sources)
        except (sqlite3.Error, ValueError):
            logging.exception("Błąd zapisu kuponu Eurojackpot")
            self.show_snackbar("Nie udało się zapisać kuponu Eurojackpot.", self.ERROR_COLOR)
            return
        self.euro_ticket.bets.clear()
        self._refresh_pending(self.euro_ticket)
        self.euro_main_numbers = []
        self.euro_star_numbers = []
        self.euro_source_text.value = ""
        self.euro_main_balls_container.controls.clear()
        self.euro_star_balls_container.controls.clear()
        n = len(main_sets)
        label = f"{n} zestawy" if n in (2, 3, 4) else (f"{n} zestawów" if n > 4 else "1 zestaw")
        self.show_snackbar(f"Kupon Eurojackpot ({label}) dodany do archiwum! 💾", "#1d4ed8")
        self.archive_view.refresh_archive()
    
    def show_snackbar(self, message: str, color: str) -> None:
        """Pokazanie komunikatu snackbar"""
        self.page.show_dialog(  # type: ignore
            ft.SnackBar(
                content=ft.Text(message, color="white"),
                bgcolor=color,
                duration=2000,
            )
        )
    
    def create_lotto_section(self) -> ft.Container:
        """Tworzenie sekcji dla gry Lotto"""
        return ft.Container(
            content=ft.Column(
                [
                    # Nagłówek
                    ft.Row(
                        [
                            ft.Text("🔴 Lotto", size=24, weight=ft.FontWeight.BOLD, color=self.lotto_color),
                            ft.Text("6 liczb z 49", size=14, color="#6b7280"),
                        ],
                        spacing=15,
                    ),
                    ft.Container(height=10),
                    
                    # Przyciski generowania (losowy / ze statystyk)
                    ft.Row(
                        [
                            ft.Button(
                                content="🎲 Generuj liczby",
                                on_click=self.generate_lotto,
                                style=ft.ButtonStyle(
                                    bgcolor=self.lotto_color,
                                    color="white",
                                    padding=ft.Padding.symmetric(horizontal=30, vertical=18),
                                    text_style=ft.TextStyle(size=16, weight=ft.FontWeight.BOLD),
                                ),
                                height=55,
                            ),
                            ft.Button(
                                content="📊 Ze statystyk",
                                tooltip="Generuje zestaw na podstawie statystyk wyników losowań zapisanych w bazie",
                                on_click=self.generate_lotto_statistical,
                                style=ft.ButtonStyle(
                                    bgcolor=self.stat_color,
                                    color="white",
                                    padding=ft.Padding.symmetric(horizontal=30, vertical=18),
                                    text_style=ft.TextStyle(size=16, weight=ft.FontWeight.BOLD),
                                ),
                                height=55,
                            ),
                        ],
                        spacing=10,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Container(height=15),
                    
                    # Kontener na kulki
                    ft.Container(
                        content=self.lotto_balls_container,
                        bgcolor="#f8fafc",
                        border_radius=10,
                        padding=20,
                        height=120,
                        alignment=ft.alignment.Alignment.CENTER,
                    ),
                    self.lotto_source_text,
                    ft.Container(height=15),
                    
                    # Przyciski akcji
                    ft.Row(
                        [
                            ft.OutlinedButton(
                                content="📋 Kopiuj",
                                on_click=self.copy_lotto_to_clipboard,
                                style=ft.ButtonStyle(
                                    padding=ft.Padding.symmetric(horizontal=20, vertical=12),
                                ),
                            ),
                            ft.OutlinedButton(
                                content="➕ Dodaj do kuponu",
                                on_click=self._add_to_lotto_pending,
                                style=ft.ButtonStyle(
                                    padding=ft.Padding.symmetric(horizontal=20, vertical=12),
                                ),
                            ),
                            self._custom_bet_button(self.lotto_ticket),
                        ],
                        wrap=True,
                        spacing=10,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Container(height=12),

                    # Kupon – lista zestawów oczekujących na archiwizację
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        self.lotto_pending_count_text,
                                        ft.TextButton(
                                            "Czyść kupon",
                                            on_click=lambda: self._clear_pending(self.lotto_ticket),
                                            style=ft.ButtonStyle(color="#9ca3af"),
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                self.lotto_pending_container,
                            ],
                            spacing=4,
                            tight=True,
                        ),
                        bgcolor="#f8fafc",
                        border_radius=10,
                        padding=10,
                    ),
                    ft.Container(height=10),

                    # Przycisk archiwizacji kuponu
                    ft.Button(
                        content="💾 Archiwizuj kupon",
                        on_click=self.archive_lotto,
                        style=ft.ButtonStyle(
                            bgcolor="#1d4ed8",
                            color="white",
                            padding=ft.Padding.symmetric(horizontal=30, vertical=15),
                            text_style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD),
                        ),
                        height=50,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0,
            ),
            padding=25,

            border_radius=15,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=10,
                color="#0000001A",
                offset=ft.Offset(0, 2),
            ),
        )
    
    def create_eurojackpot_section(self) -> ft.Container:
        """Tworzenie sekcji dla gry Eurojackpot"""
        return ft.Container(
            content=ft.Column(
                [
                    # Nagłówek
                    ft.Row(
                        [
                            ft.Text("⭐ Eurojackpot", size=24, weight=ft.FontWeight.BOLD, color=self.euro_color),
                            ft.Text("5 z 50 + 2 z 12", size=14, color="#6b7280"),
                        ],
                        spacing=15,
                    ),
                    ft.Container(height=10),
                    
                    # Przyciski generowania (losowy / ze statystyk)
                    ft.Row(
                        [
                            ft.Button(
                                content="🎲 Generuj liczby",
                                on_click=self.generate_eurojackpot,
                                style=ft.ButtonStyle(
                                    bgcolor=self.euro_color,
                                    color="white",
                                    padding=ft.Padding.symmetric(horizontal=30, vertical=18),
                                    text_style=ft.TextStyle(size=16, weight=ft.FontWeight.BOLD),
                                ),
                                height=55,
                            ),
                            ft.Button(
                                content="📊 Ze statystyk",
                                tooltip="Generuje zestaw na podstawie statystyk wyników losowań zapisanych w bazie",
                                on_click=self.generate_eurojackpot_statistical,
                                style=ft.ButtonStyle(
                                    bgcolor=self.stat_color,
                                    color="white",
                                    padding=ft.Padding.symmetric(horizontal=30, vertical=18),
                                    text_style=ft.TextStyle(size=16, weight=ft.FontWeight.BOLD),
                                ),
                                height=55,
                            ),
                        ],
                        spacing=10,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Container(height=15),
                    
                    # Liczby główne
                    ft.Text("Liczby główne:", size=13, weight=ft.FontWeight.BOLD, color="#1f2937"),
                    ft.Container(height=5),
                    ft.Container(
                        content=self.euro_main_balls_container,
                        bgcolor="#f8fafc",
                        border_radius=10,
                        padding=20,
                        height=120,
                        alignment=ft.alignment.Alignment.CENTER,
                    ),
                    ft.Container(height=15),
                    
                    # Gwiazdy
                    ft.Text("Gwiazdy:", size=13, weight=ft.FontWeight.BOLD, color="#1f2937"),
                    ft.Container(height=5),
                    ft.Container(
                        content=self.euro_star_balls_container,
                        bgcolor="#f8fafc",
                        border_radius=10,
                        padding=20,
                        height=120,
                        alignment=ft.alignment.Alignment.CENTER,
                    ),
                    self.euro_source_text,
                    ft.Container(height=15),
                    
                    # Przyciski akcji
                    ft.Row(
                        [
                            ft.OutlinedButton(
                                content="📋 Kopiuj",
                                on_click=self.copy_euro_to_clipboard,
                                style=ft.ButtonStyle(
                                    padding=ft.Padding.symmetric(horizontal=20, vertical=12),
                                ),
                            ),
                            ft.OutlinedButton(
                                content="➕ Dodaj do kuponu",
                                on_click=self._add_to_euro_pending,
                                style=ft.ButtonStyle(
                                    padding=ft.Padding.symmetric(horizontal=20, vertical=12),
                                ),
                            ),
                            self._custom_bet_button(self.euro_ticket),
                        ],
                        wrap=True,
                        spacing=10,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Container(height=12),

                    # Kupon – lista zestawów oczekujących na archiwizację
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        self.euro_pending_count_text,
                                        ft.TextButton(
                                            "Czyść kupon",
                                            on_click=lambda: self._clear_pending(self.euro_ticket),
                                            style=ft.ButtonStyle(color="#9ca3af"),
                                        ),
                                    ],
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                ),
                                self.euro_pending_container,
                            ],
                            spacing=4,
                            tight=True,
                        ),
                        bgcolor="#f8fafc",
                        border_radius=10,
                        padding=10,
                    ),
                    ft.Container(height=10),

                    # Przycisk archiwizacji kuponu
                    ft.Button(
                        content="💾 Archiwizuj kupon",
                        on_click=self.archive_eurojackpot,
                        style=ft.ButtonStyle(
                            bgcolor="#1d4ed8",
                            color="white",
                            padding=ft.Padding.symmetric(horizontal=30, vertical=15),
                            text_style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD),
                        ),
                        height=50,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0,
            ),
            padding=25,
            border_radius=15,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=10,
                color="#0000001A",
                offset=ft.Offset(0, 2),
            ),
        )
    
    @staticmethod
    def _logo(size: int) -> ft.Image:
        return ft.Image(
            src="lottomat.png", width=size, height=size, fit=ft.BoxFit.CONTAIN,
            exclude_from_semantics=True,
        )

    @staticmethod
    def _wordmark(size: int, color: str | None = None) -> ft.Text:
        return ft.Text(
            "Lottomat", size=size, color=color, weight=ft.FontWeight.W_800,
            style=ft.TextStyle(letter_spacing=-size * 0.012, height=1.1),
        )

    def create_generator_tab(self) -> ft.Container:
        """Tworzenie zakładki generatora"""
        return ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=ft.Row([
                            self._logo(64),
                            ft.Column([
                                self._wordmark(32),
                                ft.Text("Generator szczęśliwych liczb", size=15),
                            ], spacing=3, tight=True),
                        ], spacing=12, tight=True),
                        padding=ft.Padding.only(top=20, bottom=14),
                        alignment=ft.alignment.Alignment.CENTER,
                    ),
                    self.stat_controls.build(),
                    
                    # Sekcje gier obok siebie (2 kolumny)
                    ft.ResponsiveRow(
                        [
                            ft.Container(
                                content=self.create_lotto_section(),
                                col={"sm": 12, "md": 6},
                                padding=10,
                            ),
                            ft.Container(
                                content=self.create_eurojackpot_section(),
                                col={"sm": 12, "md": 6},
                                padding=10,
                            ),
                        ],
                        spacing=0,
                    ),
                ],
                scroll=ft.ScrollMode.AUTO,
                spacing=0,
            ),
            padding=ft.Padding.symmetric(horizontal=20),
            expand=True,
        )
    
    def create_archive_tab(self) -> ft.Container:
        """Tworzenie zakładki archiwum"""
        return self.archive_view.build()
    
    def switch_tab(self, e: Any) -> None:  # type: ignore
        """Przełączanie między zakładkami"""
        if e.control.data == "generator":
            self.generator_container.visible = True
            self.archive_container.visible = False
            self.generator_btn.style = ft.ButtonStyle(bgcolor="#6366f1", color="white")
            self.archive_btn.style = ft.ButtonStyle(bgcolor="transparent", color="#6366f1")
        else:
            self.generator_container.visible = False
            self.archive_container.visible = True
            self.generator_btn.style = ft.ButtonStyle(bgcolor="transparent", color="#6366f1")
            self.archive_btn.style = ft.ButtonStyle(bgcolor="#6366f1", color="white")
        self.page.update()  # type: ignore
    
    def toggle_theme(self, e: Any) -> None:  # type: ignore
        """Przełączanie trybu jasny/ciemny"""
        if self.page.theme_mode == ft.ThemeMode.LIGHT:
            self.page.theme_mode = ft.ThemeMode.DARK
            self.page.bgcolor = "#1e293b"
            e.control.icon = ft.Icons.DARK_MODE
            e.control.tooltip = "Przełącz na tryb jasny"
        else:
            self.page.theme_mode = ft.ThemeMode.LIGHT
            self.page.bgcolor = "#ffffff"
            e.control.icon = ft.Icons.LIGHT_MODE
            e.control.tooltip = "Przełącz na tryb ciemny"
        self._refresh_pending(self.lotto_ticket)
        self._refresh_pending(self.euro_ticket)
        self.archive_view.refresh_archive()

    def show_help(self, event: ft.Event[ft.IconButton]) -> None:
        self.page.show_dialog(HelpDialog(self.page).build())

    def show_about(self, e: Any) -> None:  # type: ignore
        """Dialog O programie"""
        def close(ev: Any) -> None:  # type: ignore
            dialog.open = False
            self.page.update()  # type: ignore

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                self._logo(36),
                ft.Text(f"Lottomat v{VERSION}", size=18, weight=ft.FontWeight.BOLD),
            ], tight=True),
            content=ft.Column(
                [
                    ft.Text("Generator liczb losowych dla gier liczbowych", size=13, color="#6b7280"),
                    ft.Container(height=12),
                    ft.Text("Stack technologiczny", size=13, weight=ft.FontWeight.BOLD),
                    ft.Container(height=4),
                    ft.Text("• Python 3.14", size=12),
                    ft.Text("• Flet (Flutter-based UI)", size=12),
                    ft.Text("• SQLite3", size=12),
                    ft.Container(height=12),
                    ft.Text("Autor", size=13, weight=ft.FontWeight.BOLD),
                    ft.Container(height=4),
                    ft.Text("Marcin Żurawicz", size=12),
                ],
                tight=True,
                spacing=2,
            ),
            actions=[
                ft.TextButton("Zamknij", on_click=close),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.overlay.append(dialog)  # type: ignore
        dialog.open = True
        self.page.update()  # type: ignore

    def create_ui(self) -> None:
        """Tworzenie interfejsu użytkownika"""
        # Tworzenie kontenerów dla zakładek
        self.generator_container = self.create_generator_tab()
        self.archive_container = self.create_archive_tab()
        self.archive_container.visible = False
        
        # Przyciski nawigacji
        self.generator_btn = ft.Button(
            content="Generator",
            icon=ft.Icons.SHUFFLE_ROUNDED,
            data="generator",
            on_click=self.switch_tab,
            style=ft.ButtonStyle(bgcolor="#6366f1", color="white"),
            height=50,
        )
        
        self.archive_btn = ft.Button(
            content="📚 Archiwum",
            data="archive",
            on_click=self.switch_tab,
            style=ft.ButtonStyle(bgcolor="transparent", color="#6366f1"),
            height=50,
        )
        
        theme_btn = ft.IconButton(
            icon=ft.Icons.LIGHT_MODE,
            icon_color=self.NAV_ICON_COLOR,
            tooltip="Przełącz na tryb ciemny",
            on_click=self.toggle_theme,
        )

        help_btn = ft.IconButton(
            icon=ft.Icons.HELP_OUTLINE,
            icon_color=self.NAV_ICON_COLOR,
            tooltip="Pomoc",
            on_click=self.show_help,
        )

        about_btn = ft.IconButton(
            icon=ft.Icons.INFO_OUTLINE,
            icon_color=self.NAV_ICON_COLOR,
            tooltip="O programie",
            on_click=self.show_about,
        )
        
        # Layout
        nav_bar = ft.Row(
            [
                ft.Row(
                    [self.generator_btn, self.archive_btn],
                    spacing=10,
                ),
                ft.Row([help_btn, about_btn, theme_btn], spacing=4),
            ],
            spacing=20,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        
        content = ft.Column(
            [
                ft.Container(content=nav_bar, padding=10),
                ft.Stack(
                    [
                        self.generator_container,
                        self.archive_container,
                    ],
                    expand=True,
                ),
            ],
            expand=True,
            spacing=0,
        )
        
        progress = ft.ProgressBar(
            value=0, width=208, bar_height=4, border_radius=2,
            color=self.SPLASH_MINT, bgcolor=self.SPLASH_TRACK,
            semantics_label="Uruchamianie Lottomatu",
        )
        splash = self._build_splash(progress)
        self.page.overlay.append(splash)
        self.page.add(content)
        self.page.run_task(self._show_splash, splash, progress)

    def _build_splash(self, progress: ft.ProgressBar) -> ft.Container:
        """Ekran startowy z lokalną grafiką i skalowalnym tekstem."""
        return ft.Container(
            left=0, right=0, top=0, bottom=0,
            bgcolor=self.SPLASH_BACKGROUND,
            image=ft.DecorationImage(src="splash.png", fit=ft.BoxFit.COVER),
            animate_opacity=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
            content=ft.Column([
                ft.Container(expand=True),
                self._logo(152),
                ft.Container(height=14),
                self._wordmark(60, "white"),
                ft.Container(height=8),
                ft.Text(
                    "Generator liczb i archiwum kuponów", size=17,
                    color=self.SPLASH_TEXT, text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=34),
                progress,
                ft.Container(expand=True),
                ft.Text(
                    f"Marcin Żurawicz   ·   v{VERSION}", size=13,
                    color=self.SPLASH_FOOTER, text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=26),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0),
        )

    async def _show_splash(self, splash: ft.Container, progress: ft.ProgressBar) -> None:
        """Wypełnia pasek i łagodnie odsłania generator."""
        steps = 40
        try:
            for step in range(1, steps + 1):
                await asyncio.sleep(2.3 / steps)
                progress.value = step / steps
                progress.update()
            splash.opacity = 0
            splash.update()
            await asyncio.sleep(0.2)
        finally:
            self.page.overlay.remove(splash)
            self.page.update()


def main(page: ft.Page):  # type: ignore
    LottomatApp(page)


if __name__ == "__main__":
    ft.run(main)  # type: ignore
