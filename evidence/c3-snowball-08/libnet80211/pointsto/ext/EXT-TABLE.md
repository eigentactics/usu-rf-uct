<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# External-function table for ptsto.py (pt-arity, 2026-12-21)

This is step 1 of the unblock plan in `../DEBT-pointsto.md`. `ext_table.json` gives the arity,
retain, write and return model of every named external that the 8 Wi-Fi/coex archives call
directly. `ptsto.py --ext-table ext_table.json` uses it instead of "every argument register
escapes". Under the 2026-12-21 ruling, A-EXT ("code outside the model never offsets a pointer it
receives") is not allowed as a bare premise. This table replaces it with a per-function entry for
each named external, each with its own provenance. `--esc-keep-offsets` (A-EXT) is still not
evidence and is not used here.

## Coverage

The archives are libnet80211, libpp, libmesh, libespnow, libcore, libsmartconfig, libwapi and
libcoexist, as pinned in `sdk/c3-radio-archives.sha256`. Their 120 members leave 171 symbols
undefined. Of those, 79 are called (a CALL or JAL relocation). The other 92 are only referenced:
they are data, plus function pointers that the code calls indirectly (see "Indirect calls").
All 79 called names have an entry. The table holds 80 entries; the extra one, `ets_printf`, is a
callee stub for the checker. A name missing from the table makes all eight registers escape, under
the reason `extern-untabled:NAME`.

Binding is where each name resolves in a default-sdkconfig C3 application. The reference build is
ESP-IDF v6.1.1 `examples/wifi/getting_started/station` with `sdkconfig.defaults` and
`sdkconfig.ci*` deleted, built by `idf.py set-target esp32c3 build`. Its ELF had sha256
`af90abb66342411a03cf7cad6d4cfbbec2d3526d352f67cc30b8fbc19010e817`. That build selects
`CONFIG_LIBC_PICOLIBC=y`, `CONFIG_COMPILER_FLOAT_LIB_FROM_GCCLIB=y` and
`CONFIG_ESP32C3_REV_MIN_3=y`. Each entry's `provenance` names the binding:

| Group | Bound to | Count | basis |
|---|---|---|---|
| libgcc (soft-float, 64-bit div/shift, bit ops) | ROM (rev3), via `esp32c3.rom.libgcc.ld` | 30 | rom-disasm |
| `memset`, `strlen`, `strnlen` | ROM | 3 | libc |
| `memcpy`, `memmove`, `memcmp`, `strcmp`, `strcpy`, `strncmp`, `strncpy` | esp_libc (IRAM) | 7 | libc |
| `free` | esp_libc `heap.c` → `heap_caps_free` → TLSF | 1 | source |
| `crc32_le`, `esp_crc8`, `roundup2`, `ets_delay_us`, `rom_read_hw_noisefloor`, 3× `*_rom_version_get` | ROM | 8 | rom-disasm |
| `ets_backup_dma_copy` | ROM | 1 | conservative |
| libphy (`ant_*`, `phy_*`, `set_rx_sense`, `noise_check_loop`, `chip_v7_set_chan_misc`, `register_chipv7_phy_init_param`) | libphy.a (sha `65d3591a…`) | 13 | archive-disasm (`phy_change_channel`: conservative) |
| `pp/net80211/mesh/sc/coexist_printf` | `esp_wifi/src/lib_printf.c`, `esp_coex/src/lib_printf.c` | 5 | source |
| `puts`, `putchar`, `snprintf`, `sprintf` | picolibc tinystdio | 4 | source |
| `esp_event_handler_register/unregister`, `esp_mesh_send_event_internal`, `esp_wifi_connect/disconnect` | ESP-IDF sources | 5 | source |
| `hexstr2bin` | wpa_supplicant `common.c` | 1 | app-disasm |

## Entry format

`{"schema": "ext-table/1", "functions": {NAME: entry}}`. `ptsto.load_ext_table` asserts the
following; a malformed entry is an error.

- `nargs`: the argument registers the callee may read (0–8). A 64-bit argument takes two
  registers. Registers at or above nargs are not passed, so nothing in them escapes.
- `variadic` with `varargs`: the flags for every register from nargs to a7.
- `kind`: `call` (the default) uses the flags. `copy` uses ptsto's block-copy model (contents of
  a1 flow into a0) for memcpy, memmove, strcpy and strncpy. `zero` is memset.
