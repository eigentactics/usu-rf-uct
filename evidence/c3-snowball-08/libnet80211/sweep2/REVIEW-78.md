<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 78: n80-sweep2 (claude/n80-sweep2 3691679e)

Reviewer: independent review 78, 2026-12-22. Read-only on the repo. Work was done in the reviewer's own directory (not committed).
Inputs: libnet80211.a sha256 `ce1d11b7…6791290`. All 17 pinned archives pass `sha256sum -c` against
`sdk/c3-radio-archives.sha256`. ESP-IDF v6.1.1 (`git describe`). ROM ELFs
`esp-rom-elfs/20260528/esp32c3_{rev0,rev3,rev101}_rom.elf`. Rules read: README, c3-reach
COORDINATOR-NOTES through 2026-12-22 09:04, including [P-abort-PMP] (review 70,
`audit-a1222/libespnow/PROOF-P-abort-pmp-null.md`), the open-ROM method (review 56, approved in
PROOF-ht-open-rom), the documented-precondition rulings (12-18, 12-19, A-1222, review 74, review 76)
and the lifecycle rulings (a1222-n80, review 71).

## Summary

| Item | Verdict |
|---|---|
| 1. PROOF-sweep2-pmp-guarded-args (cnx_node_leave 0xe, ieee80211_setup_phy_mode 0xa, ieee80211_parse_htcap 0xc, ieee80211_ampdu_reorder 0x1c) | **APPROVED**, with one text fix (wrong member name) and one suggested control |
| 2. PROOF-sweep2-encap-esfbuf-open-rom (ieee80211_encap_esfbuf 0x36) | **APPROVED** |
| 3. cnx_update_bss_more 0x54: is the STA-vap teardown while mesh is started out of domain? | **In domain, so it needs a witness case or a different proof.** ESP-IDF forbids Wi-Fi API calls between esp_mesh_start and esp_mesh_stop only while self-organized networking is enabled. The same page explicitly allows them after `esp_mesh_set_self_organized(0, 0)`. |

## 1. PROOF-sweep2-pmp-guarded-args

### 1a. Is the rule sound, and does guardnn_pmp.py implement it?

The rule says: after `OP x, c(r)` with 0 <= c < 2048 and r not `sp`, r is non-NULL. I re-derived it
from review 70's citation:
- With r = 0 the data address is c, which is below 0x20000000. TOR entry 0, locked with no
  permissions, covers [0, 0x20000000). No other entry covers that range, so the C3's "match any
  enabled entry" non-conformance cannot apply.
- The load or store raises a precise access fault (cause 5 or 7), the instruction does not
  complete, and the panic handler ends the execution.
- So every execution that continues past the instruction has r != 0.
- Review 70's obligations hold here. Obligation 1 (no wrap) holds because negative offsets and the
  `sp`/`zero` bases are refused. Obligation 2 holds because these are ordinary flash and IRAM
  libnet80211 loads and stores on the application CPU, on Wi-Fi-task paths that start long after
  `system_early_init`. Obligation 3 is not needed, because no counted arm here is a fault outcome:
  the callee's NULL arm comes after the caller's faulting access.

I checked the implementation (`guardnn_pmp.py`, 66 lines, which imports guardnn unmodified):
- `deref_base` accepts only `lb/lh/lw/lbu/lhu/sb/sh/sw`, plus `flw/fld/fsw/fsd`, which do not exist
  on the C3 and are harmless. The operand must be `c(r)` with 0 <= c < 2048, and `sp` and `zero` are
  excluded. Atomics, `jalr` and `addi` are not matched, so they are left to guardnn's own rules.
- The fact is added after guardnn's own transfer. If the instruction's destination is r itself
  (`lw a0,8(a0)`), nothing is added.
- Copies are taken from the post-instruction pair set `eq2`. This matters: if a load overwrites a
  copy of r, that copy's pair has already been dropped, so the copy is not marked.
