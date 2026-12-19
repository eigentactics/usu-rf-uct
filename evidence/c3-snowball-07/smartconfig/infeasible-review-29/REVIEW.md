<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 29: C3 band mode and channel band in libsmartconfig.a

**Reviewer:** an independent subagent, 2026-12-19. It worked blind in `reviewer/` first and wrote
`reviewer/verdicts-before-proofs.txt` before it opened the proof.

**Proof reviewed:** `proofs/evidence/c3-snowball-07/smartconfig/proofs/PROOF-band-mode.md` and its
`tools/nvsbulk.py` and `tools/nvsescape.py`.

**Pinned archives:**

- `libsmartconfig.a`: `ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`
- `libnet80211.a`: `ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290`

All disassembly was made with `riscv32-esp-elf-objdump -dr --no-show-raw-insn` from members this
reviewer extracted (`reviewer/all/<archive>/`, `reviewer/dis/`).

## Verdict

- 26 of 29 sites approved. They are listed in `approved-sites.txt`.
- 3 sites rejected: `sc_recv_completed` 0x228 and 0x3ae, and `TOUCH_Deal_with` 0x1388. They are
  listed in `rejected-sites.txt`.
- **(A) holds.** `chm_get_band_from_chan` always returns 1.
- **(B) is false as stated.** The band-mode word can also be **0**. No writer of 2 or 3 was found.

The approved `sc_recv_completed` and `TOUCH_Deal_with` sites need the word to be exactly 3. They are
approved on the corrected basis that the word is in {0, 1}.

## (A) chm_get_band_from_chan

- In `wl_chm.o`, `.text.chm_get_band_from_chan` is just `li a0,1` / `ret`.
- It is the only definition among all 19 `*c3*` archives under `components/`.
- It is absent from every `esp32c3.rom*.ld` script, including eco3 and eco7.
- It is absent from the rev3 and rev101 ROM ELF symbols.
- `esp_wifi` has no `--wrap` or `defsym` for it.
- `libsmartconfig` calls it directly through `R_RISCV_CALL`.

## (B) writers of s_wifi_nvs+1480..+1483

### Method

`reviewer/tools/nvsscan.py` is a per-function CFG fixpoint over the objdump text. It tracks
pointers into `s_wifi_nvs` from these sources:

- `g_wifi_nvs`, including `.LANCHOR5` inside `ieee80211_nvs.o`;
- `s_wifi_nvs`, including `.LANCHOR6`;
- the return value of `wifi_nvs_get`;
- the 11 interior-pointer getters it discovered itself through `RETURNS-NVS`: sta and ap ssid,
  password, PMK, the indexed PMK, SAE id, country and owe data.

It follows `addi`, `add`, `mv`, stack spills and switch-table `jr`.

It flags:

- stores that overlap 1480..1483;
- stores with an unknown offset;
- `mem*` and `str*` calls with an nvs destination: unknown length, or a range that covers the word;
- unbounded `sprintf` and `strcpy`;
- escapes of the pointer to memory, and calls that pass it as an argument;
- writes to the pointer variable itself;
- every `wifi_nvs_set` key.

Table-driven writers store through the item pointer at +48. That covers `wifi_nvs_set` and
`wifi_nvs_load`, and was checked from the descriptor table. All 91 `wifi_nvs_cfg_item_init` calls
were parsed into `reviewer/items.txt`. Only key 62 (`band_mode`, u8, min 1, max 1, default 1,
ptr +1480) reaches the word. The next closest item is key 60, which ends at +1477.

`reviewer/tools/loadclamp.py` checks that every raw NVS-scalar store in `wifi_nvs_load` passes the
min and max checks, or is overwritten by the default, before the loop latch.

### Findings

All 109 members of the 7 Wi-Fi archives were scanned. The results are in
`reviewer/scan-all.tsv` and `scan-all-verbose.tsv`.

| Writer | Value written to the word |
|---|---|
| `wifi_nvs_cfg_init` `memset(s_wifi_nvs, 0, 1484)` | 0, at init only. `wifi_nvs_load` runs next in the same task. |
| `wifi_nvs_load` for key 62 | Raw byte at 0x106, then clamped at 0x10c and 0x114 to default 1. `loadclamp` reports 0 unclamped paths. NVS disabled or restore gives the default. |
| `wifi_set_band_mode_process` at 0x56 and 0x84, plus `wifi_nvs_set(62)` | The only `wifi_nvs_set(62)` callers. Every `wifi_nvs_set` site has a constant key. `esp_wifi_set_band_mode` admits only mode 1: 0 fails `mode-1 <= 2`, and 2 and 3 fail `andi 2`. |
| (redacted) | **0** on a further libnet80211 path, missed by the proof (see coordinator for the 0 path). |

_The path to 0, and the trigger conditions, are held privately (see coordinator for the 0 path)._

The other index-based writers never cover the word.

Other flags, all bounded and clear of the word:

| Writer | Range written |
|---|---|
| `scan_parse_beacon` and `cnx_owe_resync_data` memcpy | owe+4 or owe+40, length clamped to 32 |
| `hexstr2bin` and pbkdf2 | AP PMK, +1300..+1331 |
| `sprintf` default SSID | +876..+886 |

