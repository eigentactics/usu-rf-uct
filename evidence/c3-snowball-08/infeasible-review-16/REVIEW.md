<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# infeasible-review-16: ten libmesh argument-chain sites and argaddr_verify v3

Reviewer-16, 2026-12-18. Independent of the author: verdicts were written to
`reviewer/verdicts-before-proofs.txt` before `proofs/` was opened. I used only my own tools.
I did not use the review-07 or review-08 tools.

Archive: `libmesh.a`, sha256 `5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70`.
Search set:
- all 17 ESP32-C3 archives under `~/esp/esp-idf/components`, which match v3's 17 pinned sha256 values
  one for one;
- the three C3 ROM ELFs in `~/.espressif/tools/esp-rom-elfs/20260528/`;
- a text grep of `components/` and `examples/` for sources, headers and linker scripts. It found no
  mention of any of the ten names. Known positive: `esp_mesh_set_config` is found in `esp_mesh.h`.

## Result

**All 10 sites are approved.** Rejected: none. There are no verdict disagreements with the author.
One condition applies, to site 3 only (G below).

| # | site | tested | callers (all direct, none address-taken) | argument at every call | verdict |
|---|---|---|---|---|---|
| 1 | esp_mesh_send_rtable_request +0x8 `bnez a0` | entry a0 | esp_mesh_nwk_redundant_route +0xcc | `lw 44(sp)`; the only reaching store is +0x7e with a1 = a0+10. That a0 is bnez-guarded at +0xc and is sp+432 at its single caller mesh_nwk_task_main +0x22b8 | APPROVE (rule, via chain) |
| 2 | mesh_malloc_rmv_announcement +0x2a `beqz a0` | entry a0, untouched on both paths | mesh_pack_rmv_announcement +0x26 | bnez-tested a1, or sp+30 | APPROVE (guard) |
| 3 | esp_mesh_get_optlen +0x0 `bnez a0` | entry a0 | mesh_process_mcast_cover_node +0x16a | s3+14; s3 = `lw 0(a0)` at +0xde, tested `bnez s3` at +0xe2 | APPROVE (guard+14, caveat G) |
| 4 | esp_mesh_create_mbox +0xa `bnez a0` | entry a0 | 11 calls: esp_mesh_start ×3, esp_mesh_nwk_task_init, esp_mesh_tx_task_init ×5, esp_mesh_send_block_init, esp_mesh_rx_task_init | local `.bss` anchors (`.LANCHOR1/2/3/4/6/10/33/64`, `.LANCHOR4+24`); loop `.LANCHOR0+12k` for k in 0..13 except 9, so c ≤ 156 | APPROVE (rule) |
| 5 | esp_mesh_free_mbox +0x8 `bnez a0` | entry a0 | 11 calls: esp_mesh_stop ×3, mesh_nwk_task_deinit, mesh_tx_task_deinit ×5, mesh_send_block_deinit, mesh_rx_task_deinit | anchors; loops `.LANCHOR0+12k` (k = 0..13), `.LANCHOR0+144/+156`, `.LANCHOR4+0/+24` | APPROVE (rule) |
| 6 | ieee80211_vnd_mesh_quick_get +0xe `beqz a0` | entry a0 | libnet80211 wifi_mesh_ie_get_progress +0xa (tail call, `auipc t1; jr t1`) | `lw 12(a0)`, tested `beqz a0` at +0x6 | APPROVE (guard, c = 0) |
| 7 | mesh_set_ie_crypto_config +0x0 `beqz a0` | entry a0 | libnet80211 wifi_mesh_ie_crypto_funcs_set_progress +0x1e, wifi_mesh_ie_crypto_key_set_progress +0x36 | sp+12 at both | APPROVE (rule) |
| 8 | mesh_find_root_competitor +0x1a `bnez a4` | entry a4 | mesh_vote_root_candidate +0x142, +0x45a; esp_mesh_parent_select +0x7d0 | sp+210, sp+210, sp+250 | APPROVE (rule) |
| 9 | mesh_select_parent_try_rssi +0x42 `beqz a3` | entry a3 | mesh_select_parent +0x108 | sp+24 | APPROVE (rule) |
| 10 | mesh_select_set_ignore +0x2e `beqz a2` | entry a2 | mesh_select_parent +0x76 | sp+28 | APPROVE (rule) |

Caller offsets above are relocation (auipc) offsets. PROOFS.md cites the jalr, 4 bytes later.

### Per-site notes

- **Address-taking (all ten bodies).** `tools/callers.py` checked every relocation over all archives
  and ROM ELFs for:
  - HI20, LO12 or R32 references to the name;
  - references to the `.text.<name>` section symbol;
  - references to any other symbol of that section from outside it;
  - aliases;
  - self-jumps to the entry;
  - weak or duplicate definitions;
  - ROM symbols.

  Every body has exactly one STB_GLOBAL STT_FUNC definition and is reached only by calls or tail calls.
  The same check passes for esp_mesh_nwk_redundant_route, the intermediate parameter of site 1.