- Domination and "every path" come from guardnn's edge-sensitive forward must-analysis. Joins
  intersect, non-entry nodes start at TOP, and a call clobbers ra/t*/a*. A dereference on only one
  path, or inside a loop that can run zero times, does not survive the join. My `r78_loop0` below
  confirms the loop case.

**Controls.** `controls/run.sh` passes: 9 new controls and 14 original guardnn ones. I also added my
own controls and two mutations of the tool (`tools/r78.S` in the reviewer's directory, with mutated copies
in `ctl/`):

| My control | Real tool | Mutation A (copies taken from the pre-instruction pairs) | Mutation B (marks the stored value instead of the base) |
|---|---|---|---|
| `r78_copyload`: `mv s1,a0; lw a0,0(s1); call` (expect NOT-NN) | NOT-NN | **NN (unsound)** | NOT-NN |
| `r78_storeval`: `sw a0,0(a1); call` (expect NOT-NN) | NOT-NN | NOT-NN | **NN (unsound)** |
| `r78_loop0`: dereference in a loop that can run zero times (expect NOT-NN) | NOT-NN | NOT-NN | NOT-NN |
| `r78_copyderef`: `mv s1,a0; lhu a5,2046(s1); call` (expect NN) | NN | NN | NN |

- The author's controls catch mutation B (`p_store` turns NOT-NN and `n_spbase` turns NN).
- **The author's controls do not catch mutation A.** All 23 controls keep their expected verdicts.
  The shipped tool is correct, so this is not a defect. Suggestion: add `r78_copyload`, a
  copy-then-self-overwrite case, to `ctl_pmp.S`.

### 1b. Caller census, re-derived independently

I unpacked all 17 archives (no duplicate member names) and ran `readelf -rW` on every member. I
searched for relocations naming each body, its section symbol, or any `.L` label inside the body's
section from another section:

