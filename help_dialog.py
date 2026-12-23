"""Instrukcja obsługi dostępna z obu zakładek Lottomatu."""
import flet as ft

from simulation import INITIAL_DRAWS
from statistical_generator import StatisticalGenerator
from ticket import Ticket


type Topic = tuple[ft.IconData, tuple[tuple[str, str], ...]]


class HelpDialog:
    TOPICS: dict[str, Topic] = {
        "Pierwsze kroki": (ft.Icons.TOUR_OUTLINED, (
            ("1. Wybierz grę",
             "W zakładce Generator znajdź sekcję swojej gry. W Lotto wybierasz 6 liczb od 1 do 49. "
             "W Eurojackpot wybierasz 5 liczb od 1 do 50 oraz 2 gwiazdy od 1 do 12."),
            ("2. Przygotuj pierwszy zakład",
             "Kliknij „Generuj liczby”, a potem „Dodaj do kuponu”. Jeśli masz już swoje typy, "
             "wybierz „Własne liczby”, oddziel liczby spacjami i kliknij „Dodaj do kuponu”."),
            ("3. Zapisz kupon",
             "Jeden zestaw liczb to jeden zakład. Możesz dodać kolejne zestawy tej samej gry. "
             "Sprawdź listę i kliknij „Archiwizuj kupon”. Program zapisuje kupon lokalnie. "
             "Samo zapisanie kuponu nie oznacza udziału w losowaniu."),
            ("4. Sprawdź trafienia",
             "Po losowaniu otwórz Archiwum. Kliknij plus przy swoim kuponie, wpisz datę "
             "i wylosowane liczby, a następnie wybierz „Zapisz”. Trafienia zobaczysz w złotych kółkach."),
        )),
        "Generator i kupony": (ft.Icons.SHUFFLE_ROUNDED, (
            ("Losowanie i kopiowanie",
             "„Generuj liczby” losuje zestaw. „Ze statystyk” korzysta z historii wyników i wybranego profilu. "
             "Kolejne losowanie zastępuje podgląd. „Kopiuj” zapisuje w schowku tylko widoczny zestaw. "
             "W Eurojackpot znak | oddziela gwiazdy od liczb głównych."),
            ("Kupon mieszany",
             f"Po każdym losowaniu kliknij „Dodaj do kuponu”. Możesz łączyć do {Ticket.MAX_BETS} różnych zakładów tej samej gry. "
             "Indygo oznacza generator losowy, turkusowy – generator ze statystyk, a bursztynowy – własne liczby. "
             "Kolory pozostają widoczne w archiwum."),
            ("Własne liczby",
             "Wpisz liczby oddzielone spacjami. Gwiazdy wpisz w osobnym polu. W obrębie jednego pola "
             "liczby muszą być różne. Po zatwierdzeniu zestaw od razu trafia na listę. "
             "Zmiana kolejności liczb nie tworzy nowego zakładu."),
            ("Usuwanie i zapis",
             "Krzyżyk usuwa jeden zestaw. „Czyść kupon” opróżnia listę danej gry. "
             "Gdy lista jest pusta, „Archiwizuj kupon” zapisuje zestaw z podglądu. "
             "Gdy lista zawiera zakłady, zapisuje tylko te z listy i czyści podgląd. "
             "Zarchiwizuj kupon przed zamknięciem programu."),
        )),
        "Profile generatora": (ft.Icons.TUNE, (
            ("Jak włączyć generator statystyczny",
             f"Zapisz co najmniej {StatisticalGenerator.MIN_DRAWS} różnych wyników danej gry w Archiwum. "
             "W Generatorze kliknij „Profil”, wybierz ustawienia i kliknij „Zastosuj”. "
             "Program zapamięta jeden profil dla obu gier. Użyj przycisku „Ze statystyk”."),
            ("Zrównoważony, Gorące liczby i Zimne liczby",
             "Zrównoważony nadaje równą wagę częstości i przerwie od ostatniego wystąpienia. "
             "Profil „Gorące liczby” preferuje liczby, które wypadały częściej, a „Zimne liczby” – te, których dłużej nie było."),
            ("Historyczny i Zróżnicowany",
             "Historyczny mocniej uwzględnia pary, trójki i układ liczb, w tym sumę, parzystość i odstępy. "
             "Zróżnicowany ogranicza powtórki liczb i par na kuponie. Generator statystyczny uwzględnia "
             "dodane zakłady i unika powtarzania par gwiazd."),
            ("Własny",
             "Ustaw suwaki od 0 do 100. Jeśli częstość wynosi 70%, na przerwę przypada 30%. "
             "Osobno ustaw wpływ struktury zestawu, par, trójek i różnorodności kuponu. "
             "Wagi ostatnich 10, 30 i 60 losowań oraz całej historii nie muszą sumować się do 100. Okresy się nakładają. "
             "Co najmniej jedna waga okresu musi być większa od zera."),
        )),
        "Symulator": (ft.Icons.SCIENCE_OUTLINED, (
            ("Przygotuj historię",
             f"Wybierz „Generator” → „Symulator”. Potrzebujesz co najmniej {INITIAL_DRAWS + 1} losowań "
             "tej samej gry z jednoznaczną datą. Wyniki bez pewnej daty pozostają w statystykach ogólnych. "
             "Brakujące daty uzupełnisz przy kuponach lub przez ponowny import TXT."),
            ("Uruchom porównanie",
             f"Wybierz grę, liczbę zestawów na kuponie (1–{Ticket.MAX_BETS}) i liczbę powtórzeń (do 100). "
             "Kliknij „Uruchom symulację”. Więcej prób wydłuża obliczenia. "
             "Przycisk „Przerwij” kończy test. Próbne kupony nie trafiają do archiwum."),
            ("Jak przebiega test",
             f"Pierwsze {INITIAL_DRAWS} losowań tworzy historię początkową. Dla każdego następnego losowania "
             "program porównuje aktywny profil z generatorem losowym przy równej liczbie prób. "
             "Profil wykorzystuje wyłącznie wcześniejsze wyniki."),
            ("Jak czytać raport",
             "Porównaj liczbę zestawów w każdym stopniu wygranej, liczbę zestawów bez wygranej "
             "i odsetek wygrywających zestawów. Wyniki mogą się zmieniać między próbami. "
             "Losowania są niezależne, a symulacja nie przewiduje przyszłych wygranych."),
        )),
        "Archiwum": (ft.Icons.INVENTORY_2_OUTLINED, (
            ("Znajdź kupon",
             "Lista pokazuje najnowsze wpisy na górze. W polu „Filtruj” wybierz Lotto, Eurojackpot "
             "lub wszystkie gry. Licznik pod listą pokazuje liczbę widocznych kuponów. "
             "„Odśwież” ponownie wczytuje listę i statystyki. Filtr dotyczy tylko listy."),
            ("Zapisz kupon wpisany ręcznie",
             "Wybierz „Własne liczby” w Archiwum. Wskaż grę, wpisz liczby oddzielone spacjami, a w Eurojackpot "
             "również gwiazdy. Przycisk „Dodaj kolejny zestaw” dodaje wiersz. Kliknij „Archiwizuj kupon”, "
             "aby zapisać osobny kupon. Kupon mieszany przygotujesz w Generatorze."),
            ("Popraw liczby",
             "Kliknij ołówek przy kuponie. Możesz zmienić liczby, dodać zestaw lub usunąć wiersz minusem. "
             "Zostaw co najmniej jeden zestaw i wybierz „Zapisz poprawki”. Poprawione zakłady zachowują "
             "swoje źródła, a dopisane otrzymują kolor własnych liczb."),
            ("Usuń kupon",
             "Kosz w kolumnie „Akcje” usuwa po potwierdzeniu cały kupon wraz z jego wynikiem i wygraną. "
             "Wszystkie zakłady jednego kuponu mają wspólne ID i jeden komplet przycisków."),
        )),
        "Trafienia i wygrane": (ft.Icons.EMOJI_EVENTS_OUTLINED, (
            ("Przypisz wynik do kuponu",
             "W Archiwum kliknij plus w kolumnie „Akcje”. Podaj datę w formacie DD.MM.RRRR lub RRRR-MM-DD "
             "oraz wylosowane liczby i ewentualne gwiazdy. Kliknij „Zapisz”. Ten sam przycisk pozwala "
             "poprawić wynik i datę. W kolumnie „Kupon / losowanie” data wpisu jest nad datą losowania."),
            ("Odczytaj trafienia",
             "Program porównuje każdy zestaw z wynikiem i wyróżnia trafione liczby złotym kolorem. "
             "W Lotto zapis 2/6 oznacza dwie trafione liczby. Od trzech trafień pojawia się nazwa wygranej."),
            ("Stopnie Eurojackpot",
             "W zapisie 4+1 pierwsza liczba oznacza trafione liczby główne, druga – gwiazdy. "
             "Stopnie od I do XII odpowiadają kolejno układom 5+2, 5+1, 5+0, 4+2, 4+1, 3+2, "
             "4+0, 2+2, 3+1, 3+0, 1+2 i 2+1."),
            ("Zapisz kwotę wygranej",
             "Gdy którykolwiek zakład wygrywa, przy kuponie pojawia się symbol dolara. "
             "Kliknij go, wpisz łączną wygraną z całego kuponu, wybierz PLN lub EUR i kliknij „Zapisz”. "
             "Ponowny zapis zastępuje poprzednią kwotę. Po korekcie liczb sprawdź także kwotę."),
        )),
        "Wyniki losowań": (ft.Icons.EVENT_AVAILABLE_OUTLINED, (
            ("Dodaj wynik bez kuponu",
             "Otwórz „Archiwum” → „Wyniki losowań”. Wybierz grę i wpisz datę w formacie DD.MM.RRRR "
             "lub RRRR-MM-DD. Podaj wylosowane liczby, a w Eurojackpot także gwiazdy. "
             "Kliknij „Dodaj wynik”. Data nie może być z przyszłości."),
            ("Kiedy użyć plusa przy kuponie",
             "Osobno zapisane wyniki zasilają statystyki, generator i symulator. "
             "Aby zobaczyć trafienia konkretnego kuponu, wprowadź jego wynik plusem przy tym kuponie. "
             "Wynik przypisany do kuponu również trafia do historii."),
            ("Jak program rozpoznaje powtórki",
             "Każda gra ma osobną historię. Program porównuje wyniki bez względu na kolejność liczb. "
             "W Eurojackpot porównuje też gwiazdy. Identyczny wynik liczy raz, nawet jeśli przypiszesz "
             "go do kilku kuponów. Twoje typy nie blokują dodawania wyników."),
            ("Usuń sam wynik",
             "Wybierz grę i znajdź wpis na liście „Zapisane wyniki”. Kosz przy nim usuwa wynik od razu. "
             "Jeśli taki sam wynik jest przypisany do kuponu, pozostanie w historii."),
        )),
        "Import TXT": (ft.Icons.UPLOAD_FILE, (
            ("Wybierz plik",
             "W oknie „Archiwum” → „Wyniki losowań” kliknij „Lotto z pliku TXT” lub „Eurojackpot z pliku TXT”. "
             "Dla każdej gry przygotuj osobny plik TXT w kodowaniu UTF-8, bez nagłówka. "
             "Każde losowanie umieść w osobnym wierszu."),
            ("Lotto",
             "Po dacie DD.MM.RRRR wpisz przecinek i sześć liczb oddzielonych spacjami.\n"
             "01.01.2026, 25 26 32 38 39 46"),
            ("Eurojackpot",
             "Po dacie DD-MM-RRRR wpisz pięć liczb głównych i dwie gwiazdy. Użyj spacji lub tabulatorów.\n"
             "02-01-2026   10 15 29 34 38   2 9"),
            ("Sprawdź raport",
             "Program podaje liczbę wczytanych i pominiętych wyników. Pomija duplikaty oraz zajęte daty "
             "tej samej gry. Wśród pominiętych wskazuje błędne wiersze, w tym daty z przyszłości "
             "i niewłaściwe liczby. Puste wiersze nie wchodzą do raportu."),
            ("Uzupełnij daty starszych kuponów",
             "Ponowny import może uzupełnić brakującą datę przy już wpisanym wyniku, gdy dopasowanie "
             "jest jednoznaczne. Raport pokazuje liczbę uzupełnionych dat. Zapisane daty pozostają bez zmian."),
        )),
        "Statystyki i ceny": (ft.Icons.BAR_CHART_ROUNDED, (
            ("Win Ratio i Trafność",
             "W panelu statystyk w Archiwum „Win Ratio” podaje odsetek wygrywających kuponów spośród "
             "kuponów z wynikiem. Liczy najlepszy stopień na każdym kuponie. „Trafność” liczy każdy "
             "zakład osobno. Jeden kupon z trzema zestawami daje trzy obserwacje."),
            ("Najczęstsze liczby, pary i trójki",
             "Zestawienia obejmują wyniki losowań, w tym gwiazdy i pary gwiazd Eurojackpot. "
             "Pokazują liczbę wystąpień, odsetek losowań i średnią częstość. "
             "Jeśli dana liczba wystąpiła 5 razy w 20 losowaniach, widzisz 25% i średnio co 4 losowania."),
            ("Finanse",
             "Program sumuje wydatki i wygrane dla każdej gry oraz łącznie. "
             "Koszt kuponu to liczba zestawów pomnożona przez cenę zakładu z chwili zapisu. "
             "Bilans w PLN to wygrane w PLN pomniejszone o wydatki. Kwoty w EUR są pokazane oddzielnie."),
            ("Zmień ceny zakładów",
             "Kliknij „Ceny zakładów” w Archiwum. Wpisz dodatnie ceny w PLN i zapisz zmiany. "
             "Domyślnie program przyjmuje 4,00 zł za Lotto i 12,50 zł za Eurojackpot. "
             "Nowe ceny dotyczą wyłącznie kolejnych kuponów."),
        )),
        "Ustawienia i dane": (ft.Icons.SETTINGS_OUTLINED, (
            ("Przyciski w prawym górnym rogu",
             "Znak zapytania otwiera Pomoc z obu zakładek. Ikona „i” otwiera okno „O programie” "
             "z wersją, informacjami o technologiach i autorze. Słońce lub księżyc przełącza "
             "jasny i ciemny motyw."),
            ("Kopia danych",
             "Zamknij Lottomat i skopiuj plik lottomat_archive.db z katalogu aplikacji w bezpieczne miejsce. "
             "Zawiera kupony, wyniki losowań, ceny i ustawienia profilu. "
             "Przy przenoszeniu programu skopiuj plik do nowego katalogu przed pierwszym uruchomieniem."),
            ("Wyczyść archiwum",
             "Zrób kopię danych przed usunięciem. „Wyczyść archiwum” → „Usuń wszystko” usuwa kupony "
             "obu gier wraz z przypisanymi wynikami i wygranymi, także przy aktywnym filtrze. "
             "Osobno zapisane wyniki losowań, ceny i profil pozostają. W aplikacji nie ma opcji cofnięcia."),
        )),
    }

    def __init__(self, page: ft.Page) -> None:
        self.page = page
        self.menu: list[ft.ListTile] = []
        self.article = ft.Container(expand=True)

    def _select_topic(self, title: str) -> None:
        for item in self.menu:
            item.selected = item.data == title

        sections = self.TOPICS[title][1]
        controls: list[ft.Control] = [
            ft.Text(title, size=21, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
        ]
        for heading, text in sections:
            controls.append(ft.Column([
                ft.Text(heading, size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                ft.Text(text, size=14, selectable=True, style=ft.TextStyle(height=1.4)),
            ], spacing=4, tight=True))

        # Nowy klucz przewija każdy otwierany rozdział do początku.
        self.article.content = ft.ListView(
            controls, key=title, scroll=ft.ScrollMode.ADAPTIVE, spacing=16,
            padding=ft.Padding.only(right=16, bottom=4),
        )

    def _on_click(self, event: ft.Event[ft.ListTile]) -> None:
        self._select_topic(event.control.data)
        self.page.update()

    def _on_select(self, event: ft.Event[ft.Dropdown]) -> None:
        if event.control.value:
            self._select_topic(event.control.value)
            self.page.update()

    def build(self) -> ft.AlertDialog:
        first = next(iter(self.TOPICS))
        width = self.page.width
        layout: ft.Control
        if isinstance(width, (float, int)) and width < 760:
            choice = ft.Dropdown(
                value=first, label="Temat", on_select=self._on_select,
                options=[ft.DropdownOption(key=title) for title in self.TOPICS],
            )
            layout = ft.Column([choice, self.article], spacing=16)
        else:
            self.menu = [
                ft.ListTile(
                    title=ft.Text(title, size=14), leading=ft.Icon(icon, size=19),
                    data=title, on_click=self._on_click, dense=True, min_height=42,
                    min_leading_width=20, horizontal_spacing=10,
                    content_padding=ft.Padding.symmetric(horizontal=12),
                    shape=ft.RoundedRectangleBorder(radius=10),
                    selected_tile_color=ft.Colors.PRIMARY_CONTAINER,
                    selected_color=ft.Colors.ON_PRIMARY_CONTAINER,
                )
                for title, (icon, _) in self.TOPICS.items()
            ]
            layout = ft.Row([
                ft.Column([*self.menu], width=214, spacing=3, scroll=ft.ScrollMode.ADAPTIVE),
                ft.VerticalDivider(width=1),
                self.article,
            ], spacing=20, vertical_alignment=ft.CrossAxisAlignment.STRETCH)

        self._select_topic(first)
        return ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Icon(ft.Icons.HELP_OUTLINE, color=ft.Colors.PRIMARY),
                ft.Text("Pomoc", size=22, weight=ft.FontWeight.BOLD),
            ], tight=True),
            content=ft.Container(content=layout, width=820, height=456),
            actions=[ft.FilledTonalButton(content="Zamknij", on_click=lambda: self.page.pop_dialog())],
        )