- **Site 1 (spill).**
  - The 44(sp) slot of esp_mesh_nwk_redundant_route has stores at +0x7e, +0xfc and +0x17e.
  - Only +0x7e reaches the load at +0xa2. The other two stores lie on paths that end in
    `.L929`/`.L924` and return, with no back edge.
  - No stack address escapes the function: no `addi rX,sp,…`, and sp changes only in the prologue and
    epilogue. So no callee can write the slot.
  - The callee's own guard is redundant: the parameter is sp+432 at its single caller,
    mesh_nwk_task_main. Its `addi a0,sp,432` at +0x22b6 immediately precedes the auipc at +0x22b8.
    No branch, encoded target or jump-table entry targets +0x22b8, and sp changes only at +0x0/+0x224.
    I checked this call by hand because my tool's state set explodes on that 8 KB event loop.
    The site is therefore inside the coordinator rule (stack+432+10), with no guard argument needed.
- **Site 2.** .L287 is entered only from +0x1a. In the callee, a0 is not written before +0x2a on
  either path; `.L277` is entered by fall-through and by the `j` at +0xca.
- **Site 3.** The guarded region is +0x118..+0x16a.
  - .L216 is entered only from +0xe2.
  - .L217, .L218 and .L219 are entered only from inside the region.
  - The function has no `jr`.
  - s3 is written only at +0xde and in the epilogue.
- **Sites 4 and 5 (loops).**
  - Induction bounds are exact: tx_task_init `s3` = 0..13 with `bne s3,14`, and s7 steps with it.
    deinit `bne s1,s3` with s3 = `.LANCHOR0+168`; `bne s0,s3` from +144; `bne s2,s1` with s2 = `.LANCHOR4+48`.
  - tx_task_init's switch table `.L1959` sits in `.rodata.esp_mesh_tx_task_init`. It has 14 R32
    entries, all into the function, and every target reaches `.L1957` (+0x134) before `mv a0,s7`.
  - Every anchor is an STB_LOCAL symbol at offset 0 of a `.bss.*` section in the same member. The
    anchor for each call site is the one in that caller's member: mesh.o, mesh_schedule.o,
    mesh_parent.o or mesh_wifi.o.
- **Sites 6 and 7.** The callers are in libnet80211 and are themselves address-taken (by
  esp_wifi_vnd_mesh_get and esp_mesh_set_ie_crypto_*_internal). That does not matter: the argument is
  established inside each caller, by a guard or by sp+12.
- **Domain.** Every argument is one of:
  - a stack address;
  - a link-time constant;
  - a register value tested and passed without being reloaded.

  The own-frame slot in site 1 has no escaped pointer. So the following cannot change any argument
  between test and call:
  - deinit races;
  - other tasks;
  - allocation failure;
  - peer frame contents;
  - application callbacks.

### G: "guarded + c" (site 3)

The coordinator rule's base cases are stack addresses and defined-symbol addresses. A guarded value
plus c is non-NULL only if the guarded value is not in [2^32−c, 2^32−1].
- Site 3 passes s3+14, where s3 is a loaded pointer that is not dereferenced before the call.
- I accept it on the coordinator's own framing: guarded sites 2, 3 and 6 are in scope. s3 is the
  mesh context's data pointer; peers control the frame contents, not that pointer.
- The rule text should state "guard-tested value + 0 ≤ c < 2048" explicitly, with this assumption.
- Sites 2 and 6 use c = 0, so the assumption does not arise for them. Site 1 no longer needs it (see
  above).

## Method and tools (reviewer/)

- `tools/idx.py`: pyelftools index of every symbol and relocation in the extracted archives and ROM
  ELFs (`idx/`).
- `tools/callers.py`: caller enumeration, described above. Fails closed on anything other than a
  direct call or tail call.
- `tools/nnflow.py`: path-sensitive abstract interpreter over one function, for disassembly from
  `objdump --disassemble=NAME` only.
  - Abstract state: registers plus stack slots (escape-tracked) plus a constant set.
  - Branch targets come from relocations. Assembler-resolved local branches use the encoded target.
  - Jump tables are resolved from `.rodata` R32 entries.
  - It fails closed on: an unresolved `jr`, a jump to a label in another section, state explosion
    (for example an unbounded pointer loop), unpaired HI20/LO12, weak, undefined or absolute symbols,
    and c ≥ 2048.

  Outputs:
  - `out/site-values.txt`: the tested register at each site, which is the entry value on every path;
  - `out/callsite-values.txt`: every argument at all 33 call sites;
  - `out/callers.txt`.
- `tools/patscan.py`, `tools/selftaken.py`: retail scans for the v3 gap patterns.

### Negative controls for my method (`reviewer/controls/`, `out/controls-mine.txt`)

