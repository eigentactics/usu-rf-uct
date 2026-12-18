<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Independent review: infeasibility of 580 libmesh logging-guard sites (C3 snowball 08)

Reviewer: independent Claude subagent, 2026-12-18. I finished the analysis below and froze my verdicts in
`reviewer/verdicts-before-proofs.tsv` (sha256 `8f28496e...c9e9`, 03:15 PST) before I opened `proofs/` or
`blind/scripts/`. The comparison with the author's work is in the last section.

Pinned archive: `libmesh.a` sha256 `5158635a2a8f8e819f63c054b77d23d5b754752c8c955e4eeed367dec1712c70`. All 17
pinned archives pass `sha256sum -c analysis/c3-radio-archives.sha256`.
Toolchain: `riscv32-esp-elf-objdump` 2.45 (esp-15.2.0_20251204).
Scripts and raw output: `reviewer/` (`scripts/rd.py`, `scripts/storescan.py`, `scripts/pairing.py`,
`classified.tsv`, `allsites.tsv`, `storescan/`, `negctl/`).

## Verdict

| Class | Sites | Verdict |
|---|---|---|
| A: `g_osi_funcs_p == NULL` | 116 | **APPROVED**, with caveat C1 on the domain wording |
| B: `g_osi_funcs_p->_log_write (+332) == NULL` | 464 | **APPROVED** |

Counts: 580 approved, 0 rejected, 0 unsure.
- `approved-sites.txt`: all 580, one `body site` per line.
- `rejected-sites.txt`: empty, apart from a pointer to C1.
- `reviewer/classA-sites.txt`: the 116 sites that C1 touches, in case the caller reads the domain strictly.

The batch covers 580 sites in **172** bodies, not 235. The 235 is the number of bodies in the author's
`classes-all.json`, which also holds the 263 "other" sites.

## 1. Site classification (independent)

Method (`reviewer/scripts/rd.py`):
- Each body is disassembled with `objdump -dr --disassemble=NAME` from its member. For all 172 bodies, the
  last instruction ends exactly at the section size, so nothing was cut off.
- The CFG uses branch targets (checked against their `R_RISCV_BRANCH`/`RVC_BRANCH` label relocations), `j`,
  `ret`, and tail calls (`auipc t1` with `R_RISCV_CALL` followed by `jr t1`).
- **Jump tables.** Five batch bodies contain jump tables: `mesh_nwk_task_main` (88 sites), `esp_mesh_nvs_operate`
  (13), `esp_mesh_send` (3), `mesh_nwk_io_process` (2) and `mesh_parse_option` (2). Their indirect `jr`
  gets an edge to every `.L` label that any `R_RISCV_32` in the member names inside that body's section, which
  over-approximates the table. Every jump-table entry in libmesh points at a `.L` label; none uses a
  section-plus-offset form.
- `mesh_ps_control_timeout_process` has an indirect `jr a5` and no table. It is an indirect tail call to
  `_log_write` after the epilogue, so it is treated as an exit.
- Reaching definitions are computed for every register over all paths. A call defines `ra`, `t0`-`t6` and
  `a0`-`a7`. A path that reaches the entry without a definition counts as a definition named `ENTRY`.
- **Class A:** every reaching definition, after following `mv` chains, is `lw R,0(X)` with exactly
  `R_RISCV_LO12_I g_osi_funcs_p` and no addend. Every reaching definition of X must be `lui X` with
  `R_RISCV_HI20 g_osi_funcs_p`.
- **Class B:** every reaching definition, after following `mv` chains, is `lw R,332(P)`, and P is necessarily
  class A.

Results:
- All 580 offsets hold a whole-word zero test. The test text matches `sites-neutral.json` at every site.
- 116 sites are A and 464 are B. None is mixed or "other".
- **Test sense.** For 565 sites (`beqz`), the NULL arm is the taken branch. For the other 15 (`bnez`: 10 A, 5
  B), the NULL arm is the fall-through. The per-site sense is in `verdicts-before-proofs.tsv`.
