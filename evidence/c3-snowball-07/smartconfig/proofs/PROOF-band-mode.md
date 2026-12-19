<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Band mode is 1 and channel band is 1 on the C3: sc_cmp_bssid_crc, sc_recv_completed, TOUCH_Deal_with

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-18. Archives: the pinned C3 `libsmartconfig.a`
and `libnet80211.a` (`sdk/c3-radio-archives.sha256`). Offsets are from the named function.

## Claim

Two values these bodies branch on are constants on the pinned C3:

- (A) `chm_get_band_from_chan` returns 1 for every argument;
- (B) the Wi-Fi band mode word `g_wifi_nvs->+1480` is exactly 1 on every path, including an
  application that writes the band-mode key into NVS itself.

Pinning the branches that compare them leaves these branch outcomes unreachable in the domain:

| Body | Never taken | Never falls through | Not reached at all |
|---|---|---|---|
| `sc_cmp_bssid_crc` (`sc_ieee80211.o`) | 0x194 | 0x16c, 0x198, 0x1ec | 0x1a4, 0x1b4, 0x1d0, 0x1f2, 0x1fe, 0x20e, 0x222 |
| `sc_recv_completed` (`sc_esptouch_v2.o`) | 0x228 | | 0x3ae, 0x3da, 0x3f8, 0x404, 0x40c |
| `TOUCH_Deal_with` (`sc_esptouch.o`) | 0x1388 | 0x10e0 | 0x10f2, 0x10f6, 0x1104, 0x1116, 0x1126, 0x13b6, 0x13bc, 0x13ca, 0x13de, 0x13ee |

The "not reached" column comes from the function's CFG with the pinned branches given their one
feasible direction (`tools/pinned_cfg.py`; no indirect jumps in any of the three). Regenerate it
with the commands in §5. 0x1d0 is pinned too, but it is unreachable either way.

## 1. (A) chm_get_band_from_chan

`libnet80211.a`, member `wl_chm.o`: the whole body is `li a0,1` / `ret`. It is the only definition
in the 17 pinned archives, and the C3 ROM linker scripts don't alias it. `tools/stub_retsets.py`
derives the same set, {1}.

## 2. (B) the band-mode word

`g_wifi_nvs` (`ieee80211_nvs.o`, .data) is set once, by `net80211_data_ptr_init`, to `&s_wifi_nvs`.
`s_wifi_nvs` is a 0x5cc-byte .bss object, so +1480..+1483 is its last word and is zero at boot.

Writers of +1480..+1483 in `libnet80211.a`:

1. **NVS load.** `wifi_nvs_cfg_init` registers NVS key 62 with
   `wifi_nvs_cfg_item_init(name, 62, type 0 (u8), size 1, min 1, max 1, default 1, &s_wifi_nvs+1480)`.
   The descriptor fields are +33 type, +36 min, +40 max, +44 default and +48 pointer; item_init's
   stores show this layout. `wifi_nvs_load` handles the u8 type as follows:
   - `nvs_get_u8` through the OS adapter (slot 280). On an error it goes to .L160.
   - Otherwise it stores the value with 0x106 `sb`, then tests 0x10c `blt a5,a4` (value < min) and
     0x114 `bltu a4,a5` (max < value). Either test goes to .L160.
   - .L160 (0x23a..0x23e) stores the default through the pointer.

   NVS disabled (`g_wifi_menuconfig`+36 == 0) and the restore path also end at .L160 or store the
   default. So an application that writes any value (AUTO = 3 included) to key 62 through the
   public `nvs_*` API before `esp_wifi_init` still gets 1. The store is one byte (`sb`).
2. **wifi_nvs_set(key, value, …).** For a u8 item it stores through the descriptor pointer (0x70/0x72)
   without a range check. Every call site in `libnet80211.a` passes a constant key, and only
   `wifi_set_band_mode_process` passes 62. Its stores at 0x56 and 0x84 (`sw a1,1480(a5)`) are the
   only instructions in the archive that store at +1480..+1483.