| control | result |
|---|---|
| n1 caller passes 0 | FAIL `('C',0)` |
| n2 loaded pointer | FAIL TOP |
| n3 address-taken callee (HI20/LO12) | callers.py ADDRESS-TAKEN |
| n4 unguarded second entry into guarded region | PARAM(a0) state alongside the guarded one, so not proven |
| n5 HI20/LO12 of different symbols | FAIL |
| n6 weak undefined symbol | FAIL |
| n7 stack spill rewritten through an escaped pointer | FAIL TOP |
| n8 `jr` with no table | FAIL |
| n9 sym+4096 | FAIL c = 4096 |
| n10 unbounded pointer loop | FAIL state explosion |
| n11 jump to a `.L` label in another section | FAIL |
| n12 cross-section `.L` entry into a callee | callers.py FAIL |
| n13 alias taken via data | callers.py FAIL |
| n14 weak definition | callers.py FAIL |
| n15 section-symbol reference | callers.py FAIL |
| p1 (stack/symbol) and p2 (bounded loop gbuf+12k) positives | NONNULL-RULE |

## argaddr_verify.py v3

**Reruns.**
- I rebuilt the controls from `ctl.S` and `x1.S`/`x2.S` with `-mno-relax`. The objects are
  byte-identical to the shipped ones.
- All 18 + 3 controls give the same verdicts as the shipped JSON. Each lands on the check the README
  states; the messages name the intended defect, for example t_neg_d3 "pairs with `lw`" and t_x_sec
  "a0 = 0 via the .L call".
- On the real 17 archives (`--archives`, libmesh first), v3 reproduces `hand-sites-v3.json` and
  `oneway-sites-v3.json`: sites 8–10 are CANDIDATE, and sites 1–7 are rejected at the steps PROOFS.md
  names. Rerun outputs are in `reviewer/v3rerun/`.

**Earlier gap classes, now handled.**
- Undefined weak and strong-undefined symbols (C5).
- Aliases and section symbols at offset 0, and mid-function references (C2).
- Same-named locals in different members, which are keyed by member.
- Cross-section `.L` call at the entry, which resolves to the entry.
- `jr` without a table (unanalysable).
- The objdump alias quirk, handled by retrying aliases and failing if none prints.
- A partial jump table is also caught, incidentally: rd.py seeds every instruction, so unreachable
  code still contributes definitions.

**Remaining soundness gaps.** Each was confirmed with a control in `reviewer/v3gaps/` that v3 wrongly
accepts as CANDIDATE.

1. **Self tail jump** (`j B` / `c.j B` from inside B, R_RISCV_JAL/RVC_JUMP to B's entry). The scan
   skips it as a "self loop via label", and the CFG treats it as an exit, so the re-entry argument is
   never checked. Control t_g1 re-enters with a0 = 0 and gets CANDIDATE.
2. **Body takes its own address.** HI20/LO12/R32 of B from inside `.text.B` hits the `sec == '.text.'+B`
   exemption and is not counted as address-taking. Control t_g5 stores `&t_g5` into a callback slot and
   gets CANDIDATE.
3. **Absolute symbols count as defined** (C5 checks only `ndx != UND`). `&zabs` with `.set zabs,0` gets
   CANDIDATE (t_g2).
4. **Named (non-`.L`) local labels.** A `j label` carrying a relocation to a non-`.L` symbol is
   classified as a tail-call exit, which drops loop back edges. Control t_g4 redefines a0 = 0 on a back
   edge and gets CANDIDATE.
5. **Not checked at all**:
   - callers in ESP-IDF source components, linker scripts (PROVIDE/KEEP/`-u`) and ROM;
   - the site instruction kind (any instruction at the site is accepted, and `reg = opsl[0]`);
   - relative (ADD32/SUB32) jump tables, which only fail closed when no R32 entry exists.

**Gap scan on retail.** `tools/patscan.py` and `tools/selftaken.py` were each first shown to find
their control.
- Over all 17 C3 archives and the ROMs there is none of: self tail jumps, intra-section jumps to
  non-`.L` symbols, R32 `.rodata`→`.text` section-symbol table entries, or HI/LO relocations against
  absolute symbols.
- One function takes its own address: **libnet80211 `wl_cnx.o` cnx_probe_rc** (HI20/LO12 at +0x36/+0x3e).
  v3 would wrongly treat it as not taken.
- So gaps 1–4 do not affect any libmesh result, including the 67 earlier approvals or sites 8–10. They
  would matter if v3 is pointed at libnet80211 or hand-written code.

**Verdict on v3.** It is fit to use as **supporting** evidence for libmesh pointer-argument sites, given
the 17 pinned archives and the retail patterns as they are today. Its CANDIDATEs for sites 8–10 agree
with my independent derivation.

It is **not** fit as sole evidence:
- it does not search IDF sources or linker scripts for callers;
- gaps 1–4 are real, cheap to fix, and should be fixed before any use outside libmesh.

The fixes:
- count a JAL/RVC_JUMP to the own entry as a call site;
- drop the same-section exemption for HI20/LO12/R32 references at offset 0;
- reject `ndx == ABS` in C5;
- treat jumps to non-`.L` symbols inside the same section as intra-function edges;
- assert that the site is a `beqz`/`bnez`.

## Disagreements with the author

None on any verdict. Points of difference:
- Site 1: PROOFS.md argues through the guard and adds the sp+432 chain. I agree, and note that the
  chain alone puts it inside the rule.
- Site 3: I flag the guard+c wrap assumption, which PROOFS.md does not mention.
- PROOFS.md calls v3 "unreviewed". It is now reviewed: four new gaps were found, none of them
  triggered in libmesh.