- **No path merges a non-adapter value.** Over all 4,269 zero tests in all libmesh bodies, no site has a
  reaching set that mixes an A/B definition with anything else. Merge points and tail-merged blocks are
  therefore clean.
- **Completeness.** libmesh has 1,376 A/B NULL tests in total, and the batch of 580 is a subset of them. Every
  listed site is A/B, and every A/B one-way site in the author's `classes-all.json` is in the batch.
- **Negative controls** (`negctl/neg.S`, assembled and run through the same script). Each one is classified
  correctly:
  - a merge of `g_osi_funcs_p` with another global gives `A|LW:other_p`, which is OTHER;
  - a +332 load from another pointer gives `B?base=LW:other_p`, which is OTHER;
  - a `g_osi_funcs_p` value in `a5` across a call gives `CALL`, which is OTHER;
  - a load that is redefined in a loop gives `A|LW@c:0`, which is OTHER;
  - a callee-saved base copied with `mv` after a call, then `bnez`, gives B with a fall-through NULL arm.
- **psABI reliance, quantified.** I re-ran the analysis with calls also clobbering `s0`-`s11`
  (`classified-nopsabi.tsv`).
  - 225 sites then change class. In every one of them, the only value that crosses a call is the `lui`
    HI20 *address constant*, kept in an s-register.
  - At no site does a loaded `g_osi_funcs_p` value, or a loaded +332 value, cross a call before its test.
  - So the standard callee-saved assumption is needed, but only for a constant.
- **The uncovered arm is the NULL arm**, at least for A (`scripts/pairing.py`). Every one of the 116 A sites has
  a B site in the batch whose +332 base comes from the same `g_osi_funcs_p` load. Because that B site is one-way,
  it was reached, so the A site's non-NULL arm was observed.
  - For B, I rely on `mesh_filter.py`: it refuses any case diff inside the adapter-table range
    (`osi..osi+0x200`). The fixture's slot 332 therefore cannot have been cleared within the pool.
  - The packet does not include the per-site receipts that name the observed arm (see D5).

## 2. `g_osi_funcs_p` is non-NULL in the domain (re-verified for libmesh)

**Where it lives and its initial value.**
- It sits at `0x3fcdf954` (`esp32c3.rom.ld:828`) and is not defined in any archive.
- For the ROM-side facts (the bss clear at reset, heap exclusion, bootloader bounds), I rely on review-02's
  section 2 and did not repeat it.
- I did re-check ROM stores in the rev0, rev3 and rev101 ELFs. There are 87, 87 and 88 `lw ...,-1708(...)`
  accesses respectively, and 0 stores or other instruction forms at `-1708`.

**Relocations in all 17 archives** (`storescan/relocs-g_osi_funcs_p.txt`):
- Only libcore, libespnow, libmesh, libnet80211, libpp, libsmartconfig and libwapi name the symbol.
- **libmesh has 672 `HI20` and 1,112 `LO12_I`, all with addend 0.** Every `LO12_I` user is a `lw`.
- No archive has `LO12_S`, except the one in libnet80211 `ieee80211_api.o .text.wifi_osi_funcs_register+0x60`.
- No reference comes from a non-text section, and there is no `R_RISCV_32`.

**Store-through scan** (`scripts/storescan.py`). This is a CFG reaching-definitions scan over every function in
every section that references the symbol, in all 17 archives.
- Taint flows through `mv`/`addi`/`add`/shifts, merges at joins and loops, and survives on callee-saved
  registers.
- It flags three kinds of store:
  - any store whose base may hold the loaded `g_osi_funcs_p` value;
  - any store of that value itself (an escape or spill);
  - any `LO12_S` direct store.
