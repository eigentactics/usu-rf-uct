<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Infeasible review 53: libnet80211 strength-cnx (branch claude/n80-s-cnx, a015d1ea)

Reviewer: independent Claude reviewer (review 53), 2026-12-20. Read-only on the repo (worktree
`git status` clean after the run). Archive: libnet80211.a sha256 `ce1d11b7...1290` (verified; IDF
`git describe` = v6.1.1; all 17 pinned archives pass `sha256sum -c tools/c3-radio-archives.sha256`).
Toolchain esp-15.2.0_20251204. ROM ELFs esp-rom-elfs 20260528 (C3 rev0/rev3/rev101).

## Verdicts

| Site | Verdict |
|---|---|
| wifi_mode_set 0x122 | **APPROVE-WITH-CHANGES** (text only: C0) |
| wifi_mode_set 0x128 | **APPROVE-WITH-CHANGES** (text only: C0) |
| scan_profile_check 0x618 | **APPROVE-WITH-CHANGES** (text only: C0, S1, S2, S3) |
| scan_profile_check 0x820 | **APPROVE-WITH-CHANGES** (text only: C0) |
| cnx_auth_done 0x82 | **APPROVE-WITH-CHANGES** (text only: A1, A2) |
| ieee80211_setup_ratetable 0x52 | **APPROVE-WITH-CHANGES** (text only: C0) |

Every fact the four proofs rely on holds. None of the verdicts uses faults-first reasoning, task
priorities or a portMAX_DELAY wait. One verdict relies on memory contents: 0x82 relies on
`g_wifi_nvs`, whose writer census is now complete and anchor-aware. 0x618 has a retail-UB window
that the proof must name (S2). 0x618 also relies on callee contents: the callee does not keep the
stack pointer it is given (S1, S3). The changes requested are text only.

## Re-derived independently

1. **All-offset, anchor-aware relocation census** (`tools/census53b.py`, own code). For each
   target, I resolved the defining member, section and range. I then listed every relocation in
   every section of every member of the 17 archives (duplicate members extracted with `ar xN`)
   that names the target, or that resolves into the target's section at any offset through any
   local, anchor or section symbol (`census53b.tsv`). Results:
   - `wifi_mode_set`: 4 `R_RISCV_CALL` from wifi_set_mode_process/wifi_start_process, all at
     offset 0.
   - `scan_profile_check`: 1 CALL from scan_parse_beacon.
   - `cnx_auth_done`: 2 CALLs. There are also 36 `R_RISCV_32` in its own
     `.rodata.cnx_auth_done` (its switch table). All of them target offset 0x378 or later, past
     0x82.
   - `ieee80211_setup_ratetable`: exactly 2 CALLs, `ieee80211_phy_init+0x4a` and
     `ieee80211_set_user_sup_rate+0x4a`.
   - `ieee80211_set_user_sup_rate`: nothing outside its own section.
   - `ieee80211_phy_init`: 8 CALLs, all at offset 0.
   - `sta_get_owe_data`: 13 CALLs.

   No HI20/LO12/`R_RISCV_32` takes any of these bodies' addresses, and no reference from another
   section lands at a non-zero offset. So there are no mid-body entries, and no RAM table
   (net80211_funcs etc.) can hold them. Each name has exactly one strong definition.
2. **ROM / IDF.** Searched the rev0/rev3/rev101 ROM ELF symbols and `esp_rom/esp32c3/ld/*.ld` for
   all of the names: no hits. The positive control (`esp_net80211_rom_version_get`,
   `net80211_funcs`) hits. I also ran `grep -rlwI` over components, examples and tools for each
   name: 0 files each. Positive controls: `esp_wifi_register_wpa_cb_internal` 2 files,
   `net80211_funcs` 7 files.
3. **Linked retail image** (`usu-rf-uct/local/cumulative-check/retail/c3_diagnostic.elf`,
   `tools/datawords.py`). No aligned word in any allocated non-exec section falls inside
   wifi_mode_set, scan_profile_check, setup_ratetable, phy_init, sta_get_owe_data or g_wifi_nvs.
   The only hits are cnx_auth_done's own jump table. set_user_sup_rate is not linked
   (`dw_retail.txt`).
4. **Value-set checker** (`tools/vs53.py`, own parser/CFG/analysis, not rd.py or pinned_cfg.py). It
   is a path-partitioned forward analysis that tracks:
   - constant sets and unsigned ranges with exclusions;
   - register copy-equalities, so a refinement of a0 refines s1 after `mv s1,a0`;
   - stack word slots, with and-mask links so `(slot & ~8) == 5` refines the slot to {5,13};
   - psABI call clobbers (a*, t*, ra; s* and sp kept);
   - escape detection: every call that receives a stack-derived pointer in a0-a7, and every store
     of one.

   A call that receives a frame pointer kills every slot. `--retain` also kills every slot at
   every later call. Results (`results.txt`):
   - wifi_mode_set: 0x122 T only and 0x128 UNREACHED. These are the only abstract one-way sites
     of 13.
   - scan_profile_check: 0x618 F only and 0x820 T only, the only one-way sites of 125. This holds
     with every escaping call killing the whole frame. Under `--retain`, 0x618 becomes FT. So the
     site rests on the no-retention fact (S1/S3) and on nothing else beyond the CFG.
   - ieee80211_phy_init: a0 at the 0x4a call excludes 0. ieee80211_setup_ratetable with entry
     a0 ∈ [1, 2^32-1] gives 0x52 T only; with an unconstrained a0 it gives FT.
     set_user_sup_rate's a0 at 0x4a is unconstrained (the dead caller would not be safe), which
     is why its disposition matters.