3. **wifi_set_band_mode_process** is the `ieee80211_ioctl` handler that `esp_wifi_set_band_mode`
   posts. On the C3, `esp_wifi_set_band_mode` returns 0x102 for any mode with bit 1 set
   (0x4e `andi a5,s0,2`, then `wifi_log` and `li a0,258`), so modes 2 and 3 never reach the handler.
   Mode 1 passes, and 0 is rejected at 0x20..0x26 (`mode - 1 ≤ 2`, unsigned). So the handler only
   ever stores 1.
4. **Other NVS items and bulk writes.** Of the 90 items `wifi_nvs_cfg_init` registers with a pointer
   into `s_wifi_nvs`, key 62's is the only one at or past +1400. A scan of every `memset`, `memcpy`,
   `memmove` and `str*cpy` call whose destination derives from the `g_wifi_nvs` pointer finds one
   destination: `cnx_auth_done` copies 6 bytes at +147. The scan is a register-tracking
   approximation (`proofs/tools/nvsbulk.py`, §5); the reviewer should check it independently.

5. **ROM.** The struct's address reaches ROM code only if RAM code hands it over.
   - **No ROM pointer slot.** The C3 ROM linker scripts (`esp_rom/esp32c3/ld`) bind pointer slots
     such as `wDevCtrl_ptr` and `g_wifi_menuconfig_ptr`. None names `g_wifi_nvs` or `s_wifi_nvs`.
   - **No store into memory.** In the 17 pinned archives, the only store of the address into memory
     is `net80211_data_ptr_init` 0x1a (`g_wifi_nvs = &s_wifi_nvs`). That variable is application
     .data, at an address fixed ROM code cannot name.
   - **Calls.** A register-tracking scan (`proofs/tools/nvsescape.py`) lists every call made while a register holding the address
     (or an offset from it) is in a0..a7.
     - The only ROM-bound callees are libc's `memcmp`, `strlen` and `memcpy`. `memcpy` takes the
       address only as its source (a1), except at `cnx_auth_done` (+147, 6 bytes; see item 4).
       `memset` appears only with a stale a5, which it doesn't read.
     - The scan finds one genuine indirect call: `ieee80211_beacon_construct` 0x248, through
       `esp_mesh_quick_funcs`+68 with a2 = +876. That slot is filled only by
       `esp_mesh_quick_funcs_init` (libmesh `mesh_quick.o`) with `ieee80211_add_mesh_ssid_ie`, an
       archive function that takes +876 as the SSID to copy into the frame.
   - **No ROM store at these offsets.** In the rev3 and rev101 ROMs (rev0 is excluded by the minimum
     chip revision), the only instruction storing at an immediate offset 1480..1483 is
     `tdefl_optimize_huffman_table`'s `sw s0,1480(sp)`, which is stack-relative.

   So no ROM code writes +1480..+1483.

So bytes +1481..+1483 stay 0 and byte +1480 is 1 after any load, and the word the bodies read with
`lw` is exactly 1.

## 3. The pinned branches

**sc_cmp_bssid_crc.**
- Entry falls to 0x2a..0x30 (`s3 = 0`, `s2 = 0`, `s5 = 2`) and jumps to the node loop 0x150..0x178.
  The only other write of s5 (`li s5,4` at 0x7e) is in the .L14 block (0x6a..0x14e). Every path
  out of that block returns through .L9 or .L22 (0x14e `j .L9`) and never enters 0x150.
- 0x16c `bne a0,s5` compares `chm_get_band_from_chan(node+84)` = 1 with 2: always taken. So
  0x170's `s3++` never runs, and s3 is 0 when the loop ends.
- 0x194 `bne a0,a5` compares the configured channel's band (1) with 1: never taken.
- 0x198 `bne s3,a0` compares 0 with 1: always taken, to .L26. So 0x19c..0x1d4 (0x1a4, 0x1b4,
  0x1d0) is unreachable.
- 0x1ec `bne a0,a5` compares the band (1) with 2: always taken, to .L22. So 0x1f0..0x226 (0x1f2,
  0x1fe, 0x20e, 0x222) is unreachable.