Call arguments were triaged by scanning each callee with the pointer seeded (`--entry`). They
only read.

ROM can reach the struct only through its address:

- No ROM `.ld` slot names `g_wifi_nvs` or `s_wifi_nvs`.
- The only data relocation is `.data.g_wifi_nvs -> s_wifi_nvs`.
- The only pointer store is `net80211_data_ptr_init` 0x1a.
- The only ROM-bound callees that receive it are `memcmp`, `strlen`, `strncmp`, `memcpy` and
  `memset`. These are length-checked.
- The 12 non-Wi-Fi C3 archives reference none of these symbols.

### Transient (noted, not a basis)

`wifi_nvs_load` briefly holds the raw NVS byte, for example 3, at +1480 before clamping it. This
runs in `wifi_init_process` on the Wi-Fi task, during init. No smartconfig callback can interleave
with it there.

## Controls

**Mutant stores.** All were flagged:

- `controls/mutA_lr_info_store1480.o` is the retail `ieee80211_nvs.o` with
  `wifi_nvs_validate_lr_info` 0x26 binary-patched from `sb zero,1(a5)` to `sb zero,1480(a5)`.
  It is flagged `HIT nvs+1480`.
- `controls/mutC.S` / `mutC.o` covers six idioms, each flagged:
  - `addi` +1476 then `sw` 4: HIT
  - a `wifi_nvs_get` result spilled to the stack, then `sb` 1483: HIT
  - `li`/`add` index store at +1481: HIT
  - `memset(+1400, 3, 100)`: BULK-HIT
  - `wifi_nvs_set(62, 3)`: NVS-SET key 62
  - direct `sw` to `s_wifi_nvs+0x5c8`: HIT
- The negative neighbours at +1476 (width 4) and +1484 (width 1) are not flagged.

**Removed range check.**

- `controls/mutB_load_no_min_check.o` nops `blt` at `wifi_nvs_load` 0x10c. `loadclamp` reports it
  UNCLAMPED, with only the max check on the path.
- `controls/mutB2_load_no_range_check.o` nops both checks. It is reported UNCLAMPED with no checks.
- The retail object gives 0 unclamped paths out of 3 raw stores.

**Real writers found.**

- The true writer `wifi_set_band_mode_process` 0x56 and 0x84 (`HIT`).
- `wifi_nvs_cfg_init` memset 1484 (`BULK-HIT`).
- The real neighbouring direct stores, the closest at +1349 (`wifi_softap_set_config` 0x2de).
- The table neighbour key 60, +1369..+1476.
- The writer that zeroes the word (`BULK-UNK`), which is the finding above (see coordinator for the 0 path).

**The author's tool against the controls.**

- On retail, `nvsbulk.py` reports only `cnx_auth_done` +147.
- It misses 9 of the 10 bulk writes into `s_wifi_nvs`, including the `cfg_init` memset over the
  whole struct and the one that matters. The causes:
  - it has no `.LANCHOR5` alias;
  - it does not track the `wifi_nvs_get` return value or `add`-scaled indexes;
  - its register state is linear and never cleared at calls.
- On `mutC` it catches only `mut_memset`.

## Disagreements with the proof

1. **§2 is wrong.** It says `wifi_set_band_mode_process` holds "the only instructions in the archive
   that store at +1480..+1483". The basis is an immediate-offset grep plus a bulk scan, and both
   miss computed-address writers. A further writer zeroes the word (see coordinator for the 0 path).
2. **§2 item 4.** The bulk-write scan the author flagged as approximate is materially incomplete.
   It finds 1 of 10 bulk writers into `s_wifi_nvs`, and misses the one that matters.
3. **§3, `TOUCH_Deal_with`: the target is misnamed.** The proof says 0x1388's target block is
   0x13b6..0x13ee. In fact 0x1388 branches to `.L432` at 0xffa. The 0x13b6..0x13ee block is
   `.L447`, which is reached only from 0x10f2 and 0x10f6, that is, behind 0x10e0's fall-through.
   The "not reached" verdicts for those sites still hold, through 0x10e0.
4. **§3, `sc_recv_completed` 0x228 and `TOUCH_Deal_with` 0x1388.** Both depend on the word being 1
   or 2, so mode 0 flips them. The "a4 = 0" step holds only for mode 1.
5. **Minor.** The proof counts 17 pinned archives. This review checked all 19 C3 archives in the
   tree for definitions and references; the result is the same.

## Suggested restatement

Replace the claim that the word is exactly 1 with this: **the word is in {0, 1} on the C3** (see coordinator for the 0 path).

Under that statement, `sc_recv_completed` 0x3ae can be re-proposed as **never falls through**,
since the word is never 3.

0x228 and 0x1388 are feasible: held (private); see coordinator. No tracked case may exercise them.

_Redacted for the public tree, on coordinator instruction: the mechanism behind the 0 value, its
trigger conditions, a workload to reach the held arms, and a related retail write, which are held
privately._