5. **Callee reading for 0x618.**
   - `scan_reset_cipher_and_akm` is a frameless leaf with no CALL relocation. Its only stores are
     6 sb/sh at g_ic+508..656.
   - `scan_parse_owe_opclass_chan.constprop.0.isra.0` is a frameless leaf. Its only stores are
     `sb` through the incoming a1/a2 (0x44/0x48), which it never reassigns.
   - `struct wpa_funcs` (esp_wifi_driver.h): +56 is `wpa_config_parse_string` and +60 is
     `wpa_parse_wpa_ie`. esp_wpa_main.c installs `wpa_config_parse_string` and
     `wpa_parse_wpa_ie_wrapper`.
   - common.c `wpa_config_parse_string` writes only `*len` and passes `len` to nobody.
   - `wpa_parse_wpa_ie_wrapper` → `wpa_parse_wpa_ie_to_public` writes only `data->` fields of
     `wifi_wpa_ie_t`, which is 36 bytes and matches `memset(sp+60,0,36)`. It keeps no pointer.
6. **Dominance and liveness by hand** (whole-function `objdump --disassemble=`). I confirmed
   every predecessor set and register def the proofs list. Examples: wifi_mode_set `.L134`
   ← {0xc, 0x2c}, `.L140` ← {0xd8}; scan_profile_check `.L624` ← {0x5d6}, `.L622` ← {0x590} only
   (0x5c8 is a `j`), `.L640` ← {0x710, 0x716 fall-through}, 0x81a only via `.L647`/`.L668`
   under `.L642`; setup_ratetable `.L38` ← {0x26}, s0 = a0 from 0x1a; phy_init `.L55` ← {0x1a},
   no a0 write in 0..0x48; cnx_auth_done 0x76 call → `mv s4,s3` → `mv a1,a0` → 0x82, with no
   label in between. Neither scan_profile_check nor wifi_mode_set has an indirect jump.
   The repo's `pinned_cfg.py` reproduces the lane's output byte-for-byte for both intraprocedural
   proofs.
7. **g_wifi_nvs** (0x82).
   - It is a 4-byte GLOBAL in `.data.g_wifi_nvs` (section 68) of ieee80211_nvs.o. Its
     initialiser is `R_RISCV_32 s_wifi_nvs+0`, so the value holds from boot, including before
     esp_wifi_init (12-18 pre-init ruling).
   - Every relocation naming it in all 17 archives: 214 HI20, all on `lui`; 293 LO12_I, all on
     `lw`; 1 LO12_S, the `sw a4,0(a3)` in `net80211_data_ptr_init` (ieee80211_api.o) +0x1a, with
     a4 = HI20/LO12_I `s_wifi_nvs`. All addends are 0, so there are no interior pointers.
   - Anchor path: 30 HI20 + 30 LO12_I through ieee80211_nvs.o `.LANCHOR5` (section 68, offset 0).
     The 23 `lw` are loads. The 7 `mv` formations go into s1/s0/a4/s0/s1/s3/s1, and
     `tools/anchoruse.py` shows those registers used only as `lw` bases (or redefined/restored).
     So the address never reaches a store base, an argument, memory or a return.
   - No data relocation names g_wifi_nvs or its section, so no table holds `&g_wifi_nvs` and no
     block copy or memset can target it. The address is not in ROM-reserved DRAM, and no ROM
     symbol or IDF file names it.
   - The lane's `fieldflow.py` gives the same result (`fieldflow_controls.txt`): STORE_FIELD 1, no
     BULK/ESCAPE.
   - `s_wifi_nvs` is 1484 bytes, so +1052 lies inside it. The value is non-NULL under rule (b).
8. **set_user_sup_rate `no-c3-caller` disposition.** Verified:
   - no relocation into its section at any offset from outside (item 1);
   - no ROM or ld binding;
   - no IDF file names it (0 hits, positive control above);
   - absent from the linked retail ELF.

   `dispositions.json` records exactly this gate. Per the coex-batch-4 ruling (exported but
   undeclared is not public API), its call at +0x4a never runs in domain.
9. **0x52 is not faults-first.** phy_init's 0x1a fall-through ends in `j .` at 0x42, which never
   continues to 0x44. This is a dominating guard, not a "would fault" argument.

## Mutation controls (checker catches broken guards)

The mutants were made by `tools/patch53.py` on copies in `mut/`, and each was run through
`vs53.py`:

