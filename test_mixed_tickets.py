"""Kupony mieszane na tymczasowej bazie, bez uruchamiania okna aplikacji."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import flet as ft

from database import LottomatDatabase, SOURCE_CUSTOM, SOURCE_GENERATOR, SOURCE_STATISTICAL
from lottomat_flet import LottomatApp
from ticket import Ticket


class MixedTicketTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = self.enterContext(TemporaryDirectory())
        self.db = LottomatDatabase(str(Path(folder) / "tickets.db"))
        self.page = Mock(overlay=[])
        with patch("lottomat_flet.LottomatDatabase", return_value=self.db):
            self.app = LottomatApp(self.page)

    def assert_colors(self, group: ft.Control, expected: list[str]) -> None:
        assert isinstance(group, ft.Column)
        self.assertEqual(len(group.controls), len(expected))
        for row, color in zip(group.controls, expected):
            assert isinstance(row, ft.Container)
            self.assertEqual(row.bgcolor, color)

    @staticmethod
    def _find_button(group: ft.Control, tooltip: str) -> ft.IconButton:
        controls = [group]
        while controls:
            control = controls.pop()
            if isinstance(control, ft.IconButton) and control.tooltip == tooltip:
                return control
            if isinstance(control, ft.Container) and control.content is not None:
                controls.append(control.content)
            elif isinstance(control, (ft.Column, ft.Row)):
                controls.extend(control.controls)
        raise AssertionError(f"Brak przycisku {tooltip}")

    def test_lotto_sources_and_colors_survive_archiving(self) -> None:
        app = self.app
        app._show_lotto_numbers([1, 2, 3, 4, 5, 6], SOURCE_GENERATOR)
        app._add_to_lotto_pending(Mock())
        app._show_custom_bet(app.lotto_ticket)
        dialog = self.page.show_dialog.call_args.args[0]
        main, _, error = dialog.content.controls
        main.value = "6 5 4 3 2 1"
        dialog.actions[-1].on_click()
        self.assertTrue(error.visible)
        self.assertEqual(len(app.lotto_ticket.bets), 1)
        main.value = "12 11 10 9 8 7"
        dialog.actions[-1].on_click()
        with patch.object(app.stat_generator, "generate_lotto", return_value=[13, 14, 15, 16, 17, 18]) as generate:
            app.generate_lotto_statistical(Mock())
            generate.assert_called_once_with([[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]])
        app._add_to_lotto_pending(Mock())

        light = ["#E0E7FF", "#FEF3C7", "#D1FAE5"]
        dark = ["#1b2547", "#33290f", "#10332a"]
        self.assert_colors(app.lotto_pending_container, light)
        app.toggle_theme(Mock())
        self.assert_colors(app.lotto_pending_container, dark)
        app.archive_lotto(Mock())
        self.assertFalse(app.lotto_ticket.bets)
        record, = LottomatDatabase(self.db.db_name).get_all_records()
        self.assertEqual(record[2], "1,2,3,4,5,6|7,8,9,10,11,12|13,14,15,16,17,18")
        self.assertEqual(self.db.get_set_sources(record[10], 3), [SOURCE_GENERATOR, SOURCE_CUSTOM, SOURCE_STATISTICAL])
        group, = app.archive_view.records_list.controls
        self.assert_colors(group, dark)
        app.toggle_theme(Mock())
        group, = app.archive_view.records_list.controls
        self.assert_colors(group, light)

    def test_eurojackpot_removal_and_edit_keep_stars_with_sources(self) -> None:
        app = self.app
        main = [1, 2, 3, 4, 5]
        app._show_euro_numbers(main, [1, 2], SOURCE_GENERATOR)
        app._add_to_euro_pending(Mock())
        app.euro_ticket.add_custom("1 2 3 4 5", "3 4")
        app._show_euro_numbers([6, 7, 8, 9, 10], [5, 6], SOURCE_STATISTICAL)
        app._add_to_euro_pending(Mock())
        remove = self._find_button(app.euro_pending_container.controls[1], "Usuń zestaw")
        app._remove_pending(Mock(control=remove))
        app.euro_ticket.add_custom("1 2 3 4 5", "8 7")
        app.archive_eurojackpot(Mock())
        record, = self.db.get_records_by_game("Eurojackpot")
        self.assertEqual(record[3], "1,2|5,6|7,8")
        self.assertEqual(self.db.get_set_sources(record[10], 3), [SOURCE_GENERATOR, SOURCE_STATISTICAL, SOURCE_CUSTOM])

        self.db.update_actual_result(record[0], "6,7,8,9,10", "5,6", "2024-01-02")
        app.archive_view.refresh_archive()
        group, = app.archive_view.records_list.controls
        edit = self._find_button(group, "Edytuj wpisane liczby")
        app.archive_view.handle_edit_numbers(Mock(control=edit))
        dialog = self.page.overlay[-1]
        entries, _, add = dialog.content.content.controls
        entries.controls[0].controls[-1].on_click(Mock())
        entries.controls[0].controls[1].value = "6 7 8 9 11"
        add.on_click(Mock())
        entries.controls[-1].controls[1].value = "11 12 13 14 15"
        entries.controls[-1].controls[2].value = "9 10"
        dialog.actions[-1].on_click(Mock())
        edited, = self.db.get_all_records()
        self.assertEqual(edited[2:4], ("6,7,8,9,11|1,2,3,4,5|11,12,13,14,15", "5,6|7,8|9,10"))
        self.assertEqual(self.db.get_set_sources(edited[10], 3), [SOURCE_STATISTICAL, SOURCE_CUSTOM, SOURCE_CUSTOM])
        self.assertEqual((edited[0], edited[4], edited[5], edited[11]), (record[0], "6,7,8,9,10", "5,6", "2024-01-02"))

    def test_limit_duplicates_and_custom_validation(self) -> None:
        ticket = Ticket("Eurojackpot")
        ticket.add([1, 2, 3, 4, 5], [1, 2], SOURCE_GENERATOR)
        for stars in ("2 1", "3 3", "0 1", "12 13", "5", ""):
            with self.subTest(stars=stars), self.assertRaises(ValueError):
                ticket.add_custom("5 4 3 2 1", stars)
        for n in range(3, 12):
            ticket.add_custom("1 2 3 4 5", f"1 {n}")
        with self.assertRaises(ValueError):
            ticket.add([6, 7, 8, 9, 10], [1, 12], SOURCE_STATISTICAL)
        self.assertEqual(len(ticket.bets), 10)

    def test_single_source_uses_original_format(self) -> None:
        sets = [[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]]
        self.db.add_lotto_record(sets, source=SOURCE_CUSTOM)
        self.db.add_lotto_record(sets, source=[SOURCE_STATISTICAL, SOURCE_STATISTICAL])
        with self.assertRaises(ValueError):
            self.db.add_lotto_record(sets, source=[SOURCE_GENERATOR])
        records = self.db.get_all_records()
        self.assertCountEqual([row[10] for row in records], [SOURCE_CUSTOM, SOURCE_STATISTICAL])
        for record in records:
            self.assertEqual(self.db.get_set_sources(record[10], 2), [record[10], record[10]])
        self.app.archive_view.refresh_archive()
        self.assertTrue(all(isinstance(row, ft.Container) for row in self.app.archive_view.records_list.controls))
