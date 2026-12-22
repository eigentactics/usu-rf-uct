<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
<!-- Copied from the coordinator-run review 66 verdict (~/scratch/review-66/VERDICT.md on a build host); unchanged except build-host names and one embargo label (scrub rule). -->

# Review 66: n80-refresh guarded-args and decap open-ROM proofs

Reviewer: independent review 66, 2026-12-21. Read-only on the repo. Branch claude/n80-refresh, reviewed at
**db5244ed** (rebased and scrubbed; I started at c05ee725, and the proof logic is unchanged between the two).
Files: `evidence/c3-snowball-08/libnet80211/refresh/PROOF-refresh-guarded-args.md`,
`PROOF-refresh-decap-open-rom.md`, `guarded-args.txt`, `rom-slot96.txt`.

Pinned inputs, all checked:
- All 17 archives pass `sha256sum -c tools/c3-radio-archives.sha256`. libnet80211.a is `ce1d11b7…1290`.
- ESP-IDF is v6.1.1 (051e4c4e).
- ROM ELFs are esp-rom-elfs 20260528: rev0 11d565922e0a405b, rev3 19ac22e08707df92, rev101 9495e1453f36f7ee.
- Toolchain is esp-15.2.0_20251204.

Heavy runs were done on a build host, nice'd.

I wrote my own tools for everything in this review (`tools/` here). I did not use guardnn, rd.py or
taint56.

## Verdicts

| Site | Verdict |
|---|---|
| chm_set_home_channel 0x12 | **APPROVE** |
| ieee80211_phy_init 0x1a | **APPROVE** |
| ieee80211_recv_action 0x0 | **APPROVE** |
| hostap_recv_mgmt 0x2c | **APPROVE** (text nit T1) |
| cnx_node_join 0x1c | **APPROVE** |
| ieee80211_alloc_proberesp 0x24 | **APPROVE** |
| ieee80211_assoc_req_construct 0x24 | **APPROVE** |
| ieee80211_assoc_resp_construct 0x12 | **APPROVE** |
| ieee80211_crypto_decap 0x6 | **APPROVE** (text nit T2) |

There are no blocking changes. For each site:
- No verdict depends on memory contents, concurrency, faults-first reasoning or a UB window.
- Every NN fact is a register fact. It comes from zero tests, `mv` copies, stack addresses or `li`, and only s0–s11 are carried across calls.
- The one plus-constant case (below) meets the 12-18 rule.

## Proof 1: PROOF-refresh-guarded-args

### 1. Caller census (`tools/census66.py`, my own readelf parser)

The census covers every relocation in all 461 members of the 17 archives (155,022 relocations). For each
body it matches:
- by global name or alias, in any member;
- by any local or section symbol in the defining member, with the addend applied, so mid-body entries are covered.

Results:
- Exactly one definition per body. `ieee80211_alloc_proberesp` and `ieee80211_assoc_resp_construct` are WEAK. Each section holds only the one global name.
- External references: 22 `R_RISCV_CALL` to +0x0. They are the same 22 (caller, offset) pairs as the proof's table.
- No HI20/LO12, no R_RISCV_32 data word and no mid-body reference from another section.
- Internal references are BRANCH, RVC_BRANCH, RVC_JUMP or JAL only, and none targets +0x0.
- The only unparsed relocation lines are 96,931 R_RISCV_RELAX, which have no symbol.
- Control `ctl/c.S`: a `.L` label call to +2 and a `.word target+4` in .rodata are both reported (EXT +0x2 and +0x4).

Other sources of callers:
- **IDF:** `grep -rnwI` over components/examples/tools, excluding .a files. The only hits are:
  - the `wifi_init.c:668/674` stubs, which sit inside `#ifndef CONFIG_ESP_WIFI_SOFTAP_SUPPORT` (606–702; default y);
  - esp32c2 ROM scripts.
- **C3 ROM scripts:** none of the 8 bodies, and none of their 17 callers, is named in `esp_rom/esp32c3/ld/*.ld`.
- **Retail link cross-check** (`local/cumulative-check/retail/c3_diagnostic.elf`; the build may predate the pin, so this is supporting only):
  - all 9 bodies bind to flash;
  - no 32-bit word at any byte offset of any loaded section equals any of their addresses;
  - positive control: `calloc_internal_wrapper`'s word is found in `.dram0.data`.

With no address-forming relocation, no RAM slot table, and so no ROM revision, can hold these entry points.

### 2. Per-call NN (`tools/nn66.py`, my own must-analysis)

How it works:
- It checks that the listing is the whole function (last instruction end == symbol size).
- Guards are zero tests on either arm (beqz/bnez/beq/bne with zero, and the signed variants).
- It keeps `mv` equality classes.
- Calls clobber ra/t*/a*. `jr`/`ret` are exits.
- There is no stack-slot tracking, no LO12 or lui symbol rule, and loads never imply non-NULL.

