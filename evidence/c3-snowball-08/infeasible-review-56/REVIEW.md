<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 56: PROOF-ht-open-rom.md (branch claude/n80-s-ht2, HEAD 429c2903)

Reviewer: independent review 56, 2026-12-20. Read-only on the repo. Work is in ~/scratch/infeasible-review-56/.
Inputs: libnet80211.a sha256 ce1d11b7... (matches the pin, ESP-IDF 051e4c4e v6.1.1). ROM ELFs
esp-rom-elfs/20260528 (rev0 11d565922e0a405b, rev3 19ac22e08707df92, rev101 9495e1453f36f7ee; match results.txt).
Scope: the entry and argument NULL tests only. BA/ADDBA/BAR action parsing was not analysed.

## Verdicts

| Site | Verdict |
|---|---|
| ampdu_dispatch_as_many_as_possible 0xa (`beqz a0`) | APPROVE-WITH-CHANGES |
| ampdu_dispatch_as_many_as_possible 0x12 (`bnez a1`) | APPROVE-WITH-CHANGES |
| ampdu_dispatch_all 0xa (`beqz a0`) | APPROVE-WITH-CHANGES |
| ampdu_dispatch_all 0x12 (`bnez a1`) | APPROVE-WITH-CHANGES |
| ieee80211_ampdu_request 0x16 (`bnez a0`) | APPROVE-WITH-CHANGES |
| ieee80211_ampdu_reorder 0x18 (`beqz a0`) | APPROVE-WITH-CHANGES |

The claim holds: in domain, each body is entered with the tested register non-NULL. But step 3 of the
ROM argument is **factually wrong**, and step 4 does not cover two of the ROM readers that actually
exist. I closed the gap independently (below), so the sites can be recorded. The proof text and
`romslots/` must be corrected first (changes C1 to C4).

## Findings

### F1 (blocking for the text): the net80211_funcs slots 76, 92 and 136 ARE read in ROM

`romslots.py` seeds only `lw ... # <net80211_funcs>` lines. ROM code also forms `&net80211_funcs` with
`addi sX,sX,-1940 # <net80211_funcs>` and later loads the table pointer with an uncommented
`lw rY,0(sX)`, sometimes in a loop. The tool never follows those loads. There are 18 such addi seeds
in rev0. My CFG dataflow (`tools/taint56.py`) tracks A (=&net80211_funcs), P (the table pointer),
P+k and slot values through registers, `mv`, stack spills and both branch arms. It finds these reads,
which the proof's results.txt omits:

| rev | reader (ROM copy) | slot | address |
|---|---|---|---|
| 0 | ieee80211_encap_esfbuf | **76** (ampdu_request) | 0x40044170 `lw a5,76(a1)` |
| 0 | sta_input | **92** (ampdu_reorder) | 0x4004479c `lw a5,92(a5)` (a5 = `lw a5,0(s7)`, s7 = &net80211_funcs) |
| 0 | ieee80211_ampdu_reorder | **136** | 0x40044f2c |
| 0 | ieee80211_ampdu_reorder | 144 (2nd site) | 0x40044e02 |
| 3 | encap_esfbuf 76 @0x4004495e; sta_input 92 @0x40044fca; reorder 136 @0x40045758, 144 @0x4004562e | | |
| 101 | encap_esfbuf 76 @0x400468fe; sta_input 92 @0x40046e7a; reorder 136 @0x400472a8 | | |

Each read is followed by a `jalr` of the loaded value: ROM encap_esfbuf calls ampdu_request through
slot 76, and ROM sta_input calls ampdu_reorder through slot 92. That is what the source would lead
you to expect. So the proof's statements "Slots 76 and 92 are never read in any revision" and "no
revision reads slot 136" are false. "ieee80211_ampdu_request and ieee80211_ampdu_reorder have no ROM
callers in any image" is false as a statement about ROM code. It is true only as a reach fact, which
F2 establishes.

**Comment-independent check (coordinator request).** I also ran with every objdump `# <sym>` comment
stripped from the listings (`mut/romN.nocomment.dis`). Seeds then come only from (a) lui/auipc/addi
constant tracking to 0x3fcdf86c and (b) an over-approximation: any `lw rd,-1940(rX)` or
`addi rd,rX,-1940`, whatever the base (`LO12SEED=1`). This finds every read the commented run finds,
or more (rev101: 64 slot reads against 61), and the same 76/92/136/144 set in all three revisions.
`results/taint_romN_nocomment_lo12seed.tsv` has the output. I also adapted
~/scratch/sig6-verify/romslots2.py (lo12-keyed) to net80211_funcs (`tools/romslots2_n80.py`; addi
seeds added). Even this weaker windowed method finds the sta_input slot-92 and reorder slot-136 reads
in rev0/rev3. Checks on the possible blind spots:
- there are no gp-relative accesses in any ROM;
- 0x3fcdf86c can only be formed with lui 0x3fce0 + -1940;
- every auipc pair is resolved.