**sc_recv_completed.** 0x21e `li s6,1`, then 0x220 loads the band word (1) and 0x224 computes
`a4 = 0`. 0x228 `bltu s6,a4` (1 < 0, unsigned) is never taken, so .L115 (0x3ac..) is unreachable:
0x3ae, 0x3da, 0x3f8, 0x404 and 0x40c. That is the block that clears the SSID, sets the "resolve the
SSID by BSSID CRC" flag and calls `sc_cmp_bssid_crc`.

**TOUCH_Deal_with.**
- 0x10da loads the band word (1), and 0x10e0 `bne a3,a4` compares it with 3: always taken. So the
  fall-through block (0x10e4.., with 0x10f2, 0x10f6, 0x1104, 0x1116 and 0x1126) is unreachable.
- 0x1382..0x1386 computes `a5 = band − 1 = 0`. 0x1388 `bltu s9,a5` is never taken whatever s9 is,
  so its target block (0x13b6, 0x13bc, 0x13ca, 0x13de and 0x13ee) is unreachable.

## 4. Assumptions

- Pinned default sdkconfig and the pinned archives. A dual-band target that accepts
  `WIFI_BAND_MODE_AUTO`, or whose `chm_get_band_from_chan` depends on the channel, is outside the claim.
- Flash written by something other than the C3's own Wi-Fi stack or the application's `nvs_*` calls
  is out of domain. Even so, the load path in §2.1 replaces any value other than 1 with 1.

## 5. Regenerating

No disassembly is tracked. With ESP-IDF's toolchain on PATH and `IDF_PATH` set:

    d=$(mktemp -d) && cd "$d"
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a"
    riscv32-esp-elf-objdump -dr --disassemble=chm_get_band_from_chan wl_chm.o
    riscv32-esp-elf-objdump -dr --disassemble=wifi_nvs_cfg_init ieee80211_nvs.o | grep -B8 'li.*a1,62'
    riscv32-esp-elf-objdump -dr --disassemble=wifi_nvs_load ieee80211_nvs.o
    riscv32-esp-elf-objdump -dr --disassemble=wifi_nvs_set ieee80211_nvs.o
    riscv32-esp-elf-objdump -dr --disassemble=esp_wifi_set_band_mode ieee80211_api.o
    riscv32-esp-elf-objdump -dr --disassemble=wifi_set_band_mode_process ieee80211_ioctl.o
    riscv32-esp-elf-objdump -d *.o | grep -E '\s(sb|sh|sw)\s+\w+,148[0-3]\('
    ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a"
    riscv32-esp-elf-objdump -dr --disassemble=sc_cmp_bssid_crc sc_ieee80211.o
    riscv32-esp-elf-objdump -dr --disassemble=sc_recv_completed sc_esptouch_v2.o
    riscv32-esp-elf-objdump -dr --disassemble=TOUCH_Deal_with sc_esptouch.o

    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/nvsbulk.py     # in the libnet80211 members
    # nvsescape.py expects one subdirectory per pinned archive (*/*.o), each with that archive's members:
    python3 <repo>/evidence/c3-snowball-07/smartconfig/proofs/tools/nvsescape.py
    for r in rev3 rev101; do riscv32-esp-elf-objdump -d ~/.espressif/tools/esp-rom-elfs/*/esp32c3_${r}_rom.elf |
      grep -E '\s(sw|sh|sb)\s+\w+,148[0-3]\('; done
    grep -rn 'wifi_nvs' "$IDF_PATH/components/esp_rom/esp32c3/ld/"    # no match
    riscv32-esp-elf-objdump -dr --disassemble=esp_mesh_quick_funcs_init mesh_quick.o   # libmesh.a; slot 68

`tools/stub_retsets.py chm_get_band_from_chan` prints {1}. The "not reached" column, in the
directory holding the extracted libsmartconfig members:

    RD_TOOLS=<review 05 scripts> python3 tools/pinned_cfg.py sc_ieee80211.o sc_cmp_bssid_crc 16c:taken 194:fall 198:taken 1d0:taken 1ec:taken
    RD_TOOLS=<review 05 scripts> python3 tools/pinned_cfg.py sc_esptouch_v2.o sc_recv_completed 228:fall
    RD_TOOLS=<review 05 scripts> python3 tools/pinned_cfg.py sc_esptouch.o TOUCH_Deal_with 10e0:taken 1388:fall