| Body | Defining member / section (my scan) | References |
|---|---|---|
| cnx_node_leave | wl_cnx.o `.text.cnx_node_leave` (WEAK) | 14 `R_RISCV_CALL` (the proof's 13 plus the held caller); no others |
| ieee80211_setup_phy_mode | **ieee80211_input.o** `.text.ieee80211_setup_phy_mode` | 3 calls (hostap_recv_mgmt +0x1006, sta_recv_assoc +0x564, cnx_update_bss_more +0x36c) |
| ieee80211_parse_htcap | ieee80211_ht.o `.text.ieee80211_parse_htcap` | 2 calls |
| ieee80211_ampdu_reorder | ieee80211_ht.o `.wifirxiram.46` | 2 calls; HI20/LO12 at net80211_funcs_init +0x140/+0x144 |

- There are no section-symbol references and no cross-section label references, so there is no `MID`
  entry.
- `pmp-guarded-args.sh` reproduces `pmp-guarded-args.txt` byte for byte.
- ESP-IDF matches the proof:
  - `grep -rlw` hits only `wifi_init.c:658`, inside `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT`
    (606–702; Kconfig default y), and ROM scripts.
  - In the C3 scripts, only `/*ieee80211_ampdu_reorder = 0x40001854;*/` (commented out).

**Text fix:** the proof's site table gives the member of `ieee80211_setup_phy_mode` as
`ieee80211_phy.o`. It is `ieee80211_input.o`, which is also what the ledger says. The reasoning is
unaffected.

### 1c. The rule-dependent calls, checked by hand

I give short instruction references only.
- **ap_sa_query_timeout_process +0xb2.**
  - `s0` is set once, from the entry `a0`, at +0x8.
  - From the branch target +0x34 the path to the call is straight-line apart from calls. It includes
    `lw a4,768(s0)` at +0x54 and `sw zero,768(s0)` at +0x74, and `mv a0,s0` at +0xb0.
  - The only branch on the way (+0x9e, on `s1`) leads to the call or past it.
- **cnx_update_bss_more +0x36c.** The only definition of `s0` is `mv s0,a0` at +0x1e. `s0` is
  dereferenced from +0x86 onward, and at +0x348 as the proof says.
- **ieee80211_ht_updatehtcap +0x1e.** `lw s1,0(a0)` at +0xa, then `mv s0,a0` and `mv a0,s0` at +0x1c.
  Straight-line code.
- **sta_input +0x510.**
  - `s0` is either the entry `a1` (+0xe), which is dereferenced at +0x8e and +0x9a, or a call result
    (+0x118 and +0x162), which is NULL-tested on the spot.
  - `s0` survives the calls because it is callee-saved. guardnn_pmp says NN; plain guardnn says
    NOT-NN, because it lacks the dereference fact for the entry-`a1` path.
- **hostap_input +0x5de.** `s0` is the entry `a1` (+0x38), dereferenced at +0x5e and +0x76.

### 1d. Slot 92 (ieee80211_ampdu_reorder), checked without review 56's tools

- **Slot.** `net80211_funcs_init` allocates the table (`calloc`-style call through
  `g_osi_funcs_p`+352, at +0x38) and stores it to `net80211_funcs` at +0x3e. `a0` keeps that table
  until +0x1a6. The body's address is stored at `sw a5,92(a0)` (+0x148). The encap_esfbuf address
  is stored at `sw a5,52(a0)` (+0xee).
- **ROM.** I wrote my own CFG may-analysis (`tools/romslot78b.py`):
  - Facts: lui 0x3fce0 and −1940 address formation, and table pointer + k.
  - Union at joins, kill on redefinition, calls clobber ra/t*/a*, stack slots tracked, and an
    indirect `jr` leads to every instruction of the function.
  - Slot-92 reads: exactly one per revision, all in ROM `sta_input` (rev0 0x4004479c, rev3
    0x40044fca, rev101 0x40046e7a).
  - No table pointer is stored to memory.
  - The only remaining escapes are table pointers left in a2, a3 or a4 at indirect calls through
    table slots 28/36/40/68/72/92/112/128/140/144/148 (and `a5` at a `memcmp`). None of the flash
    functions in those slots reads offset 52 or 92 through a2..a4.
- **Flash.** I rewrote the `objdump -dr` output so that `net80211_funcs` relocations look like ROM
  address formation (`tools/flashprep78.py`, 41 sites). Slots 52 and 92 are never read.
  - Positive control: the same run over slots 0..216 finds exactly {132, 192, 196, 200, 204, 208,
    212}, the set review 56 and the proof cite.
- **Reachability of ROM sta_input** (`tools/romref78.py`; own code). In each revision the only
  reference to the body is the jump from `__call_sta_input` (0x40001870). Nothing else references
  the body or the stub:
  - no `lui` that could form an address near it;
  - no 32-bit word at any 2-byte alignment in any allocated PROGBITS section.
- **The `rom_sta_input` alias.** `esp32c3.rom.ld:897` defines `rom_sta_input = 0x40001870` (the
  stub). No archive member and no ESP-IDF source names `rom_sta_input`, and
  `esp32c3.rom.eco3.ld:13` comments out `sta_input = rom_sta_input`. So review 56 F2 stands.

**Item 1: approved.** All four sites are infeasible on every in-domain execution:
`cnx_node_leave` 0xe, `ieee80211_setup_phy_mode` 0xa, `ieee80211_parse_htcap` 0xc and
`ieee80211_ampdu_reorder` 0x1c.
- `ieee80211_ampdu_reorder`'s other one-way site, 0x18, is approved (review 56). census.json lists
  no other site, so the body can go strong through ledger_sync.
- The other three bodies keep the sites the proof lists.

## 2. PROOF-sweep2-encap-esfbuf-open-rom

- **Site.** At +0x1a `s2` gets the entry `a0`. Between +0x1a and +0x36 only `s0`, `s3` and `s6` are
  written, apart from branches on `a2`. +0x36 is `beqz s2` (the NULL arm goes to `wifi_log` and the
  hang), and +0x3a loads through `s2`.
- **Every reference.** My readelf scan finds:
  - 2 calls: `.wifi0iram.8`(ieee80211_output_process) +0x234 and
    ieee80211_encap_keep_alive_data +0xea;
  - HI20/LO12 address formation at net80211_funcs_init +0xe6/+0xea, stored at slot 52 (+0xee);
  - nothing referencing `.wifi0iram.20` or its labels from elsewhere.
- `callers.py` gives NN for both calls, with and without `GUARDNN_NO_PLUS`. The hand check agrees:
  - In output_process, `a0` is `s0` at +0x232.
  - In keep_alive, `a0` is `s0` at +0xe4, on the path past `bnez s0` (+0x2a).
- **Slot 52, read with my own tools:**
  - Flash: no reads.
  - ROM: exactly one read per revision, in ROM `ieee80211_output_process`, at rev0 0x400439c6,
    rev3 0x40044162 and rev101 0x40046338. These are the proof's addresses.
- **ROM ieee80211_output_process cannot run.** `romref78.py` checks the body (rev0
  0x4004385a..0x40043a9e, rev3 0x40043ff2..0x40044264, rev101 0x4004614a..0x4004639a) and the stub
  0x40001868:
  - In every revision the only reference is the stub's own `j`.
  - There are 0 near-`lui` formations, 0 data words, and 0 references to the stub.
  - `esp32c3.rom.ld:895` and `:892` and `esp32c3.rom.eco7.ld:38` are commented out. No other C3
    script, IDF source or archive member names the stub address, the body addresses or
    `rom_ieee80211_output_process`.
  - The only undefined reference (`ieee80211_api.o`) binds to the flash definition in
    `ieee80211_output.o`.
- **No [P-abort-PMP] or UB window is used.** The claim is register-only.

**Item 2: approved.** Site 0x36 is infeasible. The body keeps 0x3e (node debt).

## 3. Domain question for cnx_update_bss_more 0x54 (g_ic+16 NULL while g_ic+116 is set)

**When g_ic+116 is set.** `wifi_mesh_ie_init_progress` (the ieee80211_mesh_quick_init caller) is
posted only by `esp_wifi_vnd_mesh_init` ← `esp_mesh_ie_init` ← `esp_mesh_start`. The deinit is
posted only by `esp_wifi_vnd_mesh_deinit` ← `esp_mesh_stop`. Both go through `ieee80211_ioctl`. So
"+116 set" means mesh is started.

**When g_ic+16 is cleared** (PROOF-mbn-gic16 census, review 68). Only `wifi_destroy_sta`, under
`wifi_set_mode_process`, `wifi_start_process` and `wifi_stop_process`. The public routes are
`esp_wifi_set_mode` (to AP or NULL), `esp_wifi_stop` and `esp_wifi_restore` (which calls
`esp_wifi_stop`).

**What ESP-IDF v6.1.1 documents:**
- `components/esp_wifi/include/esp_mesh.h`:
  - Nothing restricts Wi-Fi API use. `esp_mesh_init` has "@attention This API shall be called after
    Wi-Fi is started." `esp_mesh_start` has "shall be called after mesh initialization and
    configuration."
  - `esp_mesh_set_self_organized`'s @attention says "used to dynamically modify whether to enable
    the self organizing". Under review 74 that is a use, not a precondition.
- `components/esp_wifi/include/esp_wifi.h`: `esp_wifi_set_mode` (l.424–438) and `esp_wifi_stop`
  (l.469–480) say nothing about mesh.
- `docs/en/api-reference/network/esp-wifi-mesh.rst`:
  - l.62 (warning): "When using ESP-WIFI-MESH **under self-organized mode**, users must ensure that
    no calls to Wi-Fi API are made … users should not call Wi-Fi APIs after `esp_mesh_start` is
    called, and before `esp_mesh_stop` is called."
  - l.201: "the application layer should not make any calls to Wi-Fi APIs **whilst self-organized
    networking is enabled**".
  - l.262–267 ("Calling Wi-Fi API"): "There can be instances in which an application may want to
    directly call Wi-Fi API whilst using ESP-WIFI-MESH … **self-organized networking must be disabled
    before the application calls any Wi-Fi APIs** … application calls to Wi-Fi APIs should be placed
    in between calls of `esp_mesh_set_self_organized` which disable and enable self-organized
    networking."
- `docs/en/api-guides/esp-wifi-mesh.rst`: no restriction on Wi-Fi APIs.
- `examples/mesh/manual_networking`: on MESH_EVENT_STARTED it calls
  `esp_mesh_set_self_organized(0, 0)` and then Wi-Fi scan APIs while mesh is running.

So the documented precondition is conditional. Wi-Fi API calls are out of domain between
`esp_mesh_start` and `esp_mesh_stop` only while self-organized networking is enabled. With
self-organized disabled, the documentation explicitly allows "any Wi-Fi APIs", and nothing excludes
`esp_wifi_set_mode(WIFI_MODE_AP or NULL)`, `esp_wifi_stop` or `esp_wifi_restore`. Under the 12-19
ruling ("only explicitly documented preconditions exclude") and review 74, such calls are in domain.

**Does the mesh code itself do it?** Every `esp_wifi_set_mode` call in libmesh (mesh_set_type
×2, mesh_look_for_network, mesh_nwk_process_look_for_network, mesh_nwk_process_allow_switch,
esp_mesh_init, esp_mesh_set_config ×2, mesh_set_parent ×2, mesh_process_parent_organized) passes a
constant `a0` of 1 (STA) or 3 (APSTA), never 2 (AP) or 0 (NULL). No archive calls `esp_wifi_start`.
`esp_wifi_stop` is called only from `esp_wifi_restore` (libnet80211). So libmesh never asks to
remove the STA interface.
- I did not check whether `wifi_set_mode_process` destroys and recreates the STA vap on a 1↔3
  switch.
- If it does, the gap lies inside a single IPC handler on ppTask. By PROOF-mbn-gic16's roots, the
  receive dispatch that reaches cnx_update_bss_more (sta_input → sta_recv_mgmt → scan_parse_beacon)
  also runs on ppTask, so it cannot run inside that gap.

**Recommendation: in domain. Write a witness case, or a proof that does not rest on a usage
precondition.**
- A documented-precondition proof can cover only the self-organized-enabled sub-case (cite
  esp-wifi-mesh.rst l.62 and l.201).
- The self-organized-disabled sub-case needs a case. The construction would be: mesh started;
  `esp_mesh_set_self_organized(0, 0)`; `esp_wifi_set_mode(WIFI_MODE_AP)`; then a beacon parsed by
  `scan_parse_beacon`.
  - Its two `cnx_update_bss_more` calls (+0xbb4, +0xd6c) come on the per-BSS update path, not only
    while connected.
  - `esp_wifi_scan_start` documents no mode restriction.
  - The case needs to show that `sta_input` / `sta_recv_mgmt` still runs for that frame with the
    STA vap gone. That is not shown here.
- If it cannot (if STA receive needs the STA vap), the alternative is a reachability proof over
  that gate, not a domain exclusion.

## Reproduction (reviewer's tools, in the reviewer's directory, not committed)

- `romslot78b.py DIS 52,92`: CFG may-analysis of net80211_funcs slot reads (ROM listings from
  `riscv32-esp-elf-objdump -d`). `romslot78.py` is the first linear over-approximation; I replaced
  it because it reports too many false positives.
- `flashprep78.py`: turns `objdump -dr` of members into ROM-style address formation for
  romslot78b.py.
- `romref78.py ROM.elf ROM.dis NAME`: references to a ROM body and its `__call_` stub (code,
  near-`lui`, raw words).
- `r78.S`: four controls. `ctl/pmp_mutA.py` and `ctl/pmp_mutB.py` are the two tool mutations.
