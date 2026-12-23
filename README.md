# <img src="assets/lottomat.png" width="36" alt=""> Lottomat

[![Wersja 2.1](https://img.shields.io/badge/wersja-2.1-6366f1)](https://github.com/ZuraffPL/lottomat/releases/tag/v2.1)
![Python 3.14](https://img.shields.io/badge/Python-3.14-15803d)
![Flet 1.0.0](https://img.shields.io/badge/Flet-1.0.0-3b82f6)
[![Licencja CC BY 4.0](https://img.shields.io/badge/licencja-CC%20BY%204.0-blue)](LICENSE)

Lottomat to aplikacja na Windows do tworzenia kuponów **Lotto** i **Eurojackpot**, sprawdzania trafień i prowadzenia własnego archiwum. Możesz wczytać historię losowań z plików TXT, a w symulatorze porównać wybrany profil generatora z generatorem losowym.

[Instalacja](#instalacja-na-windows) · [Aktualizacja](#aktualizacja-do-wersji-21) · [Kupony](#kupony-i-archiwum) · [Pomoc](#pomoc-w-aplikacji) · [Import TXT](#import-wyników-z-plików-txt) · [Profile](#profile-generatora) · [Symulator](#symulator-historyczny)

## Nowości w wersji 2.1

- **Kupony mieszane** pozwalają połączyć zakłady losowe, zakłady ze statystyk i własne liczby na jednym kuponie tej samej gry. Każdy zakład zachowuje kolor swojego źródła.
- **Pomoc** pod przyciskiem **?** zawiera 10 tematów z instrukcjami i przykładami dla obu gier.
- **Nowe logo** z miętową kulą numer 7 pojawia się na ekranie startowym, w Generatorze, w oknie „O programie” i na ikonie okna Windows.

## Instalacja na Windows

Wersję 2.1 przetestowano z Pythonem 3.14.7 i Flet 1.0.0. Obsługę SQLite zapewnia standardowa biblioteka Pythona.

1. Pobierz [kod źródłowy wersji 2.1 w pliku ZIP](https://github.com/ZuraffPL/lottomat/archive/refs/tags/v2.1.zip) i rozpakuj archiwum.
2. Otwórz PowerShell w katalogu zawierającym plik `Uruchom_Lottomat.bat`.
3. Utwórz środowisko, zainstaluj Flet i uruchom aplikację.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install flet==1.0.0
.\Uruchom_Lottomat.bat
```

Przy kolejnych uruchomieniach wystarczy dwukrotnie kliknąć `Uruchom_Lottomat.bat`. Skrypt korzysta z Pythona w katalogu `.venv`.

Aby pobrać najnowszy kod z gałęzi `master`, sklonuj repozytorium. Następnie wykonaj polecenia z kroku 3 w katalogu `lottomat`.

```powershell
git clone https://github.com/ZuraffPL/lottomat.git
cd lottomat
```

## Aktualizacja do wersji 2.1

1. Zamknij aplikację i zrób kopię pliku `lottomat_archive.db`. Zawiera kupony, wyniki, ceny zakładów i ustawienia profilu.
2. Rozpakuj [wersję 2.1](https://github.com/ZuraffPL/lottomat/archive/refs/tags/v2.1.zip) razem z katalogiem `assets`. Jeśli aktualizujesz program w dotychczasowym katalogu, zachowaj plik bazy. Jeśli korzystasz z nowego katalogu, skopiuj do niego bazę przed pierwszym uruchomieniem.
3. W nowym katalogu przygotuj środowisko zgodnie z [instrukcją instalacji](#instalacja-na-windows). Aplikację uruchom plikiem `Uruchom_Lottomat.bat`.

Przy przejściu z wersji 2.0 struktura bazy pozostaje bez zmian. Starsze kupony zachowują dotychczasowe kolory. Przy aktualizacji z wersji sprzed 2.0 program automatycznie dodaje osobne pole na datę losowania. Brakujące daty możesz wpisać przy kuponach lub uzupełnić przez ponowny import TXT.

## Kupony i archiwum

| Gra | Liczby główne | Gwiazdy | Domyślna cena zestawu |
|---|---|---|---|
| Lotto | 6 z 49 | — | 4,00 zł |
| Eurojackpot | 5 z 50 | 2 z 12 | 12,50 zł |

### Jak utworzyć kupon mieszany

W zakładce **Generator** wybierz sekcję Lotto lub Eurojackpot. Na jednym kuponie możesz umieścić do **10 różnych zestawów** tej samej gry, w dowolnej kolejności.

| Źródło zakładu | Jak dodać zestaw | Kolor |
|---|---|---|
| Generator losowy | Kliknij **Generuj liczby** → **Dodaj do kuponu**. | Indygo |
| Generator ze statystyk | Kliknij **Ze statystyk** → **Dodaj do kuponu**. Potrzebujesz co najmniej 10 różnych wyników danej gry. | Turkusowy |
| Własne liczby | Kliknij **Własne liczby**, wpisz liczby oddzielone spacjami i wybierz **Dodaj do kuponu**. Gwiazdy wpisz w osobnym polu. | Bursztynowy |

Przycisk **Kopiuj** przenosi do schowka zestaw z podglądu. Krzyżyk usuwa pojedynczy zakład z listy, a **Czyść kupon** opróżnia listę danej gry.

**Archiwizuj kupon** zapisuje wszystkie zakłady z listy jako jeden kupon. Jeśli w podglądzie jest jeszcze jeden zestaw, najpierw dodaj go do listy, aby również go zapisać. Przy pustej liście możesz zarchiwizować sam zestaw z podglądu.

### Jak sprawdzić kupon

W **Archiwum** kliknij plus przy kuponie, podaj datę i wynik losowania, a następnie kliknij **Zapisz**. Program zaznaczy trafienia dla każdego zakładu osobno. Jeśli któryś zakład wygrywa, kliknij symbol dolara i wpisz łączną wygraną z kuponu w PLN lub EUR.

Ołówek pozwala poprawić liczby, usunąć zestaw lub dopisać kolejny zakład. Poprawione zakłady zachowują swoje kolory, a dopisane otrzymują kolor własnych liczb. Przycisk **Własne liczby** w Archiwum tworzy osobny kupon.

Panel statystyk pokazuje trafienia, wydatki, wygrane, bilans oraz częstość występowania liczb, par i trójek. Zmiana ceny zakładu dotyczy tylko nowych kuponów.

## Pomoc w aplikacji

Kliknij **?** po lewej stronie przycisku **O programie** w Generatorze lub Archiwum. Wybierz rozdział ze spisu treści. W wąskim oknie skorzystaj z listy **Temat**. Instrukcja prowadzi od pierwszego kuponu przez profile, symulację i import wyników aż po statystyki, ustawienia i kopię danych. Działa w jasnym i ciemnym motywie.

## Import wyników z plików TXT

Otwórz **Archiwum → Wyniki losowań**. Na dole okna wybierz **Lotto z pliku TXT** lub **Eurojackpot z pliku TXT**. Przygotuj osobny plik UTF-8 dla każdej gry, bez nagłówka, z jednym losowaniem w wierszu.

**Lotto** wymaga daty `DD.MM.RRRR`, przecinka i sześciu liczb oddzielonych spacjami.

```text
01.01.2026, 25 26 32 38 39 46
03.01.2026, 7 10 21 22 42 45
```

**Eurojackpot** wymaga daty `DD-MM-RRRR`, pięciu liczb głównych i dwóch gwiazd. Pola mogą być oddzielone spacjami lub tabulatorami.

```text
02-01-2026   10 15 29 34 38   2 9
06-01-2026   21 23 30 33 38   8 12
```

Import zasila historię losowań. Aby sprawdzić trafienia konkretnego kuponu, użyj [plusa przy kuponie](#jak-sprawdzić-kupon).

Po imporcie aplikacja podaje liczbę dodanych i pominiętych wyników oraz, w razie potrzeby, liczbę błędnych wierszy i uzupełnionych dat kuponów.

- Import i ręczne dodawanie sprawdzają wyniki zapisane samodzielnie oraz przypisane do kuponów. Typy gracza nie blokują importu.
- W obrębie gry identyczny wynik jest liczony raz, niezależnie od kolejności liczb i daty dodania kuponu. W Eurojackpot muszą zgadzać się także obie gwiazdy.
- Jeżeli pod daną datą widnieje już inny wynik tej gry, import zachowuje istniejący wpis. Puste wiersze pomija bez wliczania ich do raportu. Błędne daty, daty z przyszłości i niepoprawne zestawy liczb zalicza do błędnych wierszy.

## Profile generatora

Przycisk **Ze statystyk** wymaga co najmniej **10 różnych wyników** wybranej gry. Otwórz **Generator → Profil**, wybierz ustawienia i kliknij **Zastosuj**. Aplikacja zapamięta profil wspólny dla obu gier.

| Profil | Jak dobiera zestawy |
|---|---|
| Zrównoważony | Nadaje równą wagę częstości i przerwie od ostatniego wystąpienia liczby. |
| Gorące liczby | Preferuje liczby częściej występujące w historii. |
| Zimne liczby | Zwiększa wagę liczb, których najdłużej nie było w losowaniach. |
| Historyczny | Mocniej uwzględnia pary, trójki i strukturę wcześniejszych wyników. |
| Zróżnicowany | Najsilniej ogranicza powtarzanie liczb i par na jednym kuponie. |
| Własny | Pozwala regulować wpływ poszczególnych cech i okresów historii. |

Generator sprowadza częstość i długość przerwy do wspólnej skali. Domyślne wagi częstości wynoszą 20% dla ostatnich 10 losowań, 30% dla ostatnich 30, 20% dla ostatnich 60 i 30% dla całej historii. Okresy nakładają się na siebie.

Generator ocenia kandydatów m.in. na podstawie sumy liczb, parzystości, przedziałów, odstępów i powtórek z ostatniego losowania. Nietypowy układ nadal może zostać wybrany. Przy tworzeniu kolejnych zestawów generator bierze pod uwagę zawartość kuponu i unika powtarzania par gwiazd.

## Symulator historyczny

Wybierz **Generator → Symulator**, ustaw grę, liczbę zestawów na kuponie (1–10) oraz liczbę powtórzeń (do 100). Kliknij **Uruchom symulację**.

Symulator potrzebuje co najmniej **51 losowań z jednoznaczną datą**. Pierwsze 50 tworzy historię początkową. Przy każdym następnym kroku aktywny profil korzysta wyłącznie z wcześniejszych wyników. Oba generatory przygotowują tyle samo zestawów. Raport porównuje liczbę trafień według stopni wygranej i odsetek wygrywających zestawów.

Symulację można przerwać. Próbne kupony nie trafiają do archiwum. Wyniki bez jednoznacznej daty pozostają w statystykach ogólnych, ale są pomijane w symulacji i obliczeniach zależnych od kolejności losowań.

> Losowania są niezależne. Wynik symulacji opisuje wcześniejsze próby i nie pozwala przewidzieć przyszłych wygranych.

## Pliki projektu i testy

| Plik | Rola |
|---|---|
| `lottomat_flet.py` | Uruchamianie aplikacji, generator i tworzenie kuponów |
| `help_dialog.py` | Okno Pomocy i instrukcja obsługi |
| `assets/` | Logo, ikona Windows i tło ekranu startowego |
| `ticket.py` | Zakłady na kuponie, ich źródła, limit i kontrola duplikatów |
| `archive_tab_flet.py` | Archiwum, import i statystyki |
| `database.py` | Obsługa SQLite i aktualizacja struktury bazy |
| `draw_results.py` | Walidacja liczb na kuponach i odczyt wyników obu gier |
| `generator_controls.py` | Okna ustawień profilu i symulatora |
| `generator_profile.py` | Profile i regulowane wagi |
| `statistical_generator.py` | Porządkowanie historii i generowanie zestawów |
| `number_pool.py` | Obliczanie wag liczb i ocena zestawów |
| `simulation.py` | Porównanie generatorów na danych historycznych |
| `test_statistical_generator.py` | Testy generatora, dat i symulacji |
| `test_mixed_tickets.py` | Testy łączenia źródeł, kolorów i edycji kuponów |
| `Uruchom_Lottomat.bat` | Skrypt uruchamiający dla Windows |

Testy korzystają z danych testowych i tymczasowych baz SQLite. Uruchom je w katalogu projektu.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

## Autor

**Marcin Żurawicz**

---

## Historia wersji

| Wersja | Zmiany |
|---|---|
| [2.1](https://github.com/ZuraffPL/lottomat/releases/tag/v2.1) | Kupony mieszane, osobny kolor źródła każdego zakładu, wbudowana Pomoc, nowe logo, ikona Windows i ekran startowy |
| [2.0](https://github.com/ZuraffPL/lottomat/releases/tag/v2.0) | Import TXT obu gier, wykrywanie duplikatów, osobne daty losowań, sześć profili generatora, ocena zestawów i symulator historyczny |
| 1.8 | Generator ze statystyk i kolorowanie wierszy archiwum według pochodzenia kuponu |
| 1.7 | Zapisywanie wyników bez kuponu, średnie odstępy między wystąpieniami i jednokrotne zliczanie identycznych wyników |
| 1.6 | Edycja liczb kuponu w archiwum i poprawki zgodności z Flet 0.80+ |
| 1.5 | Najczęstsze pary gwiazd, częstotliwość liczb i poprawki czytelności w trybie ciemnym |
| 1.4 | Statystyki par i trójek, poprawki schowka oraz archiwizacji własnych liczb |
| 1.3 | Kwoty wygranych, statystyki finansowe i zarządzanie cenami zakładów |
| 1.2 | Kupony wielozestawowe i automatyczna wysokość wierszy archiwum |
| 1.1 | Archiwum zakładów, statystyki, własne liczby i tryb ciemny |
| 1.0 | Pierwsza wersja generatora Lotto i Eurojackpot |

## Licencja

Projekt jest udostępniony na licencji [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
