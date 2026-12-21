<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: ieee80211_add_extcap +0x1a and ieee80211_getcapinfo +0x0, the NULL-node arms (for review)

Archive: `libnet80211.a` sha256 `ce1d11b7…6791290`, member `ieee80211_output.o`.

| Body | Ledger | Site | Instruction | Arm the fixture misses |
|---|---|---|---|---|
| `ieee80211_add_extcap` (0xf6 bytes) | whole, partial 9/10 | +0x1a | `bnez a1,+0x44` | fall-through +0x1c: a1 == NULL, then `wifi_log`, then `j .` |
| `ieee80211_getcapinfo` (0x94 bytes) | whole, partial 6/8 | +0x0 | `beqz a0,+0x6` | taken +0x6: a0 == NULL, then `wifi_log`, then `j .` |

Both registers are the node argument (`ni`) of the body's entry assert. This proof covers only
the `ni == NULL` arm. The second clause of getcapinfo's assert (+0x4, `ni->ni_vap == NULL`) is a
memory read and is not covered here. It stays one-way, so getcapinfo stays partial whatever this
review decides. add_extcap has no second clause: +0x1a is its only one-way site, so approval would
make it strong.

Claim: every call of either body passes a register value that a dominating `beqz` in the caller has
just found non-zero. The NULL arms are therefore never reached. Only registers of the calling task
are involved: no memory, global state or concurrency.

Regenerate the listings (not committed):

    riscv32-esp-elf-ar p components/esp_wifi/lib/esp32c3/libnet80211.a ieee80211_output.o > o.o
    riscv32-esp-elf-objdump -dr --disassemble=<function> o.o     # each function named below

`tools/argchain.py` is a thin wrapper around review-05's reaching-definitions analysis `rd.py`
(unmodified, `../../infeasible-review-16/argaddr_verify/rd.py`, sha256 `298f0844…8225ded`). Its
output for every claim below is in `argchain-output.txt`.

## 1. Callers

- **Relocations.** `objdump -r` over every C3 archive under ESP-IDF v6.1.1's
  `components/*/lib/esp32c3/` and the BT controller library finds exactly four references to each
  body. All are `R_RISCV_CALL`, from `ieee80211_output.o`:

  | Caller | call to add_extcap | call to getcapinfo |
  |---|---|---|
  | `ieee80211_alloc_proberesp` | +0x260 | +0x18e |
  | `ieee80211_assoc_req_construct` | +0x446 | +0xa0 |
  | `ieee80211_assoc_resp_construct` | +0x242 | +0x160 |
  | `ieee80211_beacon_construct` | +0x1f0 | +0x64 |

- **Not address-taken.** There is no R_RISCV_32, HI20/LO12 or section-symbol
  (`.text.ieee80211_add_extcap`, `.text.ieee80211_getcapinfo`) reference, and no self-reference
  from either body's own section.
- **Not in ROM or IDF.** Neither name is a symbol of the esp32c3 rev0, rev3 or rev101 ROM ELFs, and
  none of the C3 ROM linker scripts (`components/esp_rom/esp32c3/ld`) names either. No ESP-IDF C
  source, header, `.ld` or `.lf` file names them. The only hits are the ESP32-C2 ROM scripts,
  which are not C3. The four callers are not C3 ROM symbols either, so retail runs the flash copies
  of the callers above.
- **IDF stubs.** `components/esp_wifi/src/wifi_init.c` defines empty stubs of
  `ieee80211_alloc_proberesp`, `ieee80211_assoc_resp_construct` and `ieee80211_beacon_construct`,
  but only under `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT`. In the default sdkconfig SoftAP support
  is on, so the stubs are not compiled. With them compiled, the caller set would only shrink.
  These three are weak (STB_WEAK) in the archive: an application strong definition of any of
  them is a new caller outside the domain (review 50).

## 2. Each argument is a guarded entry argument