| Mutant | Change | Result |
|---|---|---|
| m1 | wifi_mode_set 0x14 `beqz a0` → `c.nop` (a0 = 0 falls into `.L137`) | **0x122 FT** (was T), 0x128 now reached |
| m2 | scan_profile_check 0x5d2 `andi s5,s5,-9` → `andi -25` (slot ∈ {5,13,21,29}) | **0x618 FT** (was F) |
| m3 | scan_profile_check 0x716 `bgeu a5,s2` → `nop` (guard s2 ≥ 2 removed) | **0x820 FT** (was T) |
| m4 | ieee80211_phy_init 0x1a `bnez a0` → `bnez a1` | **a0 at 0x4a may be 0** (was excluded) |

Census controls (`fieldflow_controls.txt`, `ctl_mesh.tsv`, `census53b.tsv`):
- **Anchor positive control.** `g_mesh_is_started` lives in `.dram1.2`, which is not named after
  the symbol. census53b finds the 2 LO12_S writers in ieee80211_mesh_quick.o through `.LANCHOR4`
  ("IN@0x0"). fieldflow with alias `.LANCHOR4,.dram1.2` finds the same two writers,
  `ieee80211_mesh_quick_init` 0x164 and `_deinit` 0x80.
- **Negative control.** A name-only fieldflow run finds 0 writers. My first section-name census
  (`census53.py`, kept) misses them too. That is why census53b resolves sections by index.

## Required text changes

- **C0** (wifi_mode_set step 3/5, scan_profile_check 0x820 step 1, setup_ratetable §2/§3).
  "No other instruction targets …" and "Every reference to the body" are checked only inside the
  body, or by name/section symbol. Add one sentence that an all-offset, anchor-resolving census of
  relocations into each `.text.<body>` from other sections finds only CALLs at offset 0 (review
  53 item 1; the same as review 52 C2). The fact holds.
- **S1** (scan_profile_check 0x618 step 2). "The frame address of 56(sp) escapes only twice" lists
  0xec and 0x58a. The complete list of stack-pointer escapes (vs53) is:
  - 0x2a `memset(sp+60,0,36)`;
  - 0xfa with a1 = sp+55 as well as a2 = sp+56 (the adjacent byte);
  - 0x1f8 and 0x2ae, `wpa_funcs`+60 (`wpa_parse_wpa_ie_wrapper`) with a2 = sp+60;
  - 0x58c.

  None writes 56(sp) after it returns or keeps a pointer. The writes stay in [55,56] or
  [60,96), as in item 5. Name all of them. No escape goes through a store.
- **S2** (0x618). The `wpa_funcs` table is heap (`os_zalloc` in esp_supplicant_init) and
  `esp_wifi_unregister_wpa_cb_internal` frees it. A ppTask call through slot +56/+60 after that
  free is retail use-after-free. Name this UB window explicitly, per the 12-18 retail-UB ruling.
- **S3** (0x618). Give the basis for the slot contents:
  - g_ic+436 is stored only by `esp_wifi_register_wpa_cb_internal` (+0x16) and
    `esp_wifi_unregister_wpa_cb_internal` (+0x28, zero). These are the only offset-436 stores in
    the Wi-Fi archives.
  - The register function is declared only in wpa_supplicant's internal `esp_wifi_driver.h`, so
    it is not public API, and IDF calls it only with its own table.

  Also say that an ISR does not write into the interrupted task's frame above sp.
- **A1** (cnx_auth_done §2 "Stores"). The bullet says the store "runs with the member's own anchor
  `.LANCHOR5` … inside ieee80211_nvs.o". `net80211_data_ptr_init` is in **ieee80211_api.o**, and
  its store uses `R_RISCV_HI20`/`LO12_S g_wifi_nvs` (the symbol). `.LANCHOR5` matters only for
  the 60 load-side relocations in ieee80211_nvs.o. Reword.
- **A2** (cnx_auth_done controls, `g_wifi_nvs-writers.txt`). The g_ic+440 control goes by name
  only, so it does not exercise the alias path the proof relies on. Add the anchor control
  `fieldflow.py --follow mq.dis=g_mesh_is_started,.LANCHOR4,.dram1.2 0 1`, which finds 2
  writers, with the name-only run (0) as its negative.

Optional: wifi_mode_set step 1's claim about which functions slots +192/+196 hold is correct
(net80211_softap_funcs_init stores at +128+64/+68). It is not load-bearing, because psABI
preservation of s1 by any compiled callee is enough.

## Reproduction (this directory)

    source ~/scratch/infeasible-review-51/env.sh
    python3 -I tools/census53b.py <targets,...> $(cat ars.txt) > census53b.tsv
    python3 -I tools/vs53.py m/<member>.o <fn> [--sites hex,..] [--at hex:reg] [--entry r=lo..hi] [--retain]
    python3 -I tools/anchoruse.py nvs.dis .LANCHOR5
    uv run -q --no-project --with pyelftools==0.33 python -I tools/datawords.py <elf> <syms...>
    uv run -q --no-project --with pyelftools==0.33 python -I tools/patch53.py <obj> <out> <section> <off> <hex>
    # outputs: results.txt, census53b.tsv, fieldflow_controls.txt, dw_retail.txt, gw_insn.txt
