# Better WLED – easy Wi‑Fi setup for WLED lamps

A fork of [WLED](https://github.com/wled/WLED) **v16.0.1** for the **ESP32‑C3 Super Mini** board.
Once connected to Wi‑Fi, the lamp works exactly like regular WLED: the WLED app, Home Assistant, effects and updates are unchanged.
**We changed only the part of WLED that is hardest for non‑technical users: the first Wi‑Fi setup and switching networks.**

**⚡ [Install from your browser](https://better-wled-installer.vercel.app/)** (Chrome or Edge on a computer, ESP32‑C3)

> Original WLED readme: [WLED-README.md](WLED-README.md)

---

## Contents
- [Why](#why)
- [What we changed](#what-we-changed)
- [What the user sees](#what-the-user-sees)
- [How it works](#how-it-works)
- [Building and flashing](#building-and-flashing)
- [Tested scenarios](#tested-scenarios)
- [Limitations and security](#limitations-and-security)
- [Updating to a new WLED version](#updating-to-a-new-wled-version)
- [License](#license)

---

## Why

The lamp goes to someone who knows nothing about electronics. With regular WLED, connecting it to Wi‑Fi for the first time means:

1. finding the `WLED-AP` network and typing the password `wled1234`,
2. getting through a technical Wi‑Fi settings form,
3. saving and… **losing the connection to the lamp**, because WLED shuts down its own network the moment you save. The phone never learns whether it worked. Wrong password? No 2.4 GHz network? The user has no way of knowing.

While testing we found two more serious problems:

- **The `WLED-AP` network disappears every few seconds.** When the lamp has a saved network it can't see (new router, moving house, changed password), WLED shuts down its own network every 18 s to retry the router. The setup network is only available for a few seconds per cycle, so phones often can't join it at all.
- **The setup network doesn't come back when Wi‑Fi is lost during operation.** WLED only opens it right after power‑on.

On top of that, **ESP32‑C3 Super Mini** boards have a poorly matched antenna: at full transmit power (19.5 dBm) they often fail to connect to the router at all.

## What we changed

| | Regular WLED | Better WLED |
|---|---|---|
| Setup network name | `WLED-AP`, password `wled1234` | `Lampka-XXXX`, **no password** (QR‑code friendly), XXXX = end of the MAC address |
| Setup screen | technical form | simple wizard: network list → password → result |
| Phone while connecting | loses connection to the lamp | **stays connected** and sees the result |
| Wrong password / network not found / 5 GHz | no feedback | clear message |
| Setup network channel | fixed (from settings) | router's channel or the strongest network's channel, no channel hopping while connecting |
| Saved network unavailable | setup network disappears every 18 s | **setup network stays up**, quiet retries every 60 s |
| Wi‑Fi lost during operation | setup network never appears | appears after 30 s |
| Lamp address | `wled-xxxxxx.local` | `lampka-xxxx.local` |
| Transmit power (Super Mini) | 19.5 dBm | 8.5 dBm (`LOLIN_WIFI_FIX`), re‑applied after every Wi‑Fi mode change |
| UI, API, WLED app | – | **unchanged** |

> The wizard and on‑device texts are in Polish (the lamps are made for Polish users).

## What the user sees

```
Turns the lamp on
   │
   ▼
Scans the QR code on the sticker  ──►  phone joins the "Lampka-XXXX" network
   │
   ▼
Setup page opens automatically  (or: type 4.3.2.1)
   │
   ▼
Picks their Wi‑Fi, types the password, taps "Connect"
   │
   ├─► "Wrong password" / "Network not found" ──► fixes it on the same screen
   │
   ▼
"✅ Done!" + link to the lamp
   │
   ▼
Opens the WLED app – the lamp is already on the list
```

**Changing Wi‑Fi:**
- the old network is gone (new router, moving house): the lamp opens `Lampka-XXXX` on its own, then as above,
- the old network still works: WLED app → Config → WiFi Setup.

The lamp needs no button, so the ESP can be sealed inside the housing.

## How it works

All the new logic lives in two new files:

- [`wled00/lampka.h`](wled00/lampka.h) – description and interface,
- [`wled00/lampka.cpp`](wled00/lampka.cpp) – the wizard (HTML page), endpoints, connection state machine and failover mode.

In WLED's own code we only added **short hooks**, each wrapped in `#ifdef LAMPKA_ONBOARDING`. Without that flag the code builds exactly like upstream WLED.

| File | What | Why |
|---|---|---|
| `wled00/wled.h` | AP name `Lampka-XXXX`, empty password, `#include "lampka.h"` | network for the QR code |
| `wled00/wled.cpp` → `loop()` | `lampkaLoop()` | runs the wizard and failover mode |
| `wled00/wled.cpp` → `initAP()` | `lampkaPrepareAP()` before the AP starts | network scan + channel choice |
| `wled00/wled.cpp` → `handleConnection()` | 3× `!lampkaHoldAP()` | don't shut down the AP or restart Wi‑Fi while the wizard or failover mode is active |
| `wled00/wled.cpp` → `setup()` | mDNS name `lampka-xxxx` | readable address |
| `wled00/network.cpp` | `!lampkaHoldAP()` when an AP client disconnects | don't restart Wi‑Fi when the phone goes back to home Wi‑Fi |
| `wled00/wled_server.cpp` | `lampkaInitServer()`, `lampkaServeRoot()` | wizard endpoints, wizard at `/` on the lamp's network |
| `platformio_override.ini` | `lampka_c3` environment (+ `lampka_c3_debug`) | Super Mini settings |

### The wizard

The wizard is served at `http://4.3.2.1/`, only for requests that arrive through the lamp's own network. The WLED UI is still available at `/?sliders` (the "skip and open WLED" link).

| Endpoint | Method | Description |
|---|---|---|
| `/lampka/scan` | GET | network list (`?r=1` = new scan) |
| `/lampka/connect` | POST `ssid`, `pass` | starts a connection attempt |
| `/lampka/status` | GET | `trying` / `ok` / `fail` + IP, mDNS name, error reason |
| `/generate_204`, `/hotspot-detect.html`, … | any | captive‑portal detection by the phone: before success, redirect to the wizard; after success, an "internet OK" answer (iOS shows "Done") |

**The key difference:** the router connection is attempted in **AP+STA** mode. The lamp's network stays up the whole time, so the phone stays connected and polls `/lampka/status`. Wi‑Fi credentials are written to WLED's config (`multiWiFi[0]`) only after a successful connection. The lamp's network shuts down 90 s after success, so the phone has time to show the result.

Errors are recognised from the disconnect reason (`WIFI_REASON_*`):
- 2× authentication failure → "Wrong password",
- 3× `NO_AP_FOUND` → "The lamp can't see this network… (5 GHz is not supported)",
- 20 s without a result → "Router not responding".

### Failover mode

When the lamp has saved Wi‑Fi but can't see it:

1. After boot (or 30 s after Wi‑Fi is lost during operation) it opens `Lampka-XXXX`.
2. The lamp's network runs on the **router's channel**, which the lamp remembers on every connection or reads from a scan.
3. WLED **no longer** shuts the AP down every 18 s, because `lampkaHoldAP()` blocks its Wi‑Fi restart.
4. Every 60 s, **only when nobody is connected to the lamp's network**, the lamp retries the router on the router's channel. The radio doesn't hop channels, so a phone can join at any moment. Every 5th retry scans all channels in case the router changed channel.
5. ESP32 auto‑reconnect (`setAutoReconnect`) is disabled during this time, because its constant channel scanning kept breaking the lamp's network.
6. When the router comes back, the lamp connects, the AP shuts down and failover mode ends.

### Parameters

In [`wled00/lampka.cpp`](wled00/lampka.cpp):

| Constant | Value | Meaning |
|---|---|---|
| `LK_CONNECT_TIMEOUT` | 20 s | max time for a connection attempt from the wizard |
| `LK_HOLD_AP_AFTER_OK` | 90 s | how long the lamp's network stays up after success |
| `LK_RETRY_INTERVAL` | 60 s | retry interval in failover mode |
| `LK_LOST_OPEN_AP` | 30 s | how long without Wi‑Fi before opening the lamp's network |

## Building and flashing

Requirements: [PlatformIO](https://platformio.org/) and Node.js (WLED builds its web UI with `npm`).

```bash
npm ci
pio run -e lampka_c3                 # release build
pio run -e lampka_c3_debug           # with debug logs over USB (Serial)
pio run -e lampka_c3 -t upload       # flash over USB
```

### Browser installer

The [`installer/`](installer/) folder is a one‑button "Install" page ([ESP Web Tools](https://esphome.github.io/esp-web-tools/)). It works in Chrome and Edge with nothing to install.

```bash
./installer/build.sh          # builds and merges the firmware into installer/firmware/lampka-wled-c3.bin
./installer/build.sh serve    # + serves the installer at http://localhost:8000
```

The page only works over `https://` or on `localhost`. It can also be published with GitHub Pages.

### Updating over Wi‑Fi (OTA)

Lamps already running this firmware can be updated without a cable: WLED → Config → Security & Updates → **Update WLED**, then upload `.pio/build/lampka_c3/firmware.bin` (the app image, **not** the merged installer image).

Only do this on an **ESP32‑C3** board. To move a C3 lamp from stock WLED (release name `ESP32-C3`) to this firmware, tick "Ignore firmware validation".

### ESP32‑C3 Super Mini settings (`platformio_override.ini`)

| Setting | Why |
|---|---|
| `LOLIN_WIFI_FIX` | 8.5 dBm transmit power – at full power the Super Mini often fails to connect to the router |
| `ARDUINO_USB_CDC_ON_BOOT=1` | the board only has native USB; without it `Serial` prints nothing |
| `board_build.flash_mode = dio` | some clones don't boot in QIO |
| `DATA_PINS=4` | default LED strip pin (can be changed in WLED settings) |
| `LAMPKA_ONBOARDING` | enables our changes |

## Tested scenarios

Tested on an ESP32‑C3 Super Mini with an iPhone, using logs from the `lampka_c3_debug` build.

| Scenario | Result |
|---|---|
| First boot (erased flash) → wizard → home Wi‑Fi | ✅ |
| Switching networks via the wizard, then the WLED app | ✅ |
| Wi‑Fi turned off during operation → lamp's network after 30 s | ✅ |
| iPhone joins the lamp's network on the first try (several attempts) | ✅ |
| Connecting from the wizard → "Done" in 7 s, lamp's network off after 90 s | ✅ |
| Phone goes back to home Wi‑Fi → lamp doesn't disconnect | ✅ |
| 15 min without a router: lamp's network stable, zero reboots | ✅ |
| Android | ⏳ to be tested |
| Wrong password in the wizard (WLED build) | ⏳ to be tested |
| Router changes channel after a restart | ⏳ to be tested |

## Limitations and security

- **The `Lampka-XXXX` network is open.** It only appears when the lamp has no Wi‑Fi. During that time anyone in range can join it and point the lamp at another network. Regular WLED uses the publicly known password `wled1234`, so the level of protection is similar.
- **Whether the page opens automatically is up to the phone.** iPhones usually open it on their own; Android usually shows a "Sign in to network" notification. It's worth adding to the sticker: "If the page doesn't open, go to 4.3.2.1".
- **The ESP32‑C3 supports 2.4 GHz Wi‑Fi only.**

## Updating to a new WLED version

The changes are isolated (`#ifdef LAMPKA_ONBOARDING` + separate files), so pulling in a new WLED release is usually a merge with small conflicts in the hooks:

```bash
git fetch upstream --tags
git merge v16.0.2            # example tag of a newer WLED release
pio run -e lampka_c3
```

Branches:
- `main` – stable version,
- `dev` – new features in development.

## License

WLED: © 2016‑present Christian Schwinne and WLED contributors, licensed under **EUPL v1.2** ([LICENSE](LICENSE)).
The changes in this fork are released under the same license. Their source code is public in this repository, as EUPL requires.

The code in `wled00/lampka.*` was written with AI assistance and is marked with `// AI:` comments, following WLED's contribution rules.