Results:
- **Plain mode:** 21 of the 22 calls are NN. The exception is `wifi_softap_start`+0x27e (NOT-NN).
- **`--plus`:** all 22 are NN.

This matches `guarded-args.txt` exactly in both the plus and noplus blocks. The only non-call exits seen are the `jr t1` tail calls in `ieee80211_protocol_attach` and `ieee80211_send_mgmt`.

### 3. Entry sites (whole-function `objdump --disassemble=NAME`)

For all 8 bodies:
- The instruction at the site, and the prologue before it, are as the proof's table says. I checked the counts: 8/6/0/13/9+2 sb/… `sw`.
- Nothing before the site writes a0.
- No branch or jump in the body targets an offset at or before the site.
- The NULL arm is `wifi_log` (the first CALL relocation in each body) followed by `j .`.

### 4. Guarded value plus constant (`wifi_softap_start`+0x27e)

- `s0 = lw 20(g_ic)` at 0xe and is tested by `beqz s0` at 0x1c. s0 is not written again before the epilogue.
- Every path to 0x278 (`addi a0,s0,322`) passes `lbu a5,323(s0)` at 0x248. 0x278 is reached only from 0x24c, 0x25a and the fall-through from 0x274.
- So s0 is a pointer that is dereferenced on the path, and 322 < 2048. The rule is met as stated.

### Mutation control (`mut-proof1.txt`)

I made two mutations in copies of the retail objects:
- `ieee80211_send_proberesp` 0x8 `c.beqz a0` replaced by `c.nop`: the call at +0x5a flips NN to NOT-NN. The `lw a3,0(a0)` dereference that follows is not accepted as a guard.
- `wifi_softap_start` 0x1c `beqz s0` replaced by `nop`: +0x27e flips to NOT-NN even with `--plus`, and +0x228 also flips to NOT-NN.

## Proof 2: PROOF-refresh-decap-open-rom

### Linking

- `esp32c3.rom.ld:908` is commented out.
- Only `esp32c3.rom.eco7.ld:40` binds the body. esp_rom/CMakeLists.txt:246 adds that script only for `CONFIG_ESP32C3_REV_MIN_FULL >= 101`, and the Kconfig default is `ESP32C3_REV_MIN_3`.
- So a default image links the flash body. A rev101 build links ROM instead, which is disabled-by-esp-idf (ruling 12-21, libpp desk-4).

### Flash references

- census66: 3 CALLs, `hostap_input`+0x4e0/+0x5f6 and `.wifirxiram.55` (`sta_input`)+0xec. All are NN in nn66 plain mode, with no plus rule needed.
- Plus the HI20/LO12 at `net80211_funcs_init`+0x14a/+0x14e. There is no other reference.
- Slot number confirmed from the listing:
  - a0 is the `g_osi_funcs_p`+352 allocation result (size 220);
  - it is stored to `net80211_funcs` at 0x3e;
  - a0 is not rewritten before the store `sw a5,96(a0)` at 0x152;
  - the `addi a0,a0,128` rebase comes later, at 0x1a6.

### Flash slot reads (`tools/slot66.py flash`, my own may-dataflow)

- Seeds are the LO12 relocations naming `net80211_funcs`. Over the archives there are 21 HI20, 20 LO12_I and 2 LO12_S, all in libnet80211.a.
- The slot reads are {132, 192, 196, 200, 204, 208, 212} only (18 events). There is no slot 96, no indexed read and no unbounded read.
- The only escape is `net80211_funcs_deinit` passing the table pointer to free.
- `net80211_softap_funcs_init` writes only 132 and 184–212.
- The other 16 archives have no events.

### ROM slot readers (`tools/slot66.py rom`, comment-free)

Seeds, both independent of objdump comments:
- full constant tracking (lui/auipc/addi/add), so anything that forms 0x3fcdf86c;
- an over-approximation: any `addi rd,rX,-1940` gives &table, and any `lw rd,-1940(rX)` gives the table pointer, whatever rX holds.

The analysis follows register copies, stack spills and table-pointer-plus-k arithmetic. It reports indexed or unbounded table reads and escapes.

| rev | slot-read events | slot-96 reads | indexed/unbounded |
|---|---|---|---|
| rev0 | 65 | 1: ROM `sta_input` 0x400444ae | 0 |
| rev3 | 66 | 1: ROM `sta_input` 0x40044cc8 | 0 |
| rev101 | 63 | 1: ROM `sta_input` 0x40046ad6 | 0 |

