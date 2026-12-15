#pragma once
/*
 * Lampka – łatwe łączenie z Wi-Fi dla WLED (włączane flagą -D LAMPKA_ONBOARDING)
 *
 * Zmiany względem WLED:
 *  - sieć konfiguracyjna "Lampka-XXXX" jest otwarta (do kodu QR), a jej kanał
 *    ustawiany jest na kanał najsilniejszej sieci w okolicy,
 *  - pod http://4.3.2.1/ zamiast ekranu powitalnego WLED jest prosty kreator:
 *    lista sieci -> hasło -> wynik na tym samym ekranie,
 *  - połączenie z routerem jest testowane w trybie AP+STA, więc telefon nie traci
 *    sieci lampki i dostaje odpowiedź (sukces / złe hasło / brak sieci),
 *  - po sukcesie sieć lampki zostaje jeszcze 90 s, żeby telefon zdążył pokazać wynik.
 * Po połączeniu lampka działa jak zwykły WLED (aplikacja WLED, Home Assistant itd.).
 */
#ifdef LAMPKA_ONBOARDING
class AsyncWebServerRequest;

void lampkaInitServer();                               // rejestruje endpointy kreatora
bool lampkaServeRoot(AsyncWebServerRequest *request);  // true = obsłużono "/" kreatorem
void lampkaPrepareAP();                                // skan + wybór kanału przed startem AP
bool lampkaHoldAP();                                   // true = nie wyłączaj AP / nie restartuj Wi-Fi
void lampkaLoop();
#endif
