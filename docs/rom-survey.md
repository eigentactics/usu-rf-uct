<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Mask ROM Survey

**Primary target:** `esp32c3_rev3_rom.elf` (`ESP-ROM:esp32c3-api1-20210207`, `_rom_eco_version = 3`), compared with `rev0` (`esp32c3-20200918`) and `rev101` (`esp32c3-eco7-20230720`).
**Scripts (the JSON outputs are regenerated, not shipped):**
- [generate_rom_tables.py](../tools/rom-survey/generate_rom_tables.py) → `rom_tables.json` (18 RAM/ROM function-pointer tables)
- [generate_rom_functions.py](../tools/rom-survey/generate_rom_functions.py) → `rom_functions.json` (all 2,040 `rev3` ROM functions)
- What regenerates from the ROM ELFs alone: the function, `.text` and closed-subgraph figures per
  subsystem and the indirect-call counts. The "called by Wi-Fi/BLE", "ROM-only" and "dead in a
  Wi-Fi + BLE app" figures also need your own built Wi-Fi and BLE images (tier 2 and
  `tools/check-ble-workload.sh`). The scripts' default paths for the Wi-Fi images do not exist in
  this tree: pass `--wifi-elf`/`--ble-elf` to `generate_rom_tables.py` and set `elf_paths` in
  `generate_rom_functions.py`, or those figures do not regenerate.
- [rom-architecture.html](rom-architecture.html) (self-contained visual explainer, light/dark)

---

## Executive Summary (One Page)

The ESP32-C3 mask ROM is **384 KiB** of fixed silicon (`0x40000000`–`0x4005ffff`, plus 24.1 KiB of `.rodata` mapped at `0x3ff19c00`–`0x3ff1ffff`). In the `rev3` ROM shipped on our rig boards, it holds **2,040 unique functions** (**357,504 B** of function `.text`, plus **7,552 B** of `.fixed.text` ABI trampolines and **460 B** of `.init.text` startup/ISR glue).

Four findings matter most for deciding whether reconstructing any part of ROM is ever worthwhile:

1. **Nearly 70% of the mask ROM is radio firmware — and Wi-Fi still runs out of ROM today.**
   The BLE controller alone is **54.5%** of ROM `.text` (**870 functions, 194,798 B**). Wi-Fi PP/LMAC (**187 functions, 29,202 B**), PHY/RF (**176 functions, 14,900 B**), Wi-Fi `net80211` (**39 functions, 8,622 B**), and Coexistence (**24 functions, 958 B**) bring the radio total to **1,296 functions (248,480 B, 69.5%)**. Crucially, even though ESP32-C3 Prime links **0 retail blob code bytes**, `esp32c3.rom.ld` binds ~100 Wi-Fi `pp`/`lmac`/`net80211`/`coex` functions with hard `=` assignments (`ppTask = 0x40001720`, `lmacRxDone = 0x40001624`, `ieee80211_crypto_encap = 0x40001898`, `coex_core_request = 0x400018c8`). Both retail and our reconstructed Wi-Fi images execute **235–238 ROM functions** directly (including 100 `wifi_pp_lmac`, 27 `wifi_net80211`, 15 `coexist`, and 24–30 `phy_rf`) plus **146 PHY** and **128 Wi-Fi/coex** functions through live RAM tables.
2. **ROM radio code is architected for runtime replacement: 97.2% of it is in closed subgraphs.**
   Across the entire `rev3` ROM, there are only **1,162 direct call edges** versus **3,988 resolved indirect calls through RAM tables** (`r_plf_funcs_p`, `r_ip_funcs_p`, `r_modules_funcs_p`, `r_osi_funcs_p`, `pp_wdev_funcs`, `rom_phyFuns`, `net80211_funcs`, `coexist_funcs`, `g_osi_funcs_p`, `syscall_table_ptr`, etc.). Consequently, **1,640 of 2,040 ROM functions (80.4%, 284,804 B)** have **zero ROM-internal direct callers** — every caller is outside ROM or goes through a RAM table slot. Inside the five radio subsystems, **1,260 of 1,296 functions (97.2%, 244,944 B)** are closed and *could* be replaced in flash/IRAM without touching ROM text. The flash-only BLE build (`CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=y`) already proves this for BLE: it omits `esp32c3.rom.bt_funcs.ld` and calls **0** BLE controller ROM functions.
3. **40.8% of ROM (898 functions, 145,774 B) is dead in a Wi-Fi + BLE app build.**
   ROM's entire SPI flash driver (167 funcs, 17.6 KiB), `miniz` (12.0 KiB), `tjpgd` (3.5 KiB), secure boot/crypto/serial loader (17.5 KiB), and 129 BLE + 87 Wi-Fi + 28 PHY functions overridden by RAM/flash patches never run after the 2nd-stage bootloader hands off to the app.
4. **ROM's permanent RAM tax is tiny: 4,000 bytes (3.91 KiB) of 400 KiB SRAM.**
   At reset, ROM `_init` (`0x40001e90`) unpacks `.data` and zeroes `.bss` using tables at `0x40059200`–`0x40059590`, temporarily using 80 KiB (`0x3fccae04`–`0x3fcdf060`). At RTOS startup, IDF reads `ets_rom_layout_p->dram0_rtos_reserved_start` (`0x3fcdf060`), reclaims the lower 67.9 KiB into the heap, and reserves only **`0x3fcdf060`–`0x3fce0000` (4,000 B)** — reducible to **2,312 B** if `esp_bt_controller_rom_mem_release()` frees BTDM's 1,688 B.

---

## 1. Subsystem Inventory (`esp32c3_rev3_rom.elf`)