- `args[i]` holds the flags for one argument. An empty object means a scalar: never dereferenced,
  never kept, never passed on as a pointer.
  - `retain`: the callee may keep the pointer, or hand it to other code, beyond the call. The
    pointer and its contents escape (reason `ext-retain:NAME`).
  - `cesc`: values loaded through the pointer may be kept or handed on. The contents escape
    (`ext-content:NAME`).
  - `xfer: j`: the contents are copied into argument j's object and nowhere else. ptsto smears
    them into that object, and escapes them only if j's object is untracked.
  - `write`: `null`, `"any"`, or `[[off, size], …]`, relative to the argument.
  - `wval`: `data` means the callee stores only non-pointer bytes (X). `ptr` means it may store
    pointer values (X | ESC).
  - `wdeep`: the callee writes into objects reachable from the argument.
  - `narrow_store`: the scalar is stored only byte- or halfword-wide; the note says where.
- `ret` is one of:
  - `void` or `scalar`: X.
  - `untracked`: X.
  - `unknown`: X | ESC.
  - `{"derived": [i…], "offset": same|unknown}`: the return points into those arguments.
- The other fields do not affect the model: `basis`, `provenance`, `check` (where the checker
  finds the body: `app`, `rom` or `obj`), `mmio_note`, `arity_basis: abi` (libgcc), and
  `len_args` (length arguments added to a pointer argument).

Two modelling choices keep the table consistent with ptsto's own rules:

1. ptsto treats arithmetic on a pointer as a pointer at an unknown offset. So an external whose
   result is arithmetic on an argument returns `derived`: roundup2, strlen and strnlen.
2. A load whose address depends on an argument is a load through that argument. So a result that
   mixes loaded bytes is `unknown`: memcmp, strcmp, crc32_le, esp_crc8, and all of libgcc, whose
   routines (or their callee `__clzsi2`) index `__clz_tab` by an argument.

## Machine check: ext_check.py

`ext_check.py` computes a summary of the code each entry stands for and requires the entry to
cover it. Of the 80 entries, 61 carry a `check`, and all 61 pass (`check.out`). The bodies come
from three places:

- the rev3 ROM ELF: esp-rom-elfs 20260528, `esp32c3_rev3_rom.elf`, sha256
  `19ac22e08707df926fb0cf4c54795d4067b983fae8635f396ded173a6d78fc3c`. The checker follows the app's
  ROM trampolines to the bodies they jump to;
- the app ELF above;
- the pinned `libphy.a` members.

The summary is an argument-label dataflow over the control-flow graph, closed over direct callees.
It tracks stack slots and peripheral constants, and reads jump tables from the ELF. It reports:

- arity: an argument register read at or above nargs;
- retain: an argument stored outside the frame or outside a peripheral register;
- contents escaping;
- writes, with offsets, through an argument or through its contents;
- pointer stores into another argument's object;
- returns derived from or loaded through an argument;
- MMIO: argument bits stored into 0x60000000–0x600fffff, which the entry must explain in an
  `mmio_note`;
- unknown callees that receive a label.

A callee with its own entry is taken from the table, so contract entries such as the printf family
end the descent.

Checker rules a reviewer should know:

- **A-MASK.** An argument masked to 16 bits or less (`zext.b/h`, `sext.b/h`, `andi` with a mask
  up to 0xffff) carries no pointer label afterwards, because the C3 maps no object below 0x10000.
  Contents labels are not dropped, because byte copies move them. This premise belongs to the
  checker only; ptsto.py does not use it. It decides `chip_v7_set_chan_misc`.
- **Path-insensitive.** A register set on one path and read on a correlated one counts as read.
  For libgcc the arity comes from the ABI (`arity_basis: abi`), and extra reads are reported as
  `warn:` (`__divsf3`, `__mulsf3` and the float conversions).
- **MAXDEPTH 10 and recursion.** A deeper or recursive callee is TOP. If a label reaches it, that
  counts as retain plus a write to any offset, so the check fails. A register that reaches only a
  TOP callee is reported as `warn: arity … unanalysed callee` (`phy_get_most_tpw`,
  `phy_set_most_tpw`: a7, which neither body sets).
- `phy_set_most_tpw` stores its int8 argument with `sb` into `phy_param+0x98`. This is an
  accepted `narrow_store`, reported as a warning.

Entries without a check (19):

- **Contract entries** (14): the printf wrappers, puts, putchar, snprintf, sprintf, free, the
  esp_event calls, esp_mesh_send_event_internal and esp_wifi_connect/disconnect. Each cites the
  source lines it rests on.
