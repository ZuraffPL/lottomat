"""Panel profili i symulacji w zakładce generatora."""
import asyncio
import json
import logging
import sqlite3
from threading import Event

import flet as ft

from archive_tab_flet import ArchiveTabFlet
from generator_profile import GeneratorProfile
from simulation import INITIAL_DRAWS, SimulationResult, simulate
from statistical_generator import StatisticalGenerator


class GeneratorControls:
    SETTING = "statistical_profile"
    CUSTOM = "Własny"
    DESCRIPTIONS = {
        "Zrównoważony": "Równy udział częstości i przerwy od ostatniego wystąpienia.",
        "Gorące liczby": "Większa waga liczb częściej występujących w historii.",
        "Zimne liczby": "Większa waga liczb, których najdłużej nie było w losowaniach.",
        "Historyczny": "Silniejszy wpływ historycznych par, trójek i struktury zestawu.",
        "Zróżnicowany": "Najsilniej ogranicza powtarzanie liczb i par na jednym kuponie.",
        CUSTOM: "Dostosuj wagi dla obu gier. Ustawienie 0 wyłącza wpływ danej cechy.",
    }

    def __init__(self, page: ft.Page, generator: StatisticalGenerator) -> None:
        self.page = page
        self.generator = generator
        self.custom = GeneratorProfile(self.CUSTOM)
        try:
            raw = generator.database.get_setting(self.SETTING)
            if raw:
                name, values = json.loads(raw)
                self.custom = GeneratorProfile(self.CUSTOM, *values)
                generator.profile = self.custom if name == self.CUSTOM else GeneratorProfile.preset(name)
        except (sqlite3.Error, TypeError, ValueError, KeyError):
            logging.exception("Nie można odczytać ustawień generatora")
        self.profile_button = ft.OutlinedButton(
            content=f"Profil · {generator.profile.name}", icon=ft.Icons.TUNE,
            on_click=self.show_profile,
        )

    def build(self) -> ft.Control:
        return ft.Row([
            self.profile_button,
            ft.OutlinedButton(
                content="Symulator", icon=ft.Icons.SCIENCE_OUTLINED,
                on_click=self.show_simulator,
            ),
        ], wrap=True, alignment=ft.MainAxisAlignment.CENTER)

    def show_profile(self) -> None:
        current = self.generator.profile
        choice = ft.Dropdown(
            label="Profil dla Lotto i Eurojackpot", value=current.name,
            options=[ft.DropdownOption(key=name) for name in self.DESCRIPTIONS],
        )
        description = ft.Text(size=13)
        details = ft.Text(size=13)
        error = ft.Text(visible=False, color=ft.Colors.ERROR)
        sliders: list[ft.Slider] = []
        fields = ft.Column(spacing=2)

        def slider_row(label: str, initial: int) -> ft.Row:
            value = ft.Text(str(initial), width=34, text_align=ft.TextAlign.RIGHT)

            def changed(event: ft.Event[ft.Slider]) -> None:
                value.value = str(round(event.control.value or 0))
                value.update()

            slider = ft.Slider(
                min=0, max=100, divisions=100, label="{value}", value=initial,
                on_change=changed, expand=True,
            )
            sliders.append(slider)
            return ft.Row([ft.Text(label, size=13, width=170), slider, value], spacing=4)

        labels = (
            "Częstość (%)", "Struktura zestawu", "Pary", "Trójki", "Różnorodność kuponu",
            "Ostatnie 10 losowań", "Ostatnie 30 losowań", "Ostatnie 60 losowań", "Cała historia",
        )
        for index, (label, initial) in enumerate(zip(labels, self.custom.values)):
            if index == 0:
                fields.controls.append(ft.Text("Pozostała część do 100% przypada na przerwę między wystąpieniami.", size=12))
            if index == 5:
                fields.controls.extend([
                    ft.Divider(),
                    ft.Text("Wagi okresów dla częstości", weight=ft.FontWeight.BOLD),
                    ft.Text("Wagi są względne. Nie muszą sumować się do 100.", size=12),
                ])
            fields.controls.append(slider_row(label, initial))

        def show_choice() -> None:
            name = choice.value or current.name
            description.value = self.DESCRIPTIONS[name]
            fields.visible = name == self.CUSTOM
            details.visible = not fields.visible
            error.visible = False
            if details.visible:
                profile = GeneratorProfile.preset(name)
                details.value = (
                    f"Częstość {profile.frequency}%   ·   Przerwa {100 - profile.frequency}%\n"
                    f"Struktura {profile.structure}   ·   Pary {profile.pairs}   ·   Trójki {profile.triples}\n"
                    f"Różnorodność kuponu {profile.diversity}\n\n"
                    "Ostatnie 10 / 30 / 60 losowań i cała historia\n"
                    + "  /  ".join(f"{weight}%" for weight in profile.windows)
                )

        def select() -> None:
            show_choice()
            dialog.update()

        def apply() -> None:
            name = choice.value or current.name
            try:
                custom = self.custom
                if name == self.CUSTOM:
                    custom = GeneratorProfile(name, *(round(slider.value or 0) for slider in sliders))
                selected = custom if name == self.CUSTOM else GeneratorProfile.preset(name)
                self.generator.database.set_setting(self.SETTING, json.dumps([name, custom.values]))
            except ValueError as ex:
                error.value = str(ex)
            except sqlite3.Error:
                logging.exception("Błąd zapisu profilu")
                error.value = "Nie udało się zapisać ustawień."
            else:
                self.custom = custom
                self.generator.profile = selected
                self.profile_button.content = f"Profil · {selected.name}"
                self.page.pop_dialog()
                self.page.update()
                return
            error.visible = True
            dialog.update()

        choice.on_select = select
        show_choice()
        dialog = ft.AlertDialog(
            title=ft.Text("Generator ze statystyk"), modal=True, scrollable=True,
            content=ft.Container(width=480, content=ft.Column([
                choice, description, details, fields, error,
                ft.Text("Profil wpływa na dobór zestawów. Każde losowanie jest niezależne.", size=12),
            ], tight=True, spacing=12)),
            actions=[
                ft.TextButton(content="Anuluj", on_click=lambda: self.page.pop_dialog()),
                ft.Button(content="Zastosuj", on_click=apply),
            ],
        )
        self.page.show_dialog(dialog)

    @staticmethod
    def _results(game: str, result: SimulationResult) -> list[ft.Control]:
        labels = (
            {(hits, 0): name for hits, (name, _) in ArchiveTabFlet.LOTTO_TIERS.items()}
            if game == "Lotto" else
            {hits: name for hits, (name, _) in ArchiveTabFlet.EURO_TIERS.items()}
        )

        def row(label: str, left: str, right: str, bold: bool = False) -> ft.Row:
            weight = ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL
            return ft.Row([
                ft.Text(label, expand=4, weight=weight, size=13),
                ft.Text(left, expand=3, weight=weight, size=13, text_align=ft.TextAlign.RIGHT),
                ft.Text(right, expand=3, weight=weight, size=13, text_align=ft.TextAlign.RIGHT),
            ])

        stat, baseline = result.statistical, result.random
        wins = sum(stat[key] for key in labels)
        random_wins = sum(baseline[key] for key in labels)
        return [
            ft.Text(f"{result.first_day} – {result.last_day}   ·   {result.draws} losowań", size=13),
            ft.Text(f"Liczba zestawów na każdy generator: {result.trials}", size=13),
            ft.Divider(),
            row("Stopień", "Ze statystyk", "Losowy", True),
            *(row(name, str(stat[key]), str(baseline[key])) for key, name in labels.items()),
            row("Bez wygranej", str(result.trials - wins), str(result.trials - random_wins)),
            ft.Divider(),
            row("Z wygraną", str(wins), str(random_wins), True),
            row("Odsetek", f"{wins / result.trials:.2%}", f"{random_wins / result.trials:.2%}", True),
        ]

    def show_simulator(self) -> None:
        profile = self.generator.profile
        try:
            histories = self.generator.histories(self.generator.database)
        except sqlite3.Error:
            logging.exception("Błąd odczytu historii do symulacji")
            self.page.show_dialog(ft.SnackBar(content=ft.Text("Nie udało się odczytać wyników.")))
            return

        game = ft.Dropdown(
            label="Gra", value="Lotto", expand=3,
            options=[ft.DropdownOption(key=name) for name in histories],
        )
        sets = ft.Dropdown(
            label="Zestawy", value="3", expand=2,
            options=[ft.DropdownOption(key=str(n)) for n in range(1, 11)],
        )
        repeats = ft.Dropdown(
            label="Powtórzenia", value="10", expand=2,
            options=[ft.DropdownOption(key=str(n)) for n in (1, 5, 10, 25, 50, 100)],
        )
        settings = ft.Row([game, sets, repeats])
        info = ft.Text(size=13)
        status = ft.Text(size=13)
        progress = ft.ProgressBar(visible=False)
        results = ft.Column(tight=True, spacing=4, visible=False)
        cancel = Event()

        def reset() -> None:
            rows = histories[game.value or "Lotto"]
            dated = sum(day is not None for day, _ in rows)
            info.value = f"Z datą losowania: {dated}   ·   Bez jednoznacznej daty: {len(rows) - dated}"
            if len(rows) > dated:
                info.value += "\nBrakujące daty uzupełnisz przy kuponie lub ponownym importem pliku."
            start.disabled = dated <= INITIAL_DRAWS
            status.value = (
                f"Historia początkowa: {INITIAL_DRAWS}   ·   Losowania do testu: {dated - INITIAL_DRAWS}"
                if dated > INITIAL_DRAWS else
                f"Potrzeba co najmniej {INITIAL_DRAWS + 1} losowań z jednoznaczną datą."
            )
            results.visible = False

        def changed() -> None:
            reset()
            dialog.update()

        def close() -> None:
            cancel.set()
            self.page.pop_dialog()

        async def run() -> None:
            if start.disabled:
                return
            selected = game.value or "Lotto"
            count, iterations = int(sets.value or "3"), int(repeats.value or "10")
            start.disabled = settings.disabled = True
            results.visible = False
            progress.visible = True
            progress.value = 0
            status.value = "Trwa symulacja…"
            dismiss.content = "Przerwij"
            dialog.update()
            completed = (0, 1)

            def report(done: int, total: int) -> None:
                nonlocal completed
                completed = (done, total)

            try:
                worker = asyncio.create_task(asyncio.to_thread(
                    simulate, selected, histories[selected], profile, count, iterations,
                    progress=report, cancel=cancel,
                ))
                while not worker.done():
                    await asyncio.wait([worker], timeout=0.2)
                    if cancel.is_set():
                        await worker
                        return
                    done, total = completed
                    progress.value = done / total
                    status.value = f"Losowanie {done} z {total}"
                    dialog.update()
                result = await worker
                if result and not cancel.is_set():
                    results.controls = self._results(selected, result)
                    results.visible = True
                    status.value = f"{selected}   ·   {count} zest. × {iterations} powtórzeń na losowanie"
            except ValueError as ex:
                status.value = str(ex)
            finally:
                if not cancel.is_set():
                    dismiss.content = "Zamknij"
                    start.disabled = settings.disabled = progress.visible = False
                    dialog.update()

        start = ft.Button(content="Uruchom symulację", on_click=run)
        dismiss = ft.TextButton(content="Zamknij", on_click=close)
        for field in (game, sets, repeats):
            field.on_select = changed
        reset()
        dialog = ft.AlertDialog(
            title=ft.Text("Symulator historyczny"), modal=True, scrollable=True,
            content=ft.Container(width=510, content=ft.Column([
                ft.Text(f"Profil · {profile.name}", weight=ft.FontWeight.BOLD),
                ft.Text("Każdy test wykorzystuje wyłącznie wcześniejsze losowania. "
                        "Zestawy testowe nie trafiają do archiwum.", size=13),
                settings, info, progress, status, results,
                ft.Text("Wynik porównania może się zmieniać między próbami. "
                        "Nie przewiduje przyszłych wygranych.", size=12, italic=True),
            ], tight=True, spacing=12)),
            actions=[dismiss, start],
        )
        self.page.show_dialog(dialog)