- The distinct-slot sets for rev0 and rev3 are identical to `rom-slot96.txt`. My rev101 set equals the proof's commented-seed set.
- My event totals differ slightly from review 56's 66/67/61/64 because of de-duplication. The slot-96 result is the same.
- The escapes are argument-register leftovers at indirect calls. These are in ROM `ieee80211_output_process`, `recycle_cache_eb`, `encap_esfbuf`, the `ampdu_dispatch*` functions, `ampdu_reorder`, and `sta_input` (rev0/rev101).
- There are also two over-approximation false positives: `boot_prepare` (&table to bss init) and three BT `r_llc_*` functions (rev3 -1940 seed).

**Base-agnostic cross-check** (`tools/lw96.py`):

Every `lw rd,96(any)` whose value is then called. In the Wi-Fi range only ROM `sta_input` remains. The other hits have unrelated bases:
- `rcGetSched` uses `pp_wdev_funcs`;
- `rom_set_chan_reg` uses a PHY struct (+1464);
- the hci vendor handler uses `r_ip_funcs_p`;
- `__retarget_lock_init` uses `syscall_table_ptr`.

So even if the table pointer reached a callee as an argument, no other function reads and calls slot 96.

### ROM `sta_input` is unreachable (`tools/romref66.py`)

Each revision's ROM `sta_input` range and the `__call_sta_input` stub (0x40001870) were checked for:
- direct jal/j/branch targets from outside both ranges;
- lui/auipc constant formation within 6 instructions;
- 32-bit words at any byte offset of every PROGBITS section (~392 KB per ROM).

The result is 0 direct, 0 const and 0 words in all three revisions. The positive control is the stub's own `j` into the body, which shows up when only the body range is checked.

On the flash and IDF side:
- `rom_sta_input = 0x40001870` (rom.ld:897) is referenced nowhere: in no pinned archive listing and in no IDF source/ld (the 0x40001870 hits are esp32c2 BLE). The usu-rf-uct hit is evidence text only.
- `sta_input = rom_sta_input` is commented out in eco3.ld:13, and so is eco7.ld:39.

This agrees with review 56 F2, re-derived.

### Mutation control (`mut-proof2.txt`)

I appended a synthetic function to a copy of the rev3 listing. It does:
- `lui 0x3fce0; addi -1940`;
- spills that to the stack and reloads it, then `lw 0(..)`;
- `addi 64`, `lw a3,32(a4)` (that is, table+96), `jalr a3`;
- `jal 0x40001870`.

slot66 reports `SLOT-READ 96` at the inner load. romref66 reports `DIRECT -> __call_sta_input`. Neither tool depends on comments.

## Text nits (non-blocking)

- **T1** (guarded-args table, `hostap_recv_mgmt` row). "and others (census.json)": census.json now lists only 0x34/0x686/0x68c for this body, with the rest withheld. Suggest "and withheld sites (counts in census.json)" so the pointer doesn't send readers to a file that won't show them.
- **T2** (decap step 4). The totals "66/67/61, and 64" are review 56's de-duplicated counts. Say that they are review 56's numbers (they are) and that only the slot-96 row is load-bearing. Optional.
- Optional (proof 1, step 1): the SoftAP-off stubs *replace* the weak bodies in a non-default build. That build then has no flash body at all, not only fewer callers.

## Held-site rule (counts only)

At db5244ed, `refresh/` has:
- no embargo labels;
- no held-site offsets;
- no held-body names.

`census.json` carries held material only as "withheld" counts. Of the 26 bodies the two proofs name (targets, callers and `net80211_funcs_init`), 0 are on the held-body list, and 4 have held sites. Neither proof names any of those held sites; the sites the proofs cite are entry tests and call offsets. One cited call offset lies inside a caller region that the held list covers. It is cited only as an NN call, with nothing about it described. I leave it to the coordinator whether that is acceptable. This review describes none of it, and the decap private site is not discussed.

## Reproduce (build host, ~/scratch/review-66)

    export PATH=~/.espressif/tools/riscv32-esp-elf/esp-15.2.0_20251204/riscv32-esp-elf/bin:$PATH
    python3 -I tools/census66.py <9 targets comma-separated> $ARS > census.txt
    tools/run-nn.sh                          # 22+3 call sites, plain and --plus -> nn-results.txt
    python3 -I tools/entry66.py bodies/body-<f>.dis <site>
    tools/run-slots.sh  (ROM: SPLIT=1 python3 -I tools/slot66.py rom rom/revN.dis)
    python3 -I tools/lw96.py rom/revN.dis
    python3 -I tools/romref66.py $ROMDIR/esp32c3_revN_rom.elf rom/revN.dis sta_input
    python3 -I tools/words66.py <retail elf> addr=name ...
    mutations: tools/mutate66.py (mut-proof1.txt), appended listing (mut-proof2.txt)

The outputs are in `results/`. The ROM and archive listings stay in `rom/` and `flash/` on the build host and are not copied (retail disassembly).
