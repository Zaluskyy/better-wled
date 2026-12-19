#!/usr/bin/env bash
# Buduje firmware Lampka (WLED + łatwe łączenie) i skleja go w jeden plik dla instalatora.
# Użycie:  ./installer/build.sh          -> tylko buduje
#          ./installer/build.sh serve    -> buduje i odpala instalator na http://localhost:8000
set -euo pipefail
cd "$(dirname "$0")/.."

PIO=${PIO:-~/.platformio/penv/bin/pio}
PY=${PY:-~/.platformio/penv/bin/python}
ESPTOOL=~/.platformio/packages/tool-esptoolpy/esptool.py
ENV=lampka_c3
B=.pio/build/$ENV
OUT=installer/firmware/lampka-wled-c3.bin

"$PIO" run -e "$ENV"

# boot_app0.bin z frameworka używanego przez ten build
BOOT_APP0=$(find ~/.platformio/packages -path "*framework-arduinoespressif32*/tools/partitions/boot_app0.bin" | head -1)

"$PY" "$ESPTOOL" --chip esp32c3 merge_bin -o "$OUT" \
  --flash_mode dio --flash_freq 80m --flash_size 4MB \
  0x0     "$B/bootloader.bin" \
  0x8000  "$B/partitions.bin" \
  0xe000  "$BOOT_APP0" \
  0x10000 "$B/firmware.bin"

# podgląd prostego widoku na stronie instalatora, z tego samego kodu co w lampce
python3 tools/lampka_preview.py

VER="$(grep -oE '"version": *"[^"]+"' package.json | head -1 | cut -d'"' -f4)-lampka.$(date +%Y%m%d)"
sed -i '' -E "s/\"version\": \"[^\"]*\"/\"version\": \"$VER\"/" installer/manifest.json
echo "Gotowe: $OUT ($(du -h "$OUT" | cut -f1)), wersja $VER"

if [[ "${1:-}" == "serve" ]]; then
  echo "Otwórz w Chrome/Edge: http://localhost:8000"
  cd installer && python3 -m http.server 8000
fi
