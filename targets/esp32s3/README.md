<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-S3 (Xtensa LX7) target

This directory compiles the reconstructed Wi-Fi MAC from `targets/esp32c3/baseline/`
(`libnet80211.a`, `libpp.a`, `libcore.a`) for the ESP32-S3 with the Xtensa toolchain of
ESP-IDF v6.1.1, and relinks ESP-IDF apps against it instead of Espressif's prebuilt MAC.

**Status: experimental, and our S3 Wi-Fi MAC is not recommended for deployment**
([docs/esp32s3-deployment.md](../../docs/esp32s3-deployment.md)). The S3 build reuses the C3 C
almost unchanged. That C was graded on the C3 only, against the C3 retail objects; nothing grades
its S3 build per function (see "Evidence" below). The configuration the evidence covers is the
retail MAC with our `libcoexist` and the `strong` entries of our `libphy`.

## What is here

| Path | What it does |
|---|---|
| `build_libs.py` | Compiles the ledger's C sources for `libcore.a`, `libnet80211.a` and `libpp.a` into Xtensa archives |
| `relink_app.py` | Relinks a built IDF app against those archives and `esp32s3.rom.noromwifi.ld`, and audits the map for retail MAC objects |
| `audit_rom_shadow.py` | Checks that no ROM symbol assignment shadows a function we provide |
| `build_phy.py`, `build_coex.py`, `coex_ab_build.sh` | Experimental builds of reconstructed `libphy`/`libcoexist` bodies for the S3 |
| `esp32s3.rom.noromwifi.ld` | ESP-IDF's generated `esp32s3.rom.ld` with the 131 ROM Wi-Fi MAC assignments removed (Espressif-derived, Apache-2.0) |
| `overrides/libpp/mac_rxbuf_init.c` | The one S3-specific source override in the MAC: the RX DMA SRAM bounds. Further C3-versus-S3 differences were found later and are listed in `docs/esp32s3-deployment.md` and `glue/glue-allow.json` |
| `phy-map/phy_map.py` | Maps S3 `libphy`/`libcoexist` functions onto their C3 counterparts (the JSON output is generated from your SDK, not shipped) |
| `apps/s3-txrx` | A two-board AP/STA transmit and receive test app |

## Build

The published S3 board runs (`evidence/s3-reach-01`, `evidence/s3-mac-dtim-01`) ran with the TX
power capped at 10 dBm (`CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10`). Keep a cap like that; see the
regulatory note in the top-level README.

```sh
source $IDF_PATH/export.sh            # ESP-IDF v6.1.1, see sdk/
cd targets/esp32s3/apps/s3-txrx
idf.py set-target esp32s3 && idf.py build          # retail build; supplies IDF flags and the link line

# Reconstructed MAC archives for Xtensa (needs targets/esp32c3/gen/data/, see targets/esp32c3/gen/)
python3 ../../build_libs.py ../../../../build/s3-libs --idf-build build -j 8

# Relink against them and audit: no retail libnet80211/libpp/libcore objects may remain
python3 ../../relink_app.py --build-dir build --target s3_txrx \
  --libs-dir ../../../../build/s3-libs --out s3_txrx_ours --flash-size 4MB
python3 ../../audit_rom_shadow.py --libs-dir ../../../../build/s3-libs build/s3_txrx_ours.elf

# Flash (USB-Serial/JTAG boards want --after watchdog-reset)
esptool --chip esp32s3 -p /dev/serial/by-id/<your-board> -b 460800 \
  --before default-reset --after watchdog-reset \
  write-flash --flash-mode dio --flash-freq 80m --flash-size 4MB 0x10000 build/s3_txrx_ours.bin
```

## Port notes

- 2,187 objects (4 libcore, 1,251 libnet80211, 932 libpp). All but one compile unchanged from
  the C3 baseline; bodies that carry RV32 inline asm keep it under `#ifdef __riscv` and have a
  portable C branch for other targets.
- The ten naked RV32 `ret` stubs became plain empty C functions: Xtensa GCC assembles a bare
  `ret` as the non-windowed `ret.n`, which faults on the first received data frame.
- ESP-IDF v6.1.1's `esp32s3.rom.ld` binds 131 Wi-Fi MAC symbols to ROM (130 functions plus
  `sta_rxcb`). They would shadow the C definitions, so `esp32s3.rom.noromwifi.ld` comments out
  exactly the intersection with `nm --defined-only` of the three reconstructed archives.
- `relink_app.py` leaves `libphy.a` and `libcoexist.a` retail; `build_radio.py` builds images
  with ours (`docs/esp32s3-deployment.md`). An IRAM placement fragment for
  the ~81 IRAM-marked `libpp` functions is not written yet; the apps keep `WIFI_STORAGE_RAM` and
  initialise NVS before `esp_wifi_start()`.

## Evidence

- Build-level: each app links with zero retail `libnet80211`/`libpp`/`libcore` objects, and
  `audit_rom_shadow.py` reports zero shadowed symbols. Negative control: the stock
  `esp32s3.rom.ld` shows 131 shadowed symbols.
- Hardware: two-board AP/STA traffic, scans and a multi-hop 802.11s relay ran on ESP32-S3
  boards with the reconstructed MAC. The raw logs are not published. On 2026-12-06 an idle soak
  showed the MAC losing reachability (9 of 36 runs); an audit of the port glue found 9 bugs,
  fixed since (0 of 24), and further C3-versus-S3 differences remain open
  (`docs/esp32s3-deployment.md`, `evidence/s3-mac-dtim-01/`).
- Per-function: the Xtensa differential oracle (`oracle/xtensa/`) grades S3 `libphy` and
  `libcoexist` bodies (`ledger/esp32s3.json`, `ledger/README.md`).
- Board reach (`coverage/`): `phy_ab/build.sh` with `COVERAGE=1` builds coex-station with
  `coverage/s3_coverage.c` and our libphy/libcoexist compiled with `-finstrument-functions`
  (`build_radio.py --coverage`). Each instrumented function prints its first caller over serial.
  `coverage/s3_coverage_report.py` keeps an observation only when the function is a ledger body's
  exact address and a `call8`/`callx8` ends at the return address, inside a function of the image
  or the ROM (callers in symbol-less retail code are named by their link-map section). Then
  `coverage/s3_reach_receipts.py` writes `tools/reach-receipts/esp32s3/` and marks those entries
  `whole`, but only for `strong` entries whose graded source is the one the image compiled. The
  coverage image is a reach-evidence build, not the image you ship: the same C compiled with
  instrumentation. Linked is not reached: a body only linked stays `candidate`.