- Results:
  - 1 direct store: `wifi_osi_funcs_register +0x60 sw a0,0(a5)`.
  - 0 stores through the adapter pointer.
  - 0 escapes.
  - 0 functions that failed analysis.
- **libmesh adds no writer and no store-through.**

**Known positives for the scan.**
- Direct-store form: the same scan finds the real writer above. Run on `RD_SYM=g_mesh_is_root` over libmesh, it
  finds that global's 14 `LO12_S` stores.
- Store-through form: with `RD_SYM=esp_mesh_appie`, it flags `mesh_quick.o ieee80211_vnd_mesh_quick_set +0x13a
  sb a4,31(s1)`. There `s1` is loaded from `esp_mesh_appie` at `+0xe`, and I confirmed the store by reading the
  disassembly.
- Synthetic: `negctl/under.S` gives a join case and a loop case. My scan flags both (see D2).

**The writer and its caller** (re-read for this review):
- `wifi_osi_funcs_register` keeps any non-NULL value already stored (`+0x8 bnez a4 → li a0,0`).
- It returns 258 when its argument is NULL.
- It checks `_version == 9` and `+476 == 0xDEADBEAF`.
- Only then does it store its argument, which is non-NULL on that path.
- Its only caller in the 17 archives is `esp_wifi_init_internal+0x32`, whose argument is `config->osi_funcs`.
  A non-zero result is returned at `+0x3c`.
- No ESP-IDF source names `wifi_osi_funcs_register` or `g_osi_funcs_p` outside the ROM `.ld` files.
- `esp_wifi_init()` reaches `ESP_OK` only after `esp_wifi_init_internal` returns `ESP_OK` (`wifi_init.c:471`).
  Every earlier `return` hands back an error code.

**Class A** follows: after the first successful registration, `g_osi_funcs_p != NULL` for ever.

## 3. Offset +332 and the default table

- **Offsets.** I compiled `offsetof` against `esp_private/wifi_os_adapter.h` with this repo's C3 `sdkconfig.h`
  (`reviewer/offs/`): `_log_write` = 332, `_log_timestamp` = 340, `_magic` = 476, and size 480.
- The libmesh guards agree: they load +332, test it, then call +340.
- **Default value.** `esp32c3/esp_adapter.c:665` sets `._log_write = esp_log_write_wrapper`.
- **Writers of `g_wifi_osi_funcs`.**
  - No relocation in the 17 archives names it. The one textual hit is the unrelated section name
    `.data.g_wifi_osi_funcs_md5`.
  - Sources only read it (`nan_app.c`) or declare it. The exception is the WEAK zero definition in
    `esp_wifi_remote.c`, which the C3 strong definition overrides.
- **Under the domain**, every registration attempt passes `&g_wifi_osi_funcs`. With the reset value 0, the only
  non-NULL value `g_osi_funcs_p` can ever hold is `&g_wifi_osi_funcs`.
  - A B site reads +332 through a non-NULL pointer: on every path, the same load was NULL-tested first, and a
    NULL base would fault rather than branch.
  - So the slot it reads is `esp_log_write_wrapper`.
- **Class B is approved.** It is also immune to C1.

## Caveat C1 (class A, domain wording, not a rejection)

The domain says "after `esp_wifi_init()` has returned `ESP_OK`", and concurrency is not excluded. A class A
branch tests a value that was loaded some instructions *earlier*. Consider this interleaving:
1. A libmesh activation loads `g_osi_funcs_p` (still 0).
2. It is preempted.
3. Another task completes the first successful `esp_wifi_init()`.
4. The activation resumes and executes `beqz` after that return.

The NULL arm would then be taken inside the literal domain.
- In libmesh, no call lies between any A load and its test, so the window is a few instructions of
  preemption.