Three direct callers, plus beacon_alloc (the guard for beacon_construct's a3), open with the same
assert pattern:

    alloc_proberesp / assoc_req_construct     assoc_resp_construct      beacon_alloc (guards
                                                                        beacon_construct's a3)
    +0x24  beqz a0,<assert>                   +0x12  beqz a0,<assert>   +0x22  beqz a0,<assert>
    +0x26  lw   s3,0(a0)                      +0x14  lw   s1,0(a0)      +0x24  lw   s4,0(a0)
    +0x2a  mv   s2,a0                         +0x16  mv   s0,a0         +0x28  mv   s2,a0
    +0x2c  bnez s3,<body>                     +0x18  bnez s1,<body>     +0x2a  bnez s4,<body>

Each `<assert>` block calls `wifi_log` and ends in a `j .` self-loop. Nothing leaves that loop.

- **The copy runs only when a0 != 0.** In each caller the copy (`mv s2,a0` / `mv s0,a0`) has
  exactly one predecessor, the `lw` before it. That `lw` has exactly one predecessor, the
  fall-through of the `beqz a0` (`argchain.py --preds`; jump-table targets included, and these
  functions have none). The `beqz` tests the entry value of a0 (`--reach`: ENTRY). So the copied
  value is the entry a0, and it is non-zero.
- **The value reaches the call.** At each call site, the reaching definitions of the argument
  register are exactly that copy, through one `mv`:
  - alloc_proberesp: add_extcap a1 = DEF@0x25e `mv a1,s2` ← DEF@0x2a `mv s2,a0` ← ENTRY; getcapinfo a0 =
    DEF@0x180 `mv a0,s2` ← DEF@0x2a.
  - assoc_req_construct: a1 = DEF@0x442 ← DEF@0x2a; a0 = DEF@0x9e ← DEF@0x2a.
  - assoc_resp_construct: a1 = DEF@0x240 `mv a1,s0` ← DEF@0x16 `mv s0,a0` ← ENTRY; a0 = DEF@0x15e ←
    DEF@0x16.
  - beacon_construct: a1 = DEF@0x1ee `mv a1,s7` ← DEF@0x2c `mv s7,a3` ← ENTRY; a0 = DEF@0x4e
    `mv a0,s7` ← DEF@0x2c.

  The only other writes to s2/s0/s7 in these functions are epilogue restores (`lw s2,64(sp)` and
  similar). In assoc_req_construct and assoc_resp_construct, there is also a later `lui`/`mv` load
  of a symbol address (s2 at +0x476/+0x480, s0 at +0x2c0/+0x2c4). The reaching-definitions
  result shows that none of these reaches the calls.
- **beacon_construct's a3.** beacon_construct has one caller, `ieee80211_beacon_alloc` +0x1b8.
  It is not address-taken, it is not a C3 ROM symbol, and ESP-IDF names it only in the default-off
  stub above. At that call, a3 = DEF@0x1b4 `mv a3,s2` ← DEF@0x28 `mv s2,a0` ← ENTRY. +0x28's only predecessor is
  +0x24, whose only predecessor is the fall-through of `beqz a0` at +0x22 (beacon_alloc's own
  entry assert). So beacon_construct's entry a3 is non-zero on every call, and so is s7.

So every call of add_extcap passes a1 != 0, and every call of getcapinfo passes a0 != 0. The body
never redefines either register before the site: add_extcap's +0x0..+0x18 are a frame setup and
stack stores (`--reach 1a:a1`: ENTRY), and getcapinfo's site is its first instruction. Hence
+0x1a never falls through and +0x0 is never taken.

## Assumptions and residuals

- **psABI.** Between the copy and the call, s0/s2/s7 survive the intervening calls because callees
  preserve s0-s11 (the RISC-V psABI). rd.py applies this by default (`RD_NO_PSABI=1` turns it
  off). The callees are compiled C from the pinned archives, ESP-IDF, or application callbacks such
  as the vendor-IE hooks. All follow the psABI, because the archives are built against it.
- **Registers are per task.** Interrupts and context switches save and restore them, so
  concurrency cannot change a value between the guard and the call.
- **Not "faults first".** The basis is the explicit `beqz` on the same register value. The `lw`
  at +0x26/+0x14/+0x24 is not used.
- **The wifi_log hook.** The NULL arm of each caller's assert calls `wifi_log`, which reaches the
  application's log hook, before the self-loop. A hook cannot make that path return into the
  caller's body: the code after `jalr` is `j .`.
- **Scope.** The argument is pinned to these archives and ESP-IDF v6.1.1. A new caller, or a
  codegen-changing edit to our C for either body, needs fresh evidence.

## Entries proposed for tools/infeasible_sites.json (after review)

    "ieee80211_add_extcap": [{"site": "0x1a",
      "argument": "a1 (ni) NULL arm: the 4 callers (alloc_proberesp, assoc_req_construct, assoc_resp_construct, beacon_construct; R_RISCV_CALL only, not in C3 ROM or IDF) pass a copy of an entry argument that a dominating beqz in the caller (or in beacon_alloc, beacon_construct's only caller) found non-zero; psABI",
      "evidence": "evidence/c3-snowball-08/libnet80211/strength-out/PROOF-ni-guarded-args.md; evidence/c3-snowball-08/libnet80211/strength-out/argchain-output.txt",
      "author": "claude/n80-s-out", "reviewer": "<reviewer>", "reviewed": "<date>"}],
    "ieee80211_getcapinfo": [{"site": "0x0", "argument": "a0 (ni) NULL arm: same four callers and guards as ieee80211_add_extcap 0x1a", "evidence": "(as above)", "author": "claude/n80-s-out", "reviewer": "<reviewer>", "reviewed": "<date>"}]