### Classification Method
`esp32c3_rev3_rom.elf` contains **0 `FILE` symbols** (`riscv32-esp-elf-readelf -sW`), **2,058 `FUNC` symbols** at **2,040 unique addresses** (18 aliases, 0 zero-size functions), **353 `OBJECT` symbols**, and **1,803 `__call_*` trampoline symbols** in `.fixed.text`. Because Espressif linked ROM objects contiguously by component, every function was assigned to a subsystem in [generate_rom_functions.py](../tools/rom-survey/generate_rom_functions.py) (`classify_subsystem()`) using three deterministic rules:
1. **ELF section:** `.fixed.text` and `.init.text` → `boot_and_vectors`; `.bt_text` (`0x40001f4c`–`0x40038dec`) splits cleanly by address into `ble_controller` (`< 0x40031800`), `newlib_stdio_stdlib` (`0x40031800`–`0x40036800` excluding `tdefl_`/`tinfl_`), `miniz` (`tdefl_*`/`tinfl_*`), and `libgcc` (`>= 0x40036800`).
2. **Contiguous `.text` address bands:** `.text` (`0x40038dec`–`0x40059590`) lays out `phy_rf` (`< 0x4003c800`), `wifi_pp_lmac` (`< 0x40043880`), `wifi_net80211` (`< 0x40045a40`), `coexist` (`< 0x40045f60`), ETS/crypto/efuse/boot/tjpgd/UART (`< 0x4004c980`), `spi_flash` (`< 0x40050e40`), `cache_mmu` (`< 0x40051a70`), `gpio` (`< 0x40052600`), `newlib_stubs_and_heap` (`< 0x40052920`), `riscv_intc` (`< 0x40052b00`), `libgcc` (`< 0x40058570`), and `libc_string_ctype` (`>= 0x40058570`).
3. **Symbol prefixes** inside the mixed `0x40045f60`–`0x4004c980` ETS/boot band (`ets_aes_*`/`ets_bigint_*`/`ets_ds_*`/`ets_hmac_*`/`ets_sha_*`/`ets_secure_boot*` → `crypto_and_secboot`, `ets_efuse_*` → `efuse`, `crc*`/`MD5*` → `crc_md5`, `jd_*` → `tjpgd`, `uart*`/`Uart*`/`usb_uart*` → `uart_usb_serial_loader`, `rtc_*` → `rtc_and_reset`, `ets_loader_*`/`check_condCOUNTER.*`/`main` → `boot_and_vectors`).

### Function & `.text` Size by Subsystem (`rev3`)