As a cross-check that does not rely on dataflow (`tools/lwcall56.py`), I listed every
`lw rX,{76,92,136,144}(any)` whose value is then called. In the Wi-Fi range of ROM, the only hits
other than those above use pp_wdev_funcs (rcGetSched, rcAmpduLowerRate, rcampduuprate),
rom_spur_coef_cfg's own struct, or esp_flash. The rest are libc reent and BT tables.

Escapes of P: one stack spill (sta_input, followed) and leftover copies of P in argument registers at
indirect calls. In every case P is the base register of the slot load just before the call. I checked
the flash callees for those registers with `tools/livein56.py`. None of them reads the register as a
value; the only "live" results come from the conservative pass-through to calls and returns. This
part is ABI-level reasoning (I did not trace arity further), and it does not affect the verdicts:
every ROM function that reads slots 76/92/136/144 is unreachable (F2).

### F2: the ROM readers are unreachable, so the conclusion survives

`tools/romref56.py` does the same work as romaddr.py and romwords.py, independently. In each ROM it
finds every instruction or data reference to the ranges of the ROM copies and `__call_` stubs of
sta_input, ieee80211_encap_esfbuf, ieee80211_ampdu_reorder, ampdu_dispatch_all and
ampdu_dispatch_as_many_as_possible:
- direct jal/j/branch targets;
- lui/auipc+addi/jalr/lw/mv constant formation;
- 32-bit words at any 2-byte alignment in all loaded sections. The ELF sections cover the whole
  mask ROM, because the 0x3ff0xxxx DROM view aliases .text.

Result for all three revisions: the only references are the stubs' own `j` to their bodies. There are
0 const formations, 0 data words and 0 references to any stub.

Flash and IDF side:
- `esp32c3.rom.ld` comments out ieee80211_encap_esfbuf and ieee80211_ampdu_reorder.
- sta_input is bound only as `rom_sta_input = 0x40001870`. `esp32c3.rom.eco3.ld`'s
  `sta_input = rom_sta_input` is commented out, and so are eco7's lines.
- No pinned archive member, IDF source or usu-rf-uct file references rom_sta_input or any of these
  stub addresses (nm over all 17 archives; grep).
- net80211_funcs_init stores the flash sta_input into slot 88, so ROM pp code reaches the flash body,
  not the ROM copy.

So none of the ROM readers in F1 can run in any image. The ROM adds no caller to any of the four
bodies.

### F3: slot numbers confirmed

Simulating `net80211_funcs_init` (a0 = malloc result, the `addi a0,a0,128` rebase followed) gives
ieee80211_ampdu_request at +76, ieee80211_ampdu_reorder at +92, as_many_as_possible at +136 and
dispatch_all at +144. Neighbours, for sanity: 88 sta_input, 128 ampdu_dispatch, 140
ampdu_dispatch_movement, 148 ampdu_dispatch_upto.

### F4: flash slot reads (claim holds; listing incomplete)

Every flash reference to net80211_funcs, from readelf over all objects of the 17 archives:
- 20 `LO12_I` pointer loads, 2 `LO12_S` writes, no data relocations and no other reloc types.
- All of them are in 6 libnet80211 members.
- openthread_br's `.c.obj` members were checked separately and do not reference it.

Dataflow from all 20 loads: the slot reads are 132, 192, 196, 200, 204, 208 and 212. The only escape
is `net80211_funcs_deinit` passing P to free. net80211_softap_funcs_init writes 132 and 184 to 212.
No flash code reads 76, 92, 136 or 144.

Problems in the proof's flash block:
- It omits the readers wifi_mode_set, wifi_restart_process, wifi_nvs_cfg_init and one of the two
  loads in wifi_disable_pmf_config_process.
- "176" is not a table read: deinit's `lw a5,176(a5)` is through g_osi_funcs_p.

### F5: flash callers, guard dominance and no mid-body entry (confirmed)

Relocations naming each body: the only ones are net80211_funcs_init's HI20/LO12 and the CALLs the
proof lists. All have addend 0, so there is no MID entry. Callers:
- as_many: reorder+0x162;
- dispatch_all: reorder+0x1f4 and +0x256;
- ampdu_request: encap_esfbuf+0x502 and test.o +0x38/+0x80;
- ampdu_reorder: hostap_input+0x5de and sta_input+0x510.

My must-NN analysis (`tools/nn56.py`, nn52 plus equality facts for `mv` copies, plus a whole-body
check by symbol size) gives NN for all 11 (call, register) pairs. One example:
- reorder's a0 is s3 (`mv s3,a0` after the 0x18 guard);
- s0 comes from `lw s0,8(a5)` guarded by `beqz s0` at 0xac;
- in hostap_input, s10 is NN on every path through the `bnez`/`beqz` on a0 just after
  `mv s10,a0`.