- The author's README notes that libmesh runs only after `esp_wifi_init()`. That holds for the mesh
  tasks and timers, but not for public entry points that an application could call concurrently with the first
  init. Five of those contain batch A sites: `esp_mesh_send`, `esp_mesh_stop`, `esp_mesh_set_ie_crypto_funcs`,
  `esp_mesh_set_ie_crypto_key` and `esp_mesh_flush_upstream_packets`. I did not find a concrete path: for example, `esp_mesh_set_ie_crypto_funcs
  +0xb8` is gated on mesh state.

So I approve, but recommend this tightening:
> ...and the libmesh call containing the site was entered after that return

Equivalently: no libmesh code runs concurrently with the first successful `esp_wifi_init()`.
- The same caveat applies equally to review-02's 96 libespnow class A approvals.
- If the caller prefers the strict reading, the 116 sites in `reviewer/classA-sites.txt` become "conditional",
  exactly as review-02 treated its class B.

## Comparison with the author (`proofs/`, `blind/scripts/`)

**Conclusions.** The author's 580 classes match mine site for site: 116 A and 464 B, with 0 disagreements.
Over the 843 sites in `classes-all.json`, our A/B versus other split also agrees exactly.

The conclusions are right, but the author's argument or tooling is wrong or incomplete in these places:

- **D1: the classifier drops jump-table edges** (`classify_sites.py`).
  - `jr` is in `END_OPS`, so the targets of a jump table get no predecessor edge from the dispatch.
  - `reaching()` then silently ignores those paths. It does not report them as unknown.
  - 108 batch sites lie in bodies with jump tables (`mesh_nwk_task_main` 88, `esp_mesh_nvs_operate` 13,
    `esp_mesh_send` 3, `mesh_nwk_io_process` 2, `mesh_parse_option` 2).
  - With the table edges added, my analysis gives the same classes, so the result stands. The method,
    however, was unsound for those 108.
- **D2: the store scan can under-report, contrary to its docstring** ("can only over-report").
  - `store_scan.py` is a linear pass: it kills taint on any textual redefinition and never follows back-edges.
  - In `negctl/under.S`, the author's scan reports **0** hits for two real stores through the adapter pointer:
    - a join where the clobbering block sits textually between the load and the store;
    - a loop where the store precedes the load in text order.
  - My CFG scan flags both.
  - Over the real archives, my CFG scan also finds 0, so the conclusion holds.
- **D3: the class A check does not verify the base of the `lw`.** It accepts any `lw R,0(X)` with
  `LO12_I g_osi_funcs_p` without checking that X is the `lui` HI20 of the same symbol. In the real code every
  base is, so the gap is harmless. The classifier also does not follow `mv` chains. That is conservative,
  and here it did not cost any site.
- **D4: the scope claim "17 archives" is right this time**, unlike review-02's flaw 2. Its archive list comes
  from a glob, though, not from the pinned hash file. I checked the hashes separately.
- **D5: the uncovered arm is never stated.**
  - Neither the neutral list nor `proofs-sites-classified.json` records which arm the receipts show as
    uncovered. The README only says that the never-taken arm "needs NULL".
  - `mesh_filter.py` explicitly *allows* `g_osi_funcs_p := NULL` diffs in the mesh pools. So a one-way A
    site could in principle have observed only its NULL arm.
  - I closed this for A structurally: every A site pairs with a reached B site (section 1).
  - For B, I relied on the filter guarding the table.
  - The receipts (`regress.py` output, `bodies-all-ab.txt`) are not in the packet and I could not find them
    locally. I recommend that the packet carry the observed arm per site.
- **D6: the domain argument rests on review-02's ROM and memory-map facts without restating them.** That is
  acceptable, but the README's claim that libmesh runs only after `esp_wifi_init()` comes without evidence,
  and it is the fact that C1 turns on.

Residual assumptions, which I accept:
- no memory corruption;
- psABI callee-saved registers (needed only for the `lui` address constant, see section 1);
- retail objects linked unmodified;
- an emulated NULL-base +332 load is not a reachable path in the real domain.