| Subsystem | Funcs | `.text` (B) | Share | Closed Funcs | Closed (B) | ROM-Only Funcs | Called Wi-Fi | Called BLE (IRAM) | Called BLE (Flash) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ble_controller` | 870 | 194,798 | 54.5% | 846 | 193,466 | 17 | 0 | 60 | 0 |
| `libgcc` | 90 | 32,422 | 9.1% | 64 | 17,270 | 11 | 27 | 18 | 18 |
| `wifi_pp_lmac` | 187 | 29,202 | 8.2% | 178 | 27,096 | 5 | 100 | 1 | 1 |
| `spi_flash` | 167 | 17,598 | 4.9% | 94 | 8,106 | 73 | 0 | 0 | 0 |
| `phy_rf` | 176 | 14,900 | 4.2% | 175 | 14,886 | 0 | 30 | 29 | 29 |
| `miniz` | 20 | 12,042 | 3.4% | 12 | 556 | 8 | 0 | 0 | 1 |
| `newlib_stdio_stdlib` | 52 | 8,852 | 2.5% | 30 | 1,540 | 22 | 3 | 3 | 3 |
| `wifi_net80211` | 39 | 8,622 | 2.4% | 39 | 8,622 | 0 | 27 | 0 | 0 |
| `ets_sys_and_boot` | 60 | 5,682 | 1.6% | 14 | 368 | 41 | 7 | 6 | 6 |
| `crypto_and_secboot` | 39 | 5,018 | 1.4% | 14 | 1,592 | 25 | 0 | 0 | 0 |
| `efuse` | 37 | 4,222 | 1.2% | 13 | 626 | 22 | 2 | 2 | 2 |
| `uart_usb_serial_loader` | 39 | 4,196 | 1.2% | 6 | 366 | 31 | 2 | 1 | 1 |
| `boot_and_vectors` | 26 | 4,028 | 1.1% | 2 | 984 | 24 | 0 | 0 | 0 |
| `tjpgd` | 4 | 3,548 | 1.0% | 2 | 3,184 | 2 | 0 | 0 | 0 |
| `libc_string_ctype` | 58 | 3,190 | 0.9% | 44 | 1,820 | 12 | 6 | 4 | 4 |
| `cache_mmu` | 56 | 3,122 | 0.9% | 39 | 2,202 | 10 | 9 | 9 | 9 |
| `gpio` | 23 | 2,960 | 0.8% | 4 | 284 | 17 | 2 | 0 | 0 |
| `coexist` | 24 | 958 | 0.3% | 22 | 874 | 2 | 15 | 11 | 11 |
| `newlib_stubs_and_heap` | 46 | 804 | 0.2% | 30 | 484 | 16 | 0 | 0 | 0 |
| `riscv_intc` | 9 | 524 | 0.1% | 2 | 42 | 4 | 5 | 5 | 5 |
| `rtc_and_reset` | 11 | 428 | 0.1% | 4 | 100 | 5 | 3 | 3 | 3 |
| `crc_md5` | 7 | 388 | 0.1% | 6 | 336 | 0 | 1 | 1 | 1 |
| **TOTAL** | **2,040** | **357,504** | **100%** | **1,640** | **284,804** | **347** | **239** | **153** | **94** |

*Note:* Total executable ROM in `rev3` is **365,968 B** (`.fixed.text` 7,552 B + `.init.text` 460 B + `.bt_text` 224,928 B + `.text` 133,028 B). The 8,464 B difference above 357,504 B is the 1,803 4-byte `j` trampolines in `.fixed.text` (7,212 B), the `.init.text` reset/unpack glue (198 B), and alignment/data tables (`0x40059200`–`0x40059590` unpack/clear tables).

### `.rodata`, `.data`, and `.bss` Sections (`rev3`)

ROM's non-text storage totals **24,716 B `.rodata`** (`.rodata` 20,168 B at `0x3ff19c00` + `.rodata.interface` 4,548 B at `0x3ff1ee3c`), **1,328 B initialized `.data`** (excluding `.stack_pro`), and **84,734 B `.bss`** (including 71,936 B `.bss_shared_bufs` and 8,204 B `.stack_pro`, both reclaimed by IDF):

| Subsystem | `.data` (B) | `.bss` (B) | Named ELF Sections (`rev3`) |
|---|---:|---:|---|
| Boot shared buffers & stack | 4 | 80,140 | `.static_dram_start` (4), `.bss_shared_bufs` (71,936), `.stack_pro` (8,204) — **reclaimed** |
| ETS / Boot / SPI-slave / INTC | 4 | 2,416 | `.data_ets_delay` (4), `.bss_ets` (2,060), `.bss_riscv` (256), `.bss_spi_slave` (68), `.bss_ets_printf` (20), `.bss_ets_apb_backup` (8), `.bss_ets_rtc` (4) |
| BLE controller | 200 | 1,488 | `.data_btdm` (12), `.data.interface.bluetooth` (188), `.bss_btdm` (40), `.bss.interface.bluetooth` (1,448) |
| PHY / RF | 700 | 4 | `.data_phyrom` (700: `g_phyFuns_instance` 696 + `rom_phyFuns` 4), `.bss.interface.eco3_phy` (4) |
| Wi-Fi PP / LMAC | 348 | 456 | `.data_pp_rom` (348), `.bss_pp_rom` (204), `.bss.interface.rom_pp` (252) |
| SPI Flash | 48 | 92 | `.data_spi_flash` (32), `.data.interface.{esp_flash,spi_flash_chips,spiflash_legacy}` (16), `.bss_spi_flash` (84), `.bss.interface.{esp_flash,spiflash_legacy}` (8) |
| UART / USB-Serial | 4 | 58 | `.data_uart` (4), `.bss_uart` (56), `.bss.interface.usb_uart` (2) |
| Wi-Fi `net80211` | 4 | 36 | `.data_net80211_rom` (4), `.bss.interface.rom_net80211` (36) |
| Coexistence | 4 | 24 | `.data_coexist_rom` (4), `.bss.interface.rom_coexist` (24) |
| Newlib / libc | 0 | 16 | `.bss_newlib` (8), `.bss.interface.newlib` (8) |
| Cache / MMU | 12 | 4 | `.data_cache` (8), `.data.interface.cache` (4), `.bss.interface.cache` (4) |
| Common (`ets_ops_table_ptr`) | 4 | 0 | `.data.interface.common` (4) |

---

## 2. ROM Revisions: `rev0`, `rev3`, and `rev101`

Every ESP32-C3 ROM places `_rom_chip_id` (`0x40000010` = `5`) and `_rom_eco_version` (`0x40000014`) in `.fixed.text` (`esp32c3.rom.version.ld`), followed by a table of 4-byte `j` trampolines (`__call_*`) so exposed symbol addresses stay ABI-stable across mask respins even when function bodies shift.

| ELF | `_rom_eco_version` | Build String (`.rodata`) | Compiler (`.comment`) | Unique Funcs | Trampolines | IDF Linker Scripts (`CMakeLists.txt`) |
|---|---:|---|---|---:|---:|---|
| `esp32c3_rev0_rom.elf` | `0` | `esp32c3-20200918` (`Aug 17 2020`) | GCC 8.2.0 (`esp-2020r1`) | 1,968 | 1,733 | Base `rom.ld` + `bt_funcs.ld` (`REV_MIN_FULL < 3`) |
| `esp32c3_rev3_rom.elf` | `3` | `esp32c3-api1-20210207` (`Feb  7 2021`) | GCC 8.2.0 (`esp-2020r1`) | 2,040 | 1,803 | Adds `eco3.ld` + `eco3_bt_funcs.ld` (`REV_MIN_FULL >= 3`) |
| `esp32c3_rev101_rom.elf` | `7` | `esp32c3-eco7-20230720` (`Mar  1 2023`) | GCC 8.2.0 + **GCC 8.4.0** (`esp-2021r2`) | 2,100 | 1,930 | Adds `eco7.ld` + `eco7_bt_funcs.ld` (`REV_MIN_FULL >= 101`, Rev v1.1) |

### What Changed Across Revisions
- **`rev0` → `rev3` (ECO3, +94 added, −22 removed, 67 size-changed):**
  - Added **direct-boot** support (`ets_run_direct_boot`, `ets_loader_is_direct_boot_jump`), `detect_spi_flash_chip`, `esp_flash_read_chip_id`, `esp_rom_spiflash_write_disable`, `chip726_phyrom_version_num`, `ieee80211_gettid`, `ppProcTxCallback`, `ip_funcs_eco_init`, and 29 new ECO3 BT helpers (`esp32c3.rom.eco3_bt_funcs.ld`).
  - **Dramatic BLE ROM refactoring:** `r_lld_adv_start` shrank from 6,448 B → 1,042 B, `r_lld_adv_dynamic_pti_process` from 3,188 B → 104 B, `r_lld_adv_ext_chain_construct` from 2,228 B → 188 B, and `r_lld_con_tx_prog` from 1,376 B → 280 B (factored into table-dispatched sub-helpers so ECO3+ patches could intercept finer-grained steps).
  - Removed 20 old `check_condCOUNTER.*` glitch-check clones (renumbered) plus `hal_clear_sta_tsf_active_state` and `hal_pm_unblock_txq`.
- **`rev3` → `rev101` (ECO7 / Silicon v1.1, +156 added, −96 removed, 333 size-changed):**
  - **Compiler upgrade for `libgcc`/runtime:** `.comment` gains `GCC: (crosstool-NG esp-2021r2) 8.4.0`, shrinking soft-float `libgcc` routines by ~25% (`__adddf3` 2,012 B → 1,544 B, `__divdc3` 1,924 B → 1,188 B).
  - **Dead-code pruning to fund BLE ECO7 patches:** Removed **96 functions**, including **21 `rom_*` PHY functions** that `libphy.a` always overrode in `g_phyFuns_instance` anyway (`rom_wifi_set_tx_gain`, `rom_chip_i2c_readReg`, `rom_disable_wifi_agc`, `rom_set_noise_floor`, `rom_tsens_temp_read`, etc.), **20 `hal_mac_*`/`hal_pwr_*` Wi-Fi HAL functions**, **25 unused newlib `_open_r`/`_read_r`/`__retarget_lock_*` stubs**, and `ip_funcs_eco_init`.
  - **Added 156 functions:** 109 new BLE ECO7 controller hooks (`r_llc_*_eco`, `r_ke_task_handler_{pre,end,get_overwrite}`, `r_btdm_vnd_offload_*`, `r_bt_bb_restart_hw_recorrect`, exposed via `esp32c3.rom.eco7_bt_funcs.ld`), plus `explicit_bzero` and `ieee80211_hdrsize`.

### Which ROM Do Our Rig Boards Run? (**Confidence: High — Direct Observation**)
Our rig boards report silicon `revision=0.4` (ECO4, `CONFIG_ESP32C3_REV_MIN_4`). **They run `esp32c3_rev3_rom.elf` (`_rom_eco_version = 3`).**
- **Direct primary evidence:** Serial captures from the rig boards (e.g. `local/cumulative-check/capture-8Tn7qVHj/board/source-serial.log:26`) print verbatim:
  ```
  ESP-ROM:esp32c3-api1-20210207
  ```
  That string matches `esp32c3_rev3_rom.elf` byte-for-byte (`0x3ff1b860`), confirming that ECO4 (`v0.4`) was a silicon/analog revision that did **not** respin the mask ROM. Only Rev `v1.1` (`REV_MIN_FULL = 101`) introduces the ECO7 (`rev101`) ROM.

---

## 3. What ESP-IDF v6.1.1 Exposes, Hides, and Links

### All 22 ESP32-C3 ROM Linker Scripts
Controlled by `components/esp_rom/CMakeLists.txt` (lines 88–367) and `components/esp_hal_regi2c/esp32c3/rom.regi2c.ld`:

| Script | `=` (Hard) | `PROVIDE` | `= 0` (Stub) | When Linked in IDF v6.1.1 App Build |
|---|---:|---:|---:|---|
| `esp32c3.rom.ld` | 653 | 211 | 0 | Always (core ETS, PHY, Wi-Fi PP/net80211/coex, cache, flash, UART, GPIO, crypto, miniz, tjpgd) |
| `esp32c3.rom.api.ld` | 0 | 38 aliases | 0 | Always (`esp_rom_*` alias names → legacy ROM names) |
| `esp32c3.rom.bt_funcs.ld` | 851 | 0 | 0 | When `NOT CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY` |
| `esp32c3.rom.eco3.ld` | 56 | 3 | 0 | When `CONFIG_ESP32C3_REV_MIN_FULL >= 3` (default on C3) |
| `esp32c3.rom.eco3_bt_funcs.ld` | 29 | 0 | 0 | When `REV_MIN_FULL >= 3` and `NOT CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY` |
| `esp32c3.rom.eco7.ld` | 74 | 0 | 0 | When `CONFIG_ESP32C3_REV_MIN_FULL >= 101` (Rev v1.1 only) |
| `esp32c3.rom.eco7_bt_funcs.ld` | 109 | 0 | 0 | When `REV_MIN_FULL >= 101` and `NOT CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY` |
| `esp32c3.rom.libgcc.ld` | 90 | 0 | 0 | When `CONFIG_COMPILER_FLOAT_LIB_FROM_GCCLIB` (default) |
| `esp32c3.rom.libc.ld` | 39 | 0 | 0 | Always (`CONFIG_ESP_ROM_HAS_NEWLIB`) |
| `esp32c3.rom.libc-suboptimal_for_misaligned_mem.ld` | 7 | 0 | 0 | When `NOT CONFIG_LIBC_OPTIMIZED_MISALIGNED_ACCESS` (`memcpy`, `memmove`, `memset`, `strcmp`, `strcpy`, `strlen`, `strncmp`) |
| `esp32c3.rom.newlib.ld` | 25 | 5 | 0 | When `CONFIG_LIBC_NEWLIB` |
| `esp32c3.rom.newlib-nano.ld` | 12 | 0 | 0 | **Not linked on C3 app builds** (`CONFIG_ESP_ROM_HAS_NEWLIB_32BIT_TIME` blocks it at `CMakeLists.txt:334`) |
| `esp32c3.rom.newlib-time.ld` | 1 | 3 | 0 | **Not linked on C3** (32-bit `time_t` incompatibility) |
| `esp32c3.rom.version.ld` | 2 | 0 | 0 | Always (`_rom_chip_id`, `_rom_eco_version`) |
| `rom.regi2c.ld` (`esp_hal_regi2c`) | 4 | 0 | 0 | Always (`rom_i2c_{read,write}Reg{,_Mask}`) |
| `esp32c3.rom.ble_{50,cca,dtm,master,scan,smp,test}.ld` | 0 | 0 | 124 total | Linked when the corresponding BLE feature is **disabled** in Kconfig — sets those controller symbols to `= 0` so `r_ip_funcs_ro` slots become `NULL` and dead-strip flash code |

### Deliberately Unexposed ROM Functions (261 in `rev3`)
Of `rev3`'s 2,040 unique functions, **1,779** are exposed by a standard Wi-Fi + BLE (IRAM) rev3 build and **261 are unexposed** (plus 12+ `newlib-nano` functions excluded by Kconfig):
- **Bootloader/loader internals & glitch-hardening (`~100` funcs):** `_vector_table`, `_interrupt_handler`, `main`, `ets_loader_*`, `ets_unpack_flash_code`, `Uart*` download-mode handlers, and 16 `check_condCOUNTER.*` fault-injection counter checks. Only needed before the 2nd-stage bootloader runs.
- **Newlib 32-bit `time_t` & nano-printf (`~68` funcs):** `esp_rom/CMakeLists.txt:334` explicitly blocks `esp32c3.rom.newlib-nano.ld` because C3's ROM newlib was compiled with 32-bit `time_t`, whereas IDF v6.1.1 uses 64-bit `time_t` (also `_atoi_r`, `_atol_r`, `__itoa`, `__utoa`, etc. are linked from IDF's `libc.a`).
- **Wi-Fi HAL/PHY internals (`32` `wifi_pp` + `4` `phy_rf` + `1` `wifi_net80211`):** e.g., `hal_mac_*`, `hal_random`, `hal_set_tx_pti`, `hal_enable_sta_beacon_filter`, `ieee80211_ampdu_enable`, `rom_rx_gain_force`, `rom_mac_tx_chan_offset`. Replaced by `libpp.a`/`libnet80211.a` or only reached internally via `g_phyFuns_instance`.
- **IDF C patches (`components/esp_rom/patches/`):** Functions exposed with `PROVIDE(...)` or wrapped by IDF C files:
  - `esp_rom_spiflash_clear_bp` (`patches/esp_rom_spiflash.c:44`): replaces ROM's `esp_rom_spiflash_unlock` because the ROM version *"sometimes reads the wrong status register"* and can inadvertently set the Status Register Protect bit.
  - `CONFIG_SPI_FLASH_ROM_IMPL=n` (default on C3): IDF links its own flash driver in IRAM/flash rather than calling ROM's 167 `spi_flash` functions (`0` called in our Wi-Fi and BLE ELFs).
  - `esp_rom_efuse.c`, `esp_rom_gpio.c`, `esp_rom_crc.c`, `esp_rom_serial_output.c`: provide IDF-safe wrappers/overrides.

### What Real Linked Firmware Actually Calls (Retail vs Ours)
Scanning the disassembly of our linked ELFs (`generate_rom_functions.py`):
- **Wi-Fi (`local/cumulative-check/{retail,removed}/c3_diagnostic.elf`):**
  - `wifi_retail`: **238** distinct ROM functions called directly; `wifi_removed`: **235**.
  - **Difference:** only 4 PHY functions (`rom_bt_filter_reg`, `rom_phy_ant_init`, `rom_phy_freq_mem_backup`, `rom_wifi_agc_sat_gain`) called directly in retail vs via C/`g_phyFuns` in ours, plus `uart_tx_flush` in `wifi_removed`. **100% agreement on all 100 `wifi_pp_lmac`, 27 `wifi_net80211`, and 15 `coexist` ROM functions.**
- **BLE IRAM (`local/ble-check/{retail,removed}/c3_diagnostic.elf`):**
  - `ble_retail`: **153** distinct ROM functions called directly (60 `ble_controller` + 29 `phy_rf` + 18 `libgcc` + 11 `coexist` + 9 `cache_mmu` + 26 system/libc); `ble_removed`: **149** (exact same 4 PHY functions differ, **0** other differences!).
  - Additionally, **753 BLE ROM functions** (`496` in `r_ip_funcs_p` + `215` in `r_modules_funcs_p` + `42` in `r_plf_funcs_p`) are called indirectly through the RAM tables — matching `graded_built_audit.py`'s **"774 ROM"** bodies (753 table + direct/helper overlap) when the survey was written; the ledger now marks 810 `libbtdm_app.a` bodies `runs_from: rom`.
- **BLE Flash-Only (`local/ble-check/retail-flash/c3_diagnostic.elf`):**
  - Only **94** distinct ROM functions called directly — **0 `ble_controller` functions**! Only `phy_rf` (29), `libgcc` (18), `coexist` (11), `cache_mmu` (9), and system/libc remain in ROM.

---

## 4. Patch and Function Tables

### How ROM `.data` and `.bss` Reach RAM at Boot
At hardware reset, `_start` (`0x40000000`) jumps to `_init` (`0x40001e90` in `.init.text`):
1. Sets `mtvec` to `_vector_table` (`0x40001d00`), sets `sp = 0x3fcde710` (`ets_intr_count`).
2. **`unpackloop` (`0x40001ef8`):** Walks a 16-byte-stride descriptor table at `0x40059200`–`0x40059400` (`dst_start, dst_end, src_rom`) copying **14 initialized `.data*` sections** from ROM into DRAM (`0x3fcdf060`–`0x3fce0000`), including `.data_phyrom` (700 B from `0x400597dc` → `g_phyFuns_instance` at `0x3fcdf300`), `.data_pp_rom` (348 B), `.data.interface.bluetooth` (188 B), and the 4-byte interface pointers (`rom_cache_internal_table_ptr`, `esp_flash_api_funcs`, `rom_spiflash_legacy_funcs`, `ets_ops_table_ptr`).
3. **`clearloop` (`0x40001f2a`):** Walks a 12-byte-stride descriptor table at `0x40059410`–`0x40059590` zeroing **20 `.bss*` sections** (including all `.bss.interface.*` pointer slots so uninitialized table pointers start as `NULL`).
4. Jumps to `main` (`0x40047e3c`), the 1st-stage ROM bootloader. **IDF never re-runs `_init`**; instead, IDF preserves `0x3fcdf060`–`0x3fce0000` across the 2nd-stage bootloader and app startup, and subsystem init functions (`phy_get_romfunc_addr`, `btdm_controller_init`, `wdev_funcs_init`, `net80211_funcs_init`, `coex_rom_osi_funcs_init`, `esp_libc_init`, `esp_flash_init_os_functions`) allocate or patch the RAM tables at runtime.

### Complete Inventory of ROM Function-Pointer Tables (18 Tables, see `rom_tables.json`, regenerated)

| Table / Pointer | RAM Address | Size (Slots) | ROM Default | Initialized / Patched By | Retail Slot Split (ROM / Patched / Null) | ROM Indirect Call Sites |
|---|---|---:|---|---|---|---:|
| **`g_phyFuns_instance` (`rom_phyFuns`)** | `0x3fcdf300` (`0x3fcdf5b8`) | 696 B (174) | All 174 `rom_*` PHY funcs | ROM `_init`, patched in-place by `phy_get_romfunc_addr()` (`libphy.a`) | **146 ROM / 28 patched** (rev3); 34 patched on rev0 | 60+ |
| **`r_ip_funcs_p`** | `0x3fcdff8c` | 2,532 B (633) | `NULL` | `btdm_controller_init()` copies `.rodata.r_ip_funcs_ro` to heap | **496 ROM / 20 IRAM / 46 flash / 71 null** (static RO; + runtime ECO/hack patches) | ~1,400+ |
| **`r_modules_funcs_p`** | `0x3fcdff88` | 976 B (244) | `NULL` | `btdm_controller_init()` copies `.rodata.r_modules_funcs_ro` to heap | **215 ROM / 3 IRAM / 22 flash / 4 null** | ~900+ |
| **`r_plf_funcs_p`** | `0x3fcdff80` | 280 B (70) | `NULL` | `btdm_controller_init()` copies `.rodata.r_plf_funcs_ro` to heap | **42 ROM / 9 IRAM / 19 flash / 0 null** | ~1,000+ |
| **`r_osi_funcs_p`** | `0x3fcdff84` | External | `NULL` | `btdm_osi_funcs_register()` (`bt.c:osi_funcs_ro`) | All IDF/FreeRTOS wrappers | ~150+ |
| **`r_hli_funcs_p`** | `0x3fcdff90` | External | `NULL` | `btdm_hli_funcs_register()` (`libbtdm_app.a`) | All HLI ISR wrappers | 2 |
| **`r_h4tl_eif_p`** | `0x3fcdff94` | External | `NULL` | `r_h4tl_eif_register()` (`libbtdm_app.a`) | All VHCI/H4TL callbacks | 1 |
| **`bt_rf_coex_hooks_p`** | `0x3fcdffc8` | 60 B | `NULL` | `bt_rf_coex_hook_register()` (`libbtdm_app.a`) | All coex hooks | 4 |
| **`pp_wdev_funcs`** | `0x3fcdf958` | 784 B (196) | `NULL` | `wdev_funcs_init()` (`libpp.a` / our C) | **93 ROM / 44 IRAM / 56 flash / 3 null** | ~150+ |
| **`net80211_funcs`** | `0x3fcdf86c` | 188 B (47) | `NULL` | `net80211_funcs_init()` (`libnet80211.a` / our C) | **25 ROM / 6 IRAM / 14 flash / 2 other** | 23+ |
| **`coexist_funcs`** | `0x3fcdf83c` | 48 B (12) | `NULL` | `coex_rom_osi_funcs_init()` (`libcoexist.a` / our C) | **10 ROM / 1 IRAM / 1 flash** | 9+ |
| **`g_osi_funcs_p`** | `0x3fcdf954` | External | `NULL` | `wifi_osi_funcs_register()` (`esp_wifi_init`) | All IDF Wi-Fi OS wrappers | 34+ |
| **`g_coa_funcs_p`** | `0x3fcdf838` | External | `NULL` | `esp_coex_adapter_register()` (`esp_coex`) | All IDF Coex OS wrappers | 2+ |
| **`rom_cache_internal_table_ptr`** | `0x3fcdffd4` | 60 B (15) | `rom_default_cache_internal_table` (`0x3ff1e434`) | ROM `_init` (unpatched on C3) | **15 ROM / 0 patched** | 15 |
| **`esp_flash_api_funcs`** | `0x3fcdffe4` | 12 B (3) | `esp_flash_default_api_funcs` (`0x3ff1e1d8`) | ROM `_init`; patched by `esp_flash_init_os_functions()` (`esp_flash_api.c:187`) | **1 ROM / 2 patched** (`start_prog`, `flash_end_flush_cache`) | 15 |
| **`ets_ops_table_ptr`** | `0x3fcdfffc` | 4 B (1) | `ets_ops_default_table` (`0x3ff1b788`: `ets_delay_us`) | ROM `_init` (unpatched on C3) | **1 ROM / 0 patched** | 3 |
| **`syscall_table_ptr`** | `0x3fcdffe0` | 168 B (42) | `NULL` | `esp_libc_init()` (`components/esp_libc/src/newlib_init.c:137`) | All IDF newlib/lock syscalls | 39 |
| **`g_flash_guard_ops` / `rom_spiflash_legacy_funcs`** | `0x3fcdfff8` / `0x3fcdfff4` | 44 B (11) | `NULL` / `0x3ff1e1ac` | ROM `_init` + `spi_flash_guard_set()` | IDF guard ops | 12 |

*Single-pointer ROM hooks also exist in `.bss_ets*` / `.bss.interface.rom_*`:* `_putc1` (`0x3fcdf638`), `_putc2` (`0x3fcdf63c`), `ets_printf_lock`/`unlock` (`0x3fcdf640`/`0x3fcdf648`), `_rom_apb_backup_lock`/`unlock` (`0x3fcdf654`/`0x3fcdf658`), `s_intr_handlers` (`0x3fcdef60`, 32 × 8 B), `sta_rxcb`, `mesh_rxcb`, `s_netstack_free`, `s_encap_amsdu_func`, `g_tx_done_cb_func`, `wifi_sta_rx_probe_req`, `s_michael_mic_failure_cb`, `g_timer_func`, `g_net80211_tx_func`, `g_config_func`, `g_esp_mesh_quick_funcs_ptr`, `rwip_rf`, `rwip_param`.

---

## 5. Call Graph and Closed Subgraphs

From full RV32IMC disassembly of `esp32c3_rev3_rom.elf` ([generate_rom_functions.py](../tools/rom-survey/generate_rom_functions.py)):
- **1,162 direct ROM-internal call edges** (`jal`/`j`/tail-calls, resolving all 1,803 `.fixed.text` trampolines).
- **3,988 resolved indirect table-slot calls** (plus 106 `.rodata` switch jumps and 1,032 dynamic callback/struct-pointer calls).

### Closed Subgraphs (Fully Replaceable Without Touching ROM Text)
A ROM function with **0 ROM-internal direct callers** has every caller either outside ROM or through a RAM patch-table slot, so redirecting its linker symbol and/or table slot completely disconnects the ROM copy:
- **Total closed:** **1,640 of 2,040 functions (80.4%) — 284,804 B (79.7% of `.text`)**.
- **Radio subsystems are overwhelmingly closed:**
  - `ble_controller`: **846 / 870 (97.2%) — 193,466 B** (already proven replaceable by `libbtdm_app_flash.a`!)
  - `wifi_pp_lmac`: **178 / 187 (95.2%) — 27,096 B** (~26.5 KiB in IRAM/flash to replace all ROM PP/LMAC!)
  - `phy_rf`: **175 / 176 (99.4%) — 14,886 B** (~14.5 KiB to replace all ROM PHY!)
  - `wifi_net80211`: **39 / 39 (100.0%) — 8,622 B** (~8.4 KiB to replace all ROM `net80211`!)
  - `coexist`: **22 / 24 (91.7%) — 874 B** (<1 KiB to replace all ROM coexist!)
  - **All non-BLE radio ROM combined (`wifi_pp_lmac` + `phy_rf` + `wifi_net80211` + `coexist`):** only **~50.3 KiB** (51,478 B) of closed `.text`!

### ROM-Internal-Only Functions (Cannot Be Redirected)
**347 functions (52,078 B, 14.6% of `.text`)** have `>= 1` ROM-internal direct caller, `0` external calls in our linked images, and appear in `0` patch tables. These are concentrated in `spi_flash` (73 funcs), `ets_sys_and_boot` (41), `uart_usb_serial_loader` (31), `crypto_and_secboot` (25), `boot_and_vectors` (24), `efuse` (22), `newlib_stdio_stdlib` (22), `gpio` (17), and `newlib_stubs_and_heap` (16). Only **24** of them live in radio subsystems (`17` tiny internal helpers in `ble_controller`, `5` in `wifi_pp_lmac`, `2` in `coexist`, `0` in `phy_rf` and `wifi_net80211`).

---

## 6. RAM Footprint

ESP32-C3 has **400 KiB (`0x64000` B)** of internal SRAM mapped as dual-bus D/IRAM (`DRAM 0x3FC7C000–0x3FCE0000`, `IRAM 0x4037C000–0x403E0000`, offset `0x00700000`; see `components/esp_system/ld/esp32c3/memory.ld.in` and `components/heap/port/esp32c3/memory_layout.c`):

| DRAM Address Range | Size | Owner / Purpose | Available to App? |
|---|---:|---|---|
| `0x3FC7C000`–`0x3FC80000` | 16,384 B (16 KiB) | Fixed L1 ICache (`ICACHE_SIZE = 0x4000`) | No (hardware cache) |
| `0x3FC80000`–`0x3FCCE710` | 321,296 B (313.8 KiB) | `dram0_0_seg` / `iram0_0_seg` (static app IRAM + DRAM + heap) | **Yes (link-time + runtime)** |
| `0x3FCCE710`–`0x3FCDC704` | 57,332 B (56.0 KiB) | 2nd-stage bootloader loader segment + upper part of ROM `.bss_shared_bufs` (`0x3fccae04`–`0x3fcdc704`) | **Reclaimed into heap at RTOS startup** |
| `0x3FCDC704`–`0x3FCDE710` | 8,204 B (8.0 KiB) | ROM startup stack (`.stack_pro`, `stack_sentry = 0x3fcdc710`, `stack = 0x3fcde710`) | **Reclaimed into heap at RTOS startup** |
| `0x3FCDE710`–`0x3FCDF060` | 2,384 B (2.3 KiB) | ROM `.bss_ets` (2,060 B), `.bss_spi_slave` (68 B), `.bss_riscv` (256 B) | **Reclaimed into heap** (`dram0_rtos_reserved_start = 0x3fcdf060`) |
| `0x3FCDF060`–`0x3FCE0000` | **4,000 B (3.91 KiB)** | **Permanent ROM reserved region** (`ets_rom_layout_p->dram0_rtos_reserved_start` to `SOC_DIRAM_DRAM_HIGH`) | **No** (except **1,688 B** of BTDM `.data`/`.bss` reclaimable via `esp_bt_controller_rom_mem_release()`) |

**Net application SRAM:** **389,216 B (~380.1 KiB)** runtime D/IRAM (or **390,904 B** with BT ROM RAM released), plus **8 KiB** RTC Fast RAM (`0x50000000`–`0x50002000`).

---

## 7. Notable Findings

1. **Wi-Fi still executes 100+ MAC/PP/net80211/coex functions from mask ROM in both retail and ESP32-C3 Prime.**
   Because `esp32c3.rom.ld` uses hard `=` assignments (not `PROVIDE`), `ppTask`, `lmacRxDone`, `ieee80211_crypto_encap`, `coex_core_request`, and ~100 siblings resolve to ROM `0x4000xxxx` even when our C or the retail archives define identically named symbols! Those ROM bodies then call back into our reconstructed C through `pp_wdev_funcs` (100 IRAM/flash slots), `net80211_funcs` (20 IRAM/flash slots), and `coexist_funcs` (2 IRAM/flash slots). Replacing all non-BLE Wi-Fi/PHY/Coex ROM code would only require ~50.3 KiB of flash/IRAM and changing `esp32c3.rom.ld` to `PROVIDE` (or omitting those lines).
2. **Massive ROM-vs-blob symbol duplication (1,859 overlapping names across 7 archives).**
   - `libbtdm_app.a` (795 duplicates, 302 same size) and `libbtdm_app_flash.a` (796 duplicates, 141 same size): the flash archive deliberately re-implements the entire ROM BLE controller in flash; the IRAM archive includes patched copies and fallback objects.
   - `libpp.a` (188 duplicates, 39 same size), `libnet80211.a` (33, 3 same size), `libphy.a` (28, 20 same size), `libcoexist.a` (17, 2 same size). Same-size duplicates (e.g. `rom_phy_xpd_rf` 51 insns, `RC_GetAckTime` 9 insns) match in instruction count and differ only in linker relaxation / compiler version, whereas size-divergent duplicates (`ieee80211_crypto_encap` 112 B ROM vs 148 B blob) reflect post-tapeout patches.
3. **ECO7 (`rev101`) deleted 21 PHY ROM functions that `libphy.a` always patched out.**
   In `rev3`, `phy_get_romfunc_addr()` unconditionally overwrites 23 slots of `g_phyFuns_instance` plus 5 rev3-specific slots (28/174). In `rev101`, Espressif deleted 21 of those permanently shadowed ROM functions (`rom_wifi_set_tx_gain`, `rom_chip_i2c_readReg`, `rom_set_noise_floor`, `rom_tsens_temp_read`, etc.) to make room for 109 BLE ECO7 patches.
4. **898 ROM functions (145,774 B, 40.8% of `.text`) are completely dead in a Wi-Fi + BLE app.**
   Neither called directly nor present in any live patch table: `spi_flash` (164 funcs, 17.5 KiB), overridden `ble_controller` (129 funcs, 27.1 KiB), overridden `wifi_pp_lmac` (87 funcs, 19.0 KiB), unused `libgcc` (63 funcs, 19.9 KiB), `miniz` (12.0 KiB), `newlib` (8.8 KiB), `crypto_and_secboot` (5.0 KiB), `tjpgd` (3.5 KiB).
5. **Known ROM bugs worked around by patch tables & IDF patches:**
   - **BLE controller:** 66 slots of `r_ip_funcs_p`, 25 of `r_modules_funcs_p`, and 28 of `r_plf_funcs_p` are statically repointed to IRAM/flash (`_hack`/`_eco`/`_new` variants), plus runtime ECO patches in `btdm_controller_init()`.
   - **PHY/RF:** 28 `g_phyFuns_instance` slots repointed on `rev3` (`rom1_*`/`ram1_*`) to fix I2C critical-section locking, Wi-Fi/BT TX gain & power tracking, AGC, noise floor, and temperature sensor calibration.
   - **SPI flash:** `esp_rom_spiflash_clear_bp` (`patches/esp_rom_spiflash.c:44`) fixes a status-register read bug; `esp_flash_api_funcs` slots 0–1 wrap flash ops with cache/OS guards.
   - **Newlib:** 32-bit `time_t` in ROM prevents linking `esp32c3.rom.newlib-nano.ld` and `newlib-time.ld`.
6. **Non-obvious dependency of ESP32-C3 Prime on ROM layout:**
   - Our flash-only BLE build (`targets/esp32c3/baseline/main/btdm_flash_rom_tables.c`) installs its generated `ip_funcs`/`modules_funcs`/`plf_funcs` shims into the ROM's reserved `.bss.interface.bluetooth` pointers (`0x3fcdff80`–`0x3fcdff8f`), relying on the fact that the flash-only build never calls `esp_bt_controller_rom_mem_release()`.
   - Our reconstructed Wi-Fi `wdev_funcs_init()`, `net80211_funcs_init()`, and `coex_rom_osi_funcs_init()` must preserve the exact slot offsets expected by the 142 live Wi-Fi/Coex ROM functions still executing out of `0x4003c800`–`0x40045f60`.