- `memset`: the ROM body jumps into its unrolled store sequence through a computed address. The
  entry is ISO C 7.24.6.1.
- `ets_printf`: the checker stub.
- **Conservative entries** (2): `ets_backup_dma_copy` (an unresolved function-pointer call in the
  ROM body) and `phy_change_channel` (set_chanfreq's call tree is deeper than MAXDEPTH). Every
  argument they may receive is treated as kept and written through, so these entries are sound
  without a proof.

### Contract entries that rest on a domain reading (need a ruling)

- **printf wrappers** (`*_printf`, `lib_printf.c:26-42`). These vsnprintf into an 80-byte stack
  buffer and then log `"%s"` of that buffer. An app log hook therefore sees only text, never the
  caller's arguments. vsnprintf stores through no argument, because no format string in the 8
  archives contains `%n` (search below). The entries mark nothing as kept.
- **`puts`, `putchar`.** Characters go to stdout through the VFS. The entry treats text sent to
  the console as leaving the model; an app VFS driver receives a copy.
- **`free`.** `cesc` is set because the block's old contents stay in memory that a later
  non-zeroing allocation hands to other code. Dropping it would need a ruling that the domain never
  reads indeterminate heap memory. The OS-adapter `_free` slot (`OSI_NOWRITE` in ptsto.py, from the
  vap lane) does not content-escape. The two disagree, and that needs a ruling.

### %n search (printf entries)

Every member of the 8 archives was read whole: all sections, as NUL-split byte strings, which is
a superset of the format strings. The search pattern was
`%[-+ #0]*(\d+|\*)?(\.(\d+|\*))?(hh|h|ll|l|j|z|t|L)?n`. It found 120 members, 3,444 strings that
contain `%`, and **0 matches**. The pattern was checked on known positives (`a%nb`, `x%hhn`, `%5n`,
`%-ln`: all matched) and negatives (`%s %d %08x`: no match). It also matches the literal `%%n`, so
it can only over-report.

## Controls

`run.sh` needs riscv32-esp-elf binutils on PATH. The ext_check part also needs IDF_PATH and
esp-rom-elfs, and is skipped without them.

1. **ptsto.py with `ctl_table.json`** (`ctl_noesc.S`, `ctl_esc.S`, `ctl_ind.S`):
   - Positives: a retained node escapes (`ext-retain:ext_keep`), and an untabled external escapes
     every register.
   - Negatives: a read-only external, a zero-argument external given the node in a1, a 6-byte
     write range, a derived return, and an xfer into a global. For these, ESC stays empty and the
     writer lists are exact.
   - Indirect calls: a call through an untracked pointer makes the node escape (`indirect-ext`),
     and a call through an analysed function's own address does not. `--indirect-ext ignore`
     removes the escape.
2. **Each entry of `ctl_table_wrong.json` swapped in alone** (6 deliberately wrong facts). Every
   one changes the result as stated:
   - a retain flag makes the node escape;
   - a wrong arity makes it escape;
   - a short write range loses the node+20 writer;
   - a `scalar` return loses the store through the derived pointer;
   - a missing xfer loses the store through g_xbuf;
   - a missing retain makes the escape disappear.
3. **`check_controls.sh`**: five committed entries pass ext_check, and six single-fact mutations
   are rejected: two wrong nargs, a dropped cesc, a `scalar` return for crc32_le, a dropped
   mmio_note and a dropped narrow_store.

## Indirect calls (soundness fix, and the next blocker)

Before this change, an indirect call bound only the analysed address-taken functions. A call
through a pointer to ESP-IDF code was not an escape. Examples are the RX callbacks
(`sta_rxcb`/`mesh_rxcb` into esp_netif), `s_netstack_free`, `g_coa_funcs_p`, `coexist_funcs`, the
`net80211_funcs`/`pp_wdev_funcs` ROM tables, and `g_esp_mesh_quick_funcs_ptr`. ptsto now treats any
indirect call whose target register may hold something other than an analysed function's address
as a possible call outside the model (`indirect-ext`), and its arguments escape. Function pointers
loaded from memory are X, so almost every indirect call qualifies. Removing that needs the slot
tables of step 2/3 of the plan: for each table, which routine is in each slot. These are the
`calleeargs_slots`/`table_links` worlds for the OS adapter and libphy, which do not yet exist for
the netif/coex/ROM tables.
