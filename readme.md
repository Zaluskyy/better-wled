# Better WLED – łatwe łączenie lampki z Wi‑Fi

Fork [WLED](https://github.com/wled/WLED) **v16.0.1** dla płytki **ESP32‑C3 Super Mini**.
Po połączeniu z Wi‑Fi lampka działa jak zwykły WLED: aplikacja WLED, Home Assistant, efekty i aktualizacje bez zmian.
**Zmieniliśmy tylko to, co w WLED było najbardziej uciążliwe dla zwykłego użytkownika: pierwsze łączenie z Wi‑Fi i zmianę sieci.**

> Oryginalny opis WLED: [WLED-README.md](WLED-README.md)

---

## Spis treści
- [Dlaczego](#dlaczego)
- [Co zmieniliśmy](#co-zmieniliśmy)
- [Jak to wygląda dla użytkownika](#jak-to-wygląda-dla-użytkownika)
- [Jak to działa w środku](#jak-to-działa-w-środku)
- [Budowanie i wgrywanie](#budowanie-i-wgrywanie)
- [Przetestowane scenariusze](#przetestowane-scenariusze)
- [Ograniczenia i bezpieczeństwo](#ograniczenia-i-bezpieczeństwo)
- [Aktualizacja do nowej wersji WLED](#aktualizacja-do-nowej-wersji-wled)
- [Licencja](#licencja)

---

## Dlaczego

Lampka trafia do osoby, która nie zna się na elektronice. W zwykłym WLED pierwsze połączenie z Wi‑Fi wymaga od niej:

1. znaleźć sieć `WLED-AP` i wpisać hasło `wled1234`,
2. przebić się przez techniczny formularz ustawień Wi‑Fi,
3. zapisać i… **stracić połączenie z lampką**, bo WLED wyłącza swoją sieć w chwili zapisu. Telefon nie dostaje informacji, czy się udało. Złe hasło? Brak sieci 2,4 GHz? Użytkownik się tego nie dowie.

Przy testach znaleźliśmy jeszcze dwa poważniejsze problemy:

- **Sieć `WLED-AP` znika co kilkanaście sekund.** Gdy lampka ma zapisaną sieć, której nie widzi (nowy router, przeprowadzka, zmienione hasło), WLED co 18 s wyłącza swoją sieć, żeby ponowić łączenie z routerem. Sieć konfiguracyjna jest dostępna tylko przez kilka sekund w każdym cyklu, więc telefon często w ogóle nie może się z nią połączyć.
- **Po utracie Wi‑Fi w trakcie pracy sieć konfiguracyjna się nie pojawia.** WLED wystawia ją tylko zaraz po włączeniu zasilania.

Do tego płytki **ESP32‑C3 Super Mini** mają słabo dopasowaną antenę: przy pełnej mocy nadawania (19,5 dBm) często w ogóle nie łączą się z routerem.

## Co zmieniliśmy

| | Zwykły WLED | Better WLED |
|---|---|---|
| Nazwa sieci konfiguracyjnej | `WLED-AP`, hasło `wled1234` | `Lampka-XXXX`, **bez hasła** (gotowa do kodu QR), XXXX = końcówka adresu MAC |
| Ekran konfiguracji | techniczny formularz | prosty kreator: lista sieci → hasło → wynik |
| Telefon w trakcie łączenia | traci połączenie z lampką | **zostaje połączony**, widzi wynik na ekranie |
| Złe hasło / brak sieci / 5 GHz | brak informacji | jasny komunikat po polsku |
| Kanał sieci lampki | stały (z ustawień) | kanał routera albo najsilniejszej sieci, bez przeskakiwania przy łączeniu |
| Zapisana sieć niedostępna | sieć lampki znika co 18 s | **sieć lampki stoi stabilnie**, ciche próby powrotu co 60 s |
| Wi‑Fi zniknęło w trakcie pracy | sieć konfiguracyjna się nie pojawia | pojawia się po 30 s |
| Adres lampki | `wled-xxxxxx.local` | `lampka-xxxx.local` |
| Moc nadawania (Super Mini) | 19,5 dBm | 8,5 dBm (`LOLIN_WIFI_FIX`), ustawiana ponownie po każdej zmianie trybu Wi‑Fi |
| Interfejs, API, aplikacja WLED | – | **bez zmian** |

## Jak to wygląda dla użytkownika

```
Włącza lampkę
   │
   ▼
Skanuje kod QR z naklejki  ──►  telefon łączy się z siecią „Lampka-XXXX”
   │
   ▼
Strona konfiguracji otwiera się sama  (albo: wpisz 4.3.2.1)
   │
   ▼
Wybiera swoje Wi‑Fi, wpisuje hasło, „Połącz”
   │
   ├─► „Złe hasło” / „Nie widzę tej sieci” ──► poprawia na tym samym ekranie
   │
   ▼
„✅ Gotowe!” + link do lampki
   │
   ▼
Otwiera aplikację WLED – lampka jest już na liście
```

**Zmiana Wi‑Fi:**
- stara sieć znikła (nowy router, przeprowadzka): lampka sama wystawi `Lampka-XXXX` i dalej jak wyżej,
- stara sieć działa: aplikacja WLED → Config → WiFi Setup.

Lampka nie potrzebuje przycisku. ESP może być schowany w obudowie.

## Jak to działa w środku

Cała nowa logika jest w dwóch nowych plikach:

- [`wled00/lampka.h`](wled00/lampka.h) – opis i interfejs,
- [`wled00/lampka.cpp`](wled00/lampka.cpp) – kreator (strona HTML), endpointy, maszyna stanów łączenia i tryb awaryjny.

W kodzie WLED dodaliśmy tylko **krótkie haki**, każdy otoczony `#ifdef LAMPKA_ONBOARDING`. Bez tej flagi kod kompiluje się jak oryginalny WLED.

| Plik | Co | Po co |
|---|---|---|
| `wled00/wled.h` | nazwa AP `Lampka-XXXX`, puste hasło, `#include "lampka.h"` | sieć do kodu QR |
| `wled00/wled.cpp` → `loop()` | `lampkaLoop()` | obsługa kreatora i trybu awaryjnego |
| `wled00/wled.cpp` → `initAP()` | `lampkaPrepareAP()` przed startem AP | skan sieci + wybór kanału |
| `wled00/wled.cpp` → `handleConnection()` | 3× `!lampkaHoldAP()` | nie wyłączaj AP i nie restartuj Wi‑Fi, gdy kreator działa albo trwa tryb awaryjny |
| `wled00/wled.cpp` → `setup()` | nazwa mDNS `lampka-xxxx` | czytelny adres |
| `wled00/network.cpp` | `!lampkaHoldAP()` przy odłączeniu klienta AP | nie restartuj Wi‑Fi, gdy telefon wraca do domowej sieci |
| `wled00/wled_server.cpp` | `lampkaInitServer()`, `lampkaServeRoot()` | endpointy kreatora, kreator pod `/` w sieci lampki |
| `platformio_override.ini` | środowisko `lampka_c3` (+ `lampka_c3_debug`) | ustawienia pod Super Mini |

### Kreator

Kreator jest pod `http://4.3.2.1/`, tylko dla zapytań przychodzących przez sieć lampki. Panel WLED jest dalej dostępny pod `/?sliders` (link „Pomiń i otwórz panel WLED”).

| Endpoint | Metoda | Opis |
|---|---|---|
| `/lampka/scan` | GET | lista sieci (`?r=1` = nowy skan) |
| `/lampka/connect` | POST `ssid`, `pass` | rozpoczyna próbę połączenia |
| `/lampka/status` | GET | `trying` / `ok` / `fail` + IP, nazwa mDNS, powód błędu |
| `/generate_204`, `/hotspot-detect.html`, … | dowolna | wykrywanie „sieci z logowaniem” przez telefon: przed sukcesem przekierowanie na kreator, po sukcesie odpowiedź „jest internet” (iOS pokazuje „Gotowe”) |

**Najważniejsza różnica:** łączenie z routerem odbywa się w trybie **AP+STA**. Sieć lampki działa przez cały czas, więc telefon zostaje połączony i odpytuje `/lampka/status`. Dane Wi‑Fi trafiają do konfiguracji WLED (`multiWiFi[0]`) dopiero po udanym połączeniu. Sieć lampki gaśnie 90 s po sukcesie, żeby telefon zdążył pokazać wynik.

Rozpoznawanie błędów na podstawie powodu rozłączenia (`WIFI_REASON_*`):
- 2× błąd uwierzytelnienia → „Złe hasło”,
- 3× `NO_AP_FOUND` → „Lampka nie widzi tej sieci… (5 GHz nie jest obsługiwane)”,
- 20 s bez wyniku → „Router nie odpowiada”.

### Tryb awaryjny

Gdy lampka ma zapisane Wi‑Fi, ale go nie widzi:

1. Po starcie (albo 30 s po utracie Wi‑Fi w trakcie pracy) wystawia `Lampka-XXXX`.
2. Sieć lampki ustawiana jest na **kanale routera**, który lampka zapamiętuje przy każdym połączeniu albo odczytuje ze skanu.
3. WLED **nie wyłącza** już AP co 18 s, bo `lampkaHoldAP()` blokuje jego restart Wi‑Fi.
4. Co 60 s, **tylko gdy nikt nie jest podłączony do sieci lampki**, lampka ponawia połączenie na kanale routera. Radio nie przeskakuje wtedy po kanałach i telefon może dołączyć w każdej chwili. Co 5. próba skanuje wszystkie kanały, na wypadek gdyby router zmienił kanał.
5. Automatyczne ponawianie połączenia przez ESP32 (`setAutoReconnect`) jest na ten czas wyłączone, bo ciągle skanowało kanały i „rwało” sieć lampki.
6. Gdy router wróci, lampka się łączy, AP gaśnie, a tryb awaryjny się kończy.

### Parametry

W [`wled00/lampka.cpp`](wled00/lampka.cpp):

| Stała | Wartość | Znaczenie |
|---|---|---|
| `LK_CONNECT_TIMEOUT` | 20 s | maks. czas próby połączenia z kreatora |
| `LK_HOLD_AP_AFTER_OK` | 90 s | ile sieć lampki działa po sukcesie |
| `LK_RETRY_INTERVAL` | 60 s | co ile ponawiać połączenie w trybie awaryjnym |
| `LK_LOST_OPEN_AP` | 30 s | po jakim czasie bez Wi‑Fi wystawić sieć lampki |

## Budowanie i wgrywanie

Wymagania: [PlatformIO](https://platformio.org/) i Node.js (WLED buduje interfejs przez `npm`).

```bash
npm ci
pio run -e lampka_c3                 # wersja docelowa
pio run -e lampka_c3_debug           # z logami diagnostycznymi na USB (Serial)
pio run -e lampka_c3 -t upload       # wgranie przez USB
```

### Instalator w przeglądarce

Folder [`installer/`](installer/) to strona z jednym przyciskiem „Zainstaluj” ([ESP Web Tools](https://esphome.github.io/esp-web-tools/)). Działa w Chrome i Edge, bez instalowania czegokolwiek.

```bash
./installer/build.sh          # buduje i skleja firmware do installer/firmware/lampka-wled-c3.bin
./installer/build.sh serve    # + uruchamia instalator na http://localhost:8000
```

Strona działa tylko przez `https://` albo `localhost`. Można ją też opublikować przez GitHub Pages.

### Ustawienia pod ESP32‑C3 Super Mini (`platformio_override.ini`)

| Ustawienie | Po co |
|---|---|
| `LOLIN_WIFI_FIX` | moc nadawania 8,5 dBm – przy pełnej mocy Super Mini często nie łączy się z routerem |
| `ARDUINO_USB_CDC_ON_BOOT=1` | płytka ma tylko natywne USB, bez tego `Serial` nic nie wypisuje |
| `board_build.flash_mode = dio` | część klonów nie startuje w QIO |
| `DATA_PINS=4` | domyślny pin taśmy LED (zmienisz w ustawieniach WLED) |
| `LAMPKA_ONBOARDING` | włącza nasze zmiany |

## Przetestowane scenariusze

Testowane na ESP32‑C3 Super Mini i iPhonie, z logami z wersji `lampka_c3_debug`.

| Scenariusz | Wynik |
|---|---|
| Pierwsze uruchomienie (czysta pamięć) → kreator → domowe Wi‑Fi | ✅ |
| Zmiana sieci przez kreator, potem aplikacja WLED | ✅ |
| Wi‑Fi wyłączone w trakcie pracy → sieć lampki po 30 s | ✅ |
| iPhone łączy się z siecią lampki za pierwszym razem (kilka prób) | ✅ |
| Połączenie z kreatora → „Gotowe” w 7 s, sieć lampki gaśnie po 90 s | ✅ |
| Telefon wraca do domowego Wi‑Fi → lampka się nie rozłącza | ✅ |
| 15 min bez routera: sieć lampki stabilna, zero restartów | ✅ |
| Android | ⏳ do sprawdzenia |
| Złe hasło w kreatorze (wersja WLED) | ⏳ do sprawdzenia |
| Router zmienia kanał po restarcie | ⏳ do sprawdzenia |

## Ograniczenia i bezpieczeństwo

- **Sieć `Lampka-XXXX` jest otwarta.** Pojawia się tylko wtedy, gdy lampka nie ma Wi‑Fi. W tym czasie ktoś w zasięgu może się z nią połączyć i ustawić lampce inną sieć. Zwykły WLED używa publicznie znanego hasła `wled1234`, więc poziom ochrony jest podobny.
- **O tym, czy strona otworzy się sama, decyduje telefon.** iPhone zwykle otwiera okno sam, Android zwykle pokazuje powiadomienie „Zaloguj się do sieci”. Na naklejce warto dopisać: „Jeśli strona się nie otworzy, wpisz 4.3.2.1”.
- **ESP32‑C3 obsługuje tylko Wi‑Fi 2,4 GHz.**

## Aktualizacja do nowej wersji WLED

Zmiany są odseparowane (`#ifdef LAMPKA_ONBOARDING` + własne pliki), więc wciągnięcie nowej wersji WLED to zwykle merge z małymi konfliktami w hakach:

```bash
git fetch upstream --tags
git merge v16.0.2            # przykładowy tag nowej wersji WLED
pio run -e lampka_c3
```

Branche:
- `main` – stabilna wersja,
- `dev` – rozwój nowych funkcji.

## Licencja

WLED: © 2016‑present Christian Schwinne i współtwórcy WLED, licencja **EUPL v1.2** ([LICENSE](LICENSE)).
Zmiany w tym forku są udostępniane na tej samej licencji. Kod źródłowy zmian jest publiczny w tym repozytorium, zgodnie z wymogami EUPL.

Kod w `wled00/lampka.*` powstał przy pomocy AI i jest oznaczony komentarzami `// AI:`, zgodnie z zasadami WLED.