Plain nn52, without copy equalities, reports hostap_input NOT-NN. That is a known imprecision of
that tool, not a counterexample. No branch in any of the four bodies targets an offset at or before
its site. Each tested register is read before its site only by the `mv` the proof names.

### F6: override assumption

bodies.json lists ampdu_dispatch_all and ampdu_dispatch_as_many_as_possible. It does not list
ieee80211_ampdu_reorder, ieee80211_ampdu_request or sta_input, which are not ROM-bound. The project's
filtered scripts are rom.ld and eco3.ld, not eco7. This matches the 12-18 caller-set ruling.

The `C3_ROM_OVERRIDE_ONLY`/`_EXCLUDE` caveat is in fact unnecessary:
- The only ROM readers of 136 and 144 are in the ROM copy of reorder, which no override setting can
  bind.
- If the body is not overridden, the flash body has no callers at all, because reorder's CALLs
  resolve to the ROM stub.

## Mutation controls

1. **Real-world control (F1):** on the unmodified rev0/rev3/rev101 listings, the proof's
   romslots.py, filtered to slots 76/92/136/144, prints only reorder/144. taint56 prints 5 (rev0/3)
   or 5 (rev101) reads, including sta_input/92 and encap_esfbuf/76. A deliberate injection into
   `mut/rom0.dis` (pm_dream) did the following:
   - `lui s11; addi s11,-1940; sw s11,4(sp); lw a4,4(sp); lw a4,0(a4); lw a3,92(a4)`, which is a
     spilled address-of. taint56 reports SPILL A and SLOT-READ 92. The proof's romslots.py reports
     nothing for slot 92.
   - The same injection adds `jal __call_ieee80211_encap_esfbuf`. romref56 reports
     DIRECT -> `__call_ieee80211_encap_esfbuf`.
2. **ROM data word:** I wrote 0x40001870 into a copy of the rev0 ELF (.rodata 0x3ff19d02).
   romref56 reports `WORD ... ['__call_sta_input']` (words 1).
3. **Guard mutation (flash):** in a copy of ieee80211_ht.o, I replaced reorder's `c.beqz s0` at 0xac
   with `c.nop`. nn56 flips reorder+0x166 a0 (as_many's a0) and reorder+0x1f8 a1 (dispatch_all's a1)
   to NOT-NN. reorder+0x166 a1 (s3, still guarded at 0x18) stays NN.

## Required changes

- **C1.** Rewrite step 3 with the true read sets from F1:
  - 76 in ROM encap_esfbuf;
  - 92 in ROM sta_input;
  - 136 and 144 in ROM reorder, in all three revisions (144 twice in each).
- **C2.** Extend step 4 to ROM `sta_input` and ROM `ieee80211_encap_esfbuf`:
  - stub-only references;
  - no const or word references;
  - the encap line is commented out in rom.ld and eco7.ld;
  - `rom_sta_input` is unreferenced and `sta_input = rom_sta_input` is commented out in eco3.ld.
  Base the ampdu_request and ampdu_reorder argument on this, not on "slot never read".
- **C3.** Fix romslots.py: seed on `addi ... <net80211_funcs>` and on comment-free lo12 -1940, follow
  `lw rY,0(A)`, use a CFG rather than a 60-instruction straight-line window, track spills after the
  first read, and report escapes. Or ship taint56-style dataflow. Regenerate results.txt. The
  "No load is UNRESOLVED" assurance did not cover the addi form.
- **C4.** Complete the flash block (F4) and drop "176". Also cite where the "coordinator's 2026-12-20
  ruling on send-side entry NULL tests" is recorded. I could not find it in
  c3-reach/COORDINATOR-NOTES.md; it is cited only in the strength-ht proofs.

Optional: drop or soften the ONLY/EXCLUDE caveat (F6).

## Reproduce

    source ~/scratch/infeasible-review-51/env.sh; cd ~/scratch/infeasible-review-56
    riscv32-esp-elf-objdump -d $ROMDIR/esp32c3_rev{0,3,101}_rom.elf > romN.dis
    python3 tools/taint56.py rom romN.dis                    # ROM slot dataflow (+ LO12SEED=1 on comment-stripped dis)
    python3 tools/romslots2_n80.py romN.dis                  # romslots2 adaptation
    $IDFPY tools/romref56.py $ROMDIR/esp32c3_revN_rom.elf romN.dis sta_input ieee80211_encap_esfbuf ieee80211_ampdu_reorder ampdu_dispatch_all ampdu_dispatch_as_many_as_possible
    python3 tools/taint56.py flash <member>.dis              # per member referencing net80211_funcs
    python3 -I tools/nn56.py <member>.o <caller> <jalr-hex> <reg>
    python3 tools/lwcall56.py romN.dis                       # over-approximate slot-call cross-check

Outputs: results/ (taint TSVs), mut/ (mutation inputs and outputs).
