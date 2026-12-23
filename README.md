<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# usu-rf-uct

C reimplementations of vendor radio stacks, graded function by function against the vendor's
object code, for hardware people already own.
The name is a pun on *usufruct*: the right to use and enjoy property that belongs to another.

The first targets are Espressif's prebuilt radio libraries for the **ESP32-C3** (RV32IMC) and
**ESP32-S3** (Xtensa LX7), as shipped with **ESP-IDF v6.1.1**: Wi-Fi (`libnet80211`, `libpp`,
`libcore`, `libmesh`, `libespnow`, `libsmartconfig`, `libwapi`), PHY and RF test (`libphy`,
`libbtbb`, `librftest`, `libbttestmode`), coexistence (`libcoexist`), the BLE controller
(`libbtdm_app` and its flash-only build `libbtdm_app_flash`), BLE mesh (`libble_mesh`) and the
OpenThread border-router library (`libopenthread_br`). On the C3, nearly every function body of
each pinned archive is rebuilt as C at the retail ABI and graded against the retail object code
(the Status table gives the exceptions). On the S3 that is done for `libphy` and `libcoexist` so
far; the S3 Wi-Fi MAC is the C3's C recompiled for Xtensa, and nothing grades that build per
function. Each graded body is recorded in a ledger with the strength of its evidence.

A third target is under way: Silicon Labs' **RAIL** radio library on the **EFR32MG21**
(Arm M33), the chip in IKEA's STYRBAR remote, from Simplicity SDK 2025.6.1. It covers 195 of the
driver archive's 1,234 function bodies and 8 small data sections so far. Its grades follow that
target's own rules, which are not the ESP32 ones (see the Status table, "Evidence (EFR32MG21)"
below and `targets/efr32mg21/`).

**Bring your own SDK.** This repository contains no vendor binaries. Anything that must
come from the vendor (retail data objects, case pools, catalogs) is regenerated from your
own ESP-IDF or Simplicity SDK checkout, whose archives are checked against pinned SHA-256s first.

## Status

| Target | What works | Strength |
|---|---|---|
| ESP32-C3 | Reconstructed C for the 17 pinned archives (16 libraries; `libble_mesh` is pinned in two build variants): 8,315 of their 8,353 function bodies have a ledger entry (8,321 entries, because six C++ constructor/destructor alias pairs are listed twice). The other 38 bodies, compiler-split fragments and one helper, have no entry or grade of their own. Wi-Fi, BLE controller (ROM+IRAM build) and BLE mesh images link with no retail radio code or data sections; the two flash-only BLE image variants do not compile from this tree at present (`docs/ble-workload.md`). | Every ledger entry carries a label from the RV32 oracle, and the labels are not all passes: besides `strong` and `partial` there are `none`, `unreproduced` and `revoked` bodies and a few with no measured strength (the table below counts them; `ledger/README.md` defines them). Most grades were re-run on today's oracle on 2026-12-07 and reproduced (`evidence/c3-reproduce-01`); the rest are labelled `unreproduced` or remain historical. Public reduced receipts exist for all entries; 6,840 have committed raw per-body grading receipts, while 1,481 are explicitly marked historical and need regenerated case pools plus regrading for full public receipts (`ledger/README.md`). 3,137 are `whole` (a board run showed a real caller reaching the C, recorded in a reach receipt; for ROM-bound bodies that run was an opt-in ROM-override build, see below), 4,167 are `candidate` (board reach not yet shown) and 983 are dead code (no ESP-IDF build of a C3 app can call them, so they can never be `whole`). See below. |
| ESP32-C3 Rust pilot | 618 Wi-Fi bodies are implemented in pinned `no_std` Rust and graded as separate RV32IMC objects by the same differential oracle as the C. | 244 `candidate`, 570 `strong`, 48 `partial`, 374 `whole`; 488 link in the default selectable Rust firmware and 374 have Rust-specific board caller receipts. |
| ESP32-S3 | `libphy`/`libcoexist` bodies are graded by the Xtensa oracle; the configuration the evidence covers is the retail Wi-Fi MAC with our `libcoexist` and the `strong` entries of our `libphy` ([deployment page](docs/esp32s3-deployment.md)). The C3 Wi-Fi MAC C (`libnet80211`, `libpp`, `libcore`) also compiles for Xtensa and relinks into IDF apps, but **do not ship our S3 Wi-Fi MAC**: nothing grades its S3 build per function, 9 port-glue bugs were found and fixed on 2026-12-06, and known C3-versus-S3 differences remain. | Experimental: 367 S3 ledger entries, 125 `whole` (a board run reached the C from a verified call site) and 242 `candidate`. By strength, over all 367: 304 `strong`, 62 `fixture-held`, 1 `provisional`. `libphy` has 289 bodies, 270 of them with an entry; `libcoexist` has 97, all with one. See below. |
| EFR32MG21 (IKEA STYRBAR) | The [RAIL target](targets/efr32mg21/) has 195 reimplemented driver bodies. Cumulative Thread firmware tests reached radio HAL, PA, channel-control, timer, packet, FIFO and IEEE 802.15.4 replacements during startup, channel-25 scans and HTTP requests. | 1 `candidate`, 7 `fixture-held`, 188 `strong`, 194 `whole`, of the driver archive's 1,234 bodies. On this target `strong` has its own definition and conditions (one emulator, sources by the fixture author, unpublished review verdicts for surviving mutants): see "Evidence (EFR32MG21)" below. 8 data sections match the pinned objects (342 bytes: the PA curves and the coherent 2.4 GHz channel descriptor, entry array and shared metadata); the modem tables they point at stay vendor data. |

The chips' mask ROMs stay in place. Some ledger bodies (982 on the C3) have copies in ROM
that a normal link uses instead of the C; that C runs only in the opt-in `C3_ROM_OVERRIDE`
build. The ledger marks them with `runs_from: rom`. On 2026-12-06, 487 of the 2,283 `whole` C3
bodies were of this kind: their reach receipts name only ROM-override runs, and a normal image
runs the ROM copy, not the C.

**Rust pilot, scope of the row above.** The Rust ports are graded by the same verifier as the C in
its normal mode. Strict-log mode, which the C entries record (`strict_logs`), is not run for them,
so their log output is not compared with retail's. RV32 grading has no mutation sweep: the
`mutation_sweep` of a Rust receipt is the single negative-control mutant. A body with no
conditional branch is `strong` once its cases match (185 of the `strong` ports on 2026-12-06).
The "link in the default firmware" and "board caller receipts" figures are not nested: the
receipts come from the evidence rounds' own images (`evidence/c3-rust-*`), the last of them a
traced workload build that links more ports than the default one, so linked ports can still be
`candidate` and a `whole` port need not be in the default image. `offchan_in_progress`, for
example, is `whole`, yet in a `C3_NET80211=rust` image that symbol is one of five platform
overrides and is owned by `libpp`'s `lmac.o` (`tools/audit_c3_net80211.py`).

### Coverage and evidence (ESP32-C3, from `ledger/esp32c3.json`)

| Archive | Bodies | Whole | Candidate | Dead code | `strong` | `partial` | `none` | `unreproduced` | `revoked` | Not in the default domain | Branch sites both ways |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| libnet80211 | 1,222 | 968 | 105 | 149 | 926 | 78 | 0 | 0 | 0 | 216 | 6,712 / 6,969 |
| libpp | 920 | 613 | 78 | 229 | 646 | 12 | 0 | 0 | 0 | 262 | 2,186 / 2,242 |
| libcore | 4 | 4 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 9 / 9 |
| libphy | 293 | 198 | 21 | 74 | 219 | 0 | 0 | 0 | 0 | 74 | 668 / 716 |
| libcoexist | 96 | 67 | 6 | 23 | 73 | 0 | 0 | 0 | 0 | 23 | 259 / 259 |
| libmesh | 560 | 272 | 257 | 29 | 115 | 375 | 0 | 41 | 0 | 29 | 2,998 / 6,256 |
| libespnow | 51 | 51 | 0 | 0 | 48 | 3 | 0 | 0 | 0 | 0 | 219 / 423 |
| libsmartconfig | 102 | 80 | 6 | 16 | 80 | 6 | 0 | 0 | 0 | 16 | 919 / 1,357 |
| libwapi | 42 | 37 | 5 | 0 | 37 | 0 | 0 | 0 | 0 | 5 | 140 / 158 |
| libbtbb | 35 | 22 | 0 | 13 | 22 | 0 | 0 | 0 | 0 | 13 | 11 / 11 |
| librftest | 218 | 47 | 23 | 148 | 70 | 2 | 0 | 1 | 0 | 145 | 768 / 792 |
| libbttestmode | 217 | 25 | 11 | 181 | 33 | 3 | 0 | 5 | 0 | 176 | 394 / 451 |
| libbtdm_app | 1,515 | 735 | 627 | 121 | 839 | 360 | 0 | 99 | 5 | 180 | 4,992 / 6,262 |
| libbtdm_app_flash | 1,539 | 0 | 1,539 | 0 | 91 | 79 | 53 | 1 | 0 | 1,315 | 3,893 / 6,342 |
| libble_mesh | 1,302 | 18 | 1,284 | 0 | 39 | 3 | 42 | 0 | 0 | 1,218 | 5,580 / 7,353 |
| libopenthread_br | 205 | 0 | 205 | 0 | 54 | 0 | 0 | 151 | 0 | 0 | 655 / 668 |
| **Total** | **8,321** | **3,137** | **4,167** | **983** | **3,296** | **921** | **95** | **298** | **5** | **3,672** | |

`strong` and `partial` count only bodies that have an in-domain caller. A body whose terminal
disposition (the evidence `dispositions*.json` files, `tools/c3_dispositions.py`) is
`no-c3-caller` (no ESP-IDF configuration calls it) or `disabled-by-esp-idf` (only non-default
Kconfig options reach it) keeps its graded strength in the ledger, but nothing in the default
domain runs it, so no strength is claimed for it here: when it grades `strong` or `partial` it is
counted in the "Not in the default domain" column instead (coordinator rulings, 2026-12-22).
`none`, `unreproduced` and `revoked` count every body.

"Dead code" (owner, 2026-12-23) counts the bodies taken out of `candidate` because no ESP-IDF build
of a C3 app can run them: their terminal disposition is `no-c3-caller` (no relocation in any pinned
archive, no ESP-IDF reference, not ROM-bound) or `superseded-by-esp-idf` (ESP-IDF's strong
definition replaces the weak retail one in every C3 image). They keep their ledger entry and oracle
grade, and can never become `whole`, so Whole + Candidate + Dead code is the archive's ledger bodies
less the few labelled `unverified`. Bodies that only a non-default Kconfig option reaches
(`disabled-by-esp-idf`) are not dead and stay `candidate`. Tier 1 fails if a `whole` body has a dead
disposition, since its reach receipt would contradict it.

`whole` needs a reach receipt (`tools/reach-receipts/`, one per whole body: the image hash, the
observed caller, the workload and its result); `tools/reach_receipts.py check --without-evidence`
enforces that in tier 1. Until 2026-12-05 the ledger counted 8,198 bodies as whole, crediting a
link or an oracle pass as reach; 6,998 of them were demoted to `candidate` when that rule was made
mechanical. `candidate_class` says why a body is still a candidate (for example linked but not
shown reached, ROM-bound, not linked). The strength columns are the oracle grade and did not change.

What the table does not show (counts at main `37e196ae`, 2026-12-22; the table itself is current):
- **`whole` says the C was reached, not that its grade stands.** 66 `whole` bodies are
  `unreproduced` and 3 `revoked`.
- **Published reach evidence.** 1,673 of the 2,873 reach receipts cite at least one file published
  under `evidence/` (1,082 of them under `evidence/c3-reach-NN/`); the other 1,200 cite only run
  records in the unpublished evidence archive.
- **Audit A-1222 (2026-12-22).** A spot-check of 30 recent strong promotions found arms credited on
  fixture values no screen labelled. The libphy, libsmartconfig, libmesh and libespnow screens were
  fixed and regraded, and reviews 70 and 75 settled the proofs: `set_rx_sense`, `mt_set_peer_rate_config`,
  `esp_smartconfig_start_local` and (on review 70's re-review of its construction) `mt_get_key_idx.constprop.0`
  are strong again; the other A-1222 strength holds stay until their
  bodies have in-domain witnesses or approved proofs (`evidence/c3-snowball-08/audit-a1222/`).
- **libphy argument screen (2026-12-22).** Cases whose arguments no default-build call site passes are
  now labelled and twinned at the callers' values (screen (ii), as in libmesh). 19 libphy entries
  went strong → partial. Review 73 then approved 7 of their sites as infeasible, which returned 5
  entries to strong, leaving 14 partial (`evidence/c3-snowball-08/phy-argscreen/`). The phy-sweep
  (same day) closed the rest: in-domain cases for 3 sites (`register_chipv7_phy` 0xa2, a modelled
  race; `ram2_rfpll_cap_correct` 0xc6/0xd4) and review 84's approval of 29 constant-argument sites,
  so no libphy entry is partial (`evidence/c3-snowball-08/libphy/sweep/`).
- **libphy pointer-field screen (2026-12-22).** The fields behind libphy pointer arguments are now
  screened from a writer census with values (phy_param, chip7_phy_init_ctrl, caller frames). Every
  phy_param field read through a pointer is unconstrained (init-data and calibration loaders); one
  caller-frame row is screened (`wr_rf_freq_mem`), with no ledger change
  (`evidence/c3-snowball-08/phy-ptrscreen/`).
- **libbtdm_app `strong` is pending the BT domain screen** (coordinator rulings, 2026-12-21/22).
  All three screens are now applied to every case:
  - screen (i), stub results (`evidence/c3-snowball-08/libbtdm_app/hook-audit/SCREEN-1.md`). Its
    twins come only from callee pairs that the ROM read/write-set census shows uncoupled;
  - screens (ii), caller arguments, and (iii), global writers
    (`evidence/c3-snowball-08/libbtdm_app/screen-2/SCREEN-2.md`);
  - a pointer-field screen over the objects callers pass in address arguments
    (`evidence/c3-snowball-08/libbtdm_app/ptrscreen/README.md`; two rows screened).

  Held bodies whose cases the screens would label carry a strength hold. Together the screens took
  libbtdm_app from 1,138 to 962 `strong`. The remaining `strong` libbtdm_app entries are not yet
  fully shown to rest on in-domain cases: heap fields, escaped objects and argument objects whose
  callers are unknown are not screened yet. After the screens, 7 fully two-way bodies whose every arm
  has a screen-unlabelled witness went partial → strong (coordinator ruling 2026-12-22), and review 87
  approved 16 constant-argument sites and review 91 14 guarded-argument sites, which made 11 and 4 more
  strong; in-domain hand cases for 10 case-debt sites then made 4 more strong
  (`evidence/c3-snowball-08/libbtdm_app/sweep/`).
- **Branch-free bodies.** 2,510 of the `strong` bodies have no conditional branch in retail, so
  the both-ways criterion is empty for them: `strong` there rests on the matching cases and the
  empty-body control alone. The last column sums only the entries that have branch sites.

The 2026-12-06 strength audit (`evidence/c3-strength-audit-01/`, `tools/strength_audit.py`) applied the
labels' own definitions mechanically. 17 `strong` bodies whose verifier exemption table excused branch
sites without a reviewed proof became `partial`, and 43 whose recorded grade does not reproduce on
today's oracle became `unreproduced`, 7 of which a bounded triage then found diverging from retail
(`revoked`, the fix queue); tier 1 keeps both from coming back (a strong body may not rest on
unproven exemptions, and the never-executed exemption count and the `unreproduced` count may not
rise above their recorded ceilings; the reproduction sweep below raised the `unreproduced` ceiling
as it labelled more entries).
It started from a board finding: a ROM-bound P-256 body graded on cases that never ran its loop hung
on the first real input (`r_bigHexInversion256`, since fixed and regraded).

The audit's reach was limited. It left out `libnet80211`, which the Rust lane re-graded
separately afterwards (three more `strong` bodies became `partial` there, and
`tools/strength_audit.py check` now covers that archive too). Its record holds oracle re-runs for
243 entries only: the 238 with "never executed" exemption sites and five `ecc_p256.o` bodies.
Every other entry kept the label of its recorded grade. A reproduction sweep has since re-graded every entry outside
`libnet80211` on today's oracle (`evidence/c3-reproduce-01/`), which is why the table's
`unreproduced` and `revoked` counts are higher than the audit's.

Five bodies are `revoked`: today's oracle shows their C diverging from retail. The three ROM-bound ones
(`r_hci_cmd_received`, `r_lld_scan_frm_eof_isr`, `r_llm_scan_start`) run the chip's mask ROM in every image, including
the ROM-override build, which no longer selects revoked bodies. The other two, both `libbtdm_app`, have no
fallback that keeps their archive out of the link (linking the retail body would put retail radio code back
in), so they still run as C in the BLE images that link them. Until they are fixed, treat board results
from those images as covering this known-divergent C; tier 1 keeps this list equal to the ledger's.
Two of the ROM-bound ones (`r_hci_cmd_received`, `r_llm_scan_start`) are still labelled `whole`, on
reach receipts from ROM-override builds made before they were revoked. Three `libmesh` bodies revoked on
2026-12-07 (`esp_mesh_best_effort_tx`, `esp_mesh_ap_list_update_invalid`, `mesh_select_parent`) are no
longer `revoked`: the 2026-12-20 libmesh regrades on domain-screened case pools (reviews 47 and 49,
`evidence/c3-snowball-08/screen-dyn/` and `label-realize-r47/`) graded them `partial`.

Known-divergent C in the removal images: `r_lld_adv_pkt_rx_connect_ind_hack`, `f_llc_op_phy_upd_ind_handler`

2 entries carry no strength (the board-only scan-record pilots `wifi_copy_ap_record` and
`wifi_get_ap_record_process`; none is `unmeasured` since strength-audit-01). `libpp`, `libnet80211`, `libcore` are the best-evidenced; `libphy`
and `libcoexist` were long treated as **selective** (only bodies with strong evidence or
codegen-identical cleanups are changed), and `libmesh`, `libespnow`, `libsmartconfig` and the
BLE flash controller still have many `partial` bodies. Read the labels before relying on a body;
`ledger/README.md` defines them.

### Evidence (ESP32-S3, from `ledger/esp32s3.json`)

| Archive | Entries | `strong` | `survivors-pending` | `provisional` | `fixture-held` | Whole |
|---|---:|---:|---:|---:|---:|---:|
| libphy | 270 | 207 | 0 | 1 | 62 | 91 |
| libcoexist | 97 | 97 | 0 | 0 | 0 | 34 |
| **Total** | **367** | **304** | **0** | **1** | **62** | **125** |

**Deployment: [docs/esp32s3-deployment.md](docs/esp32s3-deployment.md).** The configuration the
evidence covers is the retail Wi-Fi MAC and BLE with all of our `libcoexist` and only the `strong`
entries of our `libphy`. **Do not ship our S3 Wi-Fi MAC**: it is not recommended for deployment.

Every S3 entry is graded on two emulators: xtemu, our own Python interpreter, and our own fork of
Unicorn with QEMU's Xtensa target, which is not published yet. The ledger records them as agreeing
on every entry (`dual_engine: agree`). They are independent implementations for integer, memory
and register-window behaviour, not for floating point, and both run the same fixtures
([docs/unicorn-xtensa.md](docs/unicorn-xtensa.md)); until the fork is published, only the xtemu
half can be reproduced. 125 are `whole`: a coverage build of our libphy and libcoexist on an
ESP32-S3 board reached each one's C from a real call site (a `call8`/`callx8` ending at the
recorded return address), under Wi-Fi traffic, RF calibration boots, TX power and channel changes
and BLE coexistence (`tools/reach-receipts/esp32s3/`); the rest are `candidate`. `strong` means every retail
mutation was caught or its survivor class was approved by a session other than the one that
classified it (`oracle/xtensa/oracle/survivor-approvals.json`: on 2026-12-06 the integrator session
had approved 521 of the 698 survivors on `strong` entries and review subagents the other 177; all
are Claude sessions, and the review reports are not published). A **fixture-held**
entry was graded on a stored case search that still leaves retail mutation survivors without a
class, so it can never be `strong` until the fixture is fixed; `survivors-pending` waits on a
survivor review, `provisional` on an open silicon question. The ledger records each entry's
source bytes (`source_sha256`, `source_closure_sha256`); those files are published byte for byte
(`ledger/graded-verbatim.txt`), so the hashes bind what you read here. `source_kind` says who
wrote each source (worker, Claude writer, coordinator smoke or fix, or the C3 reconstruction).
Half of the `strong` sources were written by the author of the harness and fixtures: on
2026-12-06, 152 of the 304 `strong` entries (and 77 of the 125 `whole`) were coordinator smoke
sources, 92 came from the C3 reconstruction, 56 were written blind (20 worker, 36 Claude writer)
and 4 were coordinator fixes.

**libphy hardware A/B (ab1, 2026-12-05; harness `targets/esp32s3/phy_ab/`, evidence not published).**
Nothing in this paragraph or the table under it can be checked from this repository, except where
noted, and the images predate today's `strong` set (172 libphy entries were `strong` on 2026-12-05).
Two ESP32-S3 boards, each with its own AP on a different channel, ran 94 runs across five images:
retail, our strong libphy only, the experimental all-accepted libphy, and each of the two libphy
images combined with our libcoexist and Wi-Fi MAC. Strong libphy alone showed no difference from
retail in these runs. Adding our MAC and libcoexist reproduced the known 3-5% throughput gap (larger on a busy
channel) and added 0.6 ms to Wi-Fi start with partial calibration; both are attributed to the
MAC/coexistence side, not the PHY. Of the two anomalies found:
- **Explained, in our reading:** with strong libphy alone, a few stored calibration bytes (202,
  370-378) were 1 below retail's on one board. They are an analog RC-calibration reading taken about
  100 µs after start; code placement shifts that moment by a few tens of µs, which moves the value
  by 1 LSB. We read this as a timing effect, not a defect in the C, but the oracle has no notion of
  time and can neither confirm nor exclude it. What the oracle does show: every entry that is
  `strong` has an accepted stack-fill and arena-seed re-grade on both engines, published in reduced
  form in `ledger/esp32s3-fill-variants.json` (on 2026-12-06: 304 entries, 19,730 stack-fill and
  19,438 arena-seed runs, from a main run and supplements for entries promoted after it), and every
  grade since runs those variants itself. That re-grade does not catch every defect: the main run
  (`bb465736`) accepted all 287 entries that were `strong` at the time, among them `pwr_limit_force`
  and `wait_rfpll_cal_end`, which were revoked the same day for a wrong return value
  (`docs/esp32s3-result-policy-01.md`); `wait_rfpll_cal_end` was `strong` when this A/B ran. The A/B
  report now compares those bytes as timing readings within ±1 of retail's pooled envelope.
- **Closed 2026-12-06:** the experimental all-accepted libphy with our MAC and libcoexist
  lost host reachability for 40-60 s in 2 of 4 runs on one board, one of them after a 10 s idle.
  The cause was in our S3 MAC's port glue, not in libphy or libcoexist. In the published soaks
  (`evidence/s3-mac-dtim-01/`) images with our MAC failed 9 of 36 runs before the fixes and 0 of 24
  after, against 0 of 36 for retail. Our S3 MAC is still not recommended for deployment
  ([docs/esp32s3-deployment.md](docs/esp32s3-deployment.md)).

| Strong libphy vs retail, as observed in ab1 | Result |
|---|---|
| PHY start and calibration time | same (full and partial calibration, both boards) |
| TX power read-back at 2 / 6 / 10 dBm | exact |
| AP-side signal per TX power step | same |
| Channel-change (reassociation) times | same |
| Throughput | within retail's spread on one board; -1.6% on the other (unconfirmed) |
| Panics, unexpected resets, errors | none |

Of these rows, only the TX-power read-back has a published record, from the later reach runs on
one board (`evidence/s3-reach-01/`).

### Evidence (EFR32MG21, from `ledger/efr32mg21.json`)

The EFR32 labels follow that target's own rules (`ledger/README.md`,
`docs/efr32mg21-survivor-rules.md`). The counts below were taken at main `063c2982` (2026-12-06),
after the survivor review closed, with 188 bodies `strong` and 7 `fixture-held`.

- **Scope.** 195 of the 1,234 function bodies of the pinned RAIL driver archive have an entry.
- **Most `strong` bodies depend on review verdicts.** A body is `strong` when its fixture drives every
  declared branch site both ways, rejects an empty body, and every single-bit mutation of the
  retail body is either caught or excused by a recorded review verdict; `fixture-held` means some
  surviving mutants have no verdict yet. 36 of the 188 `strong` bodies catch every mutant. The
  other 152 have 2,023 surviving mutants (of 75,808 tried) that no fixture case tells from retail,
  each excused by a verdict in `ledger/efr32mg21-survivor-verdicts.json`. The 7 `fixture-held`
  bodies have 837 survivors without a verdict
  (`docs/efr32mg21-survivor-rules.md`, "Where the review stands").
- **The verdicts hold for one linked firmware:** the Secure-only, non-TrustZone STYRBAR Thread
  image, its callers and its configuration (`docs/efr32mg21-survivor-rules.md`, "Scope").
- **The review reports are not published.** The registry holds review ids and SHA-256 digests of
  the reports, and this repository does not say who the reviewers were.
- **Branch sites are declared by hand** in the fixture definitions (`oracle/armv8m/`) and nothing
  checks the list against the archive, so `branch_coverage` here is always N of N declared sites.
  Disassembling the 195 pinned bodies finds 423 conditional sites against 421 declared: two bodies
  each have one undeclared site.
- **One emulator.** Every grade ran on Unicorn's Arm M33 model alone; there is no second engine.
- **Every source was written by the fixture author** (`source_kind: oracle-author-pilot`); none
  comes from a blind or independent implementer.
- **Board reach** is 194 reach receipts from trace observations on a STYRBAR running Thread
  firmware (`evidence/efr32mg21/`); the raw debugger logs and firmware images are not published.
- **Data.** The 8 data sections are the MGM210L PA curves and the coherent 2.4 GHz channel
  descriptor, entry array and shared metadata, 342 bytes in all. They match the pinned objects in
  bytes and relocations. The modem tables and sequencer payload they point at stay vendor data.
  The byte-identical firmware relinks that `targets/efr32mg21/README.md` reports need the external
  STYRBAR firmware project and cannot be reproduced from this repository.

### Receipts

Each graded entry of the four ledgers has a public reduced receipt in `ledger/receipts/` (see
`ledger/README.md`); `tools/grade_receipts.py check` keeps them bound to the published sources.
A C3 receipt marked `historical` carries no grade fields (the status row counts them). The
strength and coverage it states are as of its generation, and where they differ from the ledger,
the ledger is authoritative.

## How a body is verified

1. **Differential oracle.** The retail body and the C candidate run side by side in an
   emulator on the same inputs: register arguments, memory arenas, and scripted callees.
   Return values, memory writes, preserved registers and the ordered sequence of calls
   (with their arguments) must match. RV32 bodies run under Unicorn
   (`oracle/rv32/verify.py`); Xtensa bodies run under `xtemu`, our own Python LX7 emulator,
   and are cross-checked on our own Unicorn fork with QEMU's Xtensa target, which is not
   published yet (`oracle/xtensa/`, `docs/unicorn-xtensa.md`); EFR32 bodies run under Unicorn's
   Arm M33 model alone (`oracle/armv8m/`).
2. **Coverage.** Case sets come from searches that try to drive every retail conditional branch
   both ways (`branch_coverage`). They do not always succeed: the C3 table above has the totals per
   archive, and at main `37e196ae` (2026-12-22) 78% of the measured C3 sites were recorded both ways
   (31,473 of 40,268). A one-way site needs a reviewed infeasibility proof
   (`tools/infeasible_sites.json`), otherwise the grade is `partial`. On the EFR32 the sites are
   declared by hand in the fixture definitions.
3. **Mutation gate (S3 and EFR32 only).** Every graded S3 and EFR32 retail body is mutated
   automatically (S3: flipped branches, changed immediates, dropped stores; EFR32: single-bit
   changes). A case set that cannot tell a mutant from retail has a *survivor*. C3 grades, C and
   Rust, have no mutation gate: RV32 grading runs the empty-body control and one hand-picked
   negative-control mutant per body. C3 mutation surveys were run for some archives (kill rates
   from 34% to 93% in the snapshot in `docs/bt-architecture.html`) and are not part of any label.
4. **Survivor classes (S3 and EFR32 only).** On the S3 each survivor is classified (for example
   equivalent, beyond the supported input domain, unobservable) and the class is approved by a
   session other than the one that classified it
   (`oracle/xtensa/oracle/survivor-approvals.json`). On the EFR32 each survivor needs an upheld
   review verdict (`ledger/efr32mg21-survivor-verdicts.json`). The review reports themselves are
   not published for either target. On every target a negative control (an empty body) must
   fail; if it passes, the grade is `none`.
5. **Hardware A/B.** Whole images are built twice, retail and reconstructed, and run as
   pairs on real boards: scans, association, SoftAP, HTTP/HTTPS, MQTT, OTA, ESP-NOW, BLE,
   BLE mesh, power save, coexistence. A body is `whole` (rather than `candidate`) only
   once a real caller on such a workload reaches the C, as shown by coverage instrumentation
   or a caller trace and recorded in its reach receipt. The harness is under `bench/`;
   the raw logs are not published because they contain other people's radio traffic.

Link audits (`tools/link_owners.py`, `tools/graded_built_audit.py`, `tools/data_verify.py`,
`tools/shadow_audit.py`) check that the final images own what the ledger says they own.

## Quickstart (bring your own SDK)

```sh
# 1. ESP-IDF v6.1.1 at the pinned commits, with every radio archive hash checked
sdk/fetch-and-verify.sh --fetch ~/esp/esp-idf      # or: IDF_PATH=... sdk/fetch-and-verify.sh
~/esp/esp-idf/install.sh esp32c3,esp32s3
. ~/esp/esp-idf/export.sh

# 2. Regenerate the retail data objects the C links against (from your SDK)
targets/esp32c3/gen/regen-data.py

# 3. Build and audit the C3 diagnostic image, retail and reconstructed
tools/check-wifi-workloads.sh

# 4. ESP32-S3: see targets/esp32s3/README.md
```

Checks and tests run in four tiers (`tools/check.sh`, defined in `docs/RELEASE.md`). Python
3.10 to 3.14 is supported (tested on 3.10, 3.12 and 3.14); the pinned dependencies are in
`requirements.txt` (`pyproject.toml` carries the same pins):

```sh
python3 -m pip install -r requirements.txt
tools/check.sh 1          # hermetic: privacy, SPDX, generator checks, dry-run planner, unit tests
. ~/esp/esp-idf/export.sh
tools/check.sh 2          # pinned SDK: archive pins, retail data, C3 builds and link audits, tests
tools/check.sh 3          # generated oracle data: Xtensa suite, pool-dependent RV32 tests
```

Tier 1 and 2 run in CI. A test that needs data this repository does not ship (generated case
pools and tables, or the private evidence archive) is skipped with its tier and the missing
file; `oracle/regenerate-cases.py --dry-run` shows what the case-pool rebuild would run.
**Tier 3 cannot yet reproduce the graded case pools:** the searches stop on time budgets, and a
clean-checkout regeneration produced from 39% to 99% of the graded cases per generator
(`docs/RELEASE.md`, "Tier 3 and the case pools"). The grades rest on the development pools,
which embed retail observations and are not published.

**Runtime dependency, installed separately: Unicorn.** The RV32 oracle and the Xtensa
cross-check import the `unicorn` Python module at run time. Unicorn is GPL-2.0 and is not
part of this repository; the Xtensa cross-check needs a Unicorn fork with an Xtensa target,
which is not published yet. [docs/unicorn-xtensa.md](docs/unicorn-xtensa.md) describes what it is
and what was done to it; until it is published, only the xtemu half of each S3 grade can be
reproduced from this repository. Tests that need Unicorn skip when it is absent. Whether combining a run of these tools with a GPL module
has consequences for you is a question this repository does not answer.

## Layout

| Path | What |
|---|---|
| `sdk/` | ESP-IDF v6.1.1 lock (commit and radio submodule commits), pinned archive SHA-256 lists, `fetch-and-verify.sh` |
| `targets/esp32c3/` | `baseline/` (the reconstructed C and the diagnostic IDF project), `candidates/`, `gen/` (regenerates retail data into `gen/data/`), `timer-app/` (the minimal platform app) |
| `targets/esp32s3/` | The Xtensa port: build, relink and ROM-shadow audit scripts, the patched ROM linker script, an example app |
| `targets/efr32mg21/` | The reconstructed RAIL driver C (`src/`) and the EFR32 notes; the pins are `sdk/simplicity-sdk.lock` and `sdk/efr32mg21-archives.sha256` |
| `oracle/rv32/`, `oracle/xtensa/`, `oracle/armv8m/` | The differential oracles, fixtures and case-search code; `regenerate-cases.py` and `case-manifest.json` |
| `tools/` | Build, link, data, regression and mutation tooling; tests (`tools/test_*.py`); the privacy checker |
| `bench/` | Hardware A/B harness and apps, power traces, RF debugging aids, channel policy |
| `ledger/` | Per-target replacement ledgers |
| `docs/` | Architecture and pipeline documents |

`tools/` also holds a few compatibility symlinks (`rv32-capacity`, `replacements.json`,
`app-ab`, ...) so that tools written against the development layout still resolve their paths.
The root-level `baseline` link does the same for one S3-graded source's include (`ledger/README.md`).

## Regulatory note

You are responsible for operating any radio within the rules where you are. Firmware built
from this repository is not certified, and reconstructed PHY and calibration code may not
behave exactly like Espressif's in every corner. The board runs published under `evidence/`
state transmit caps of 10 dBm or lower (`CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10` on the ESP32
boards). For the C3 reach rounds that cap is stated in the README only: their reduced run files
record the AP card's power, not the board's. Not every test ran capped: several earlier rigs and
runs used the ESP-IDF default of 20 dBm (`docs/boardq.md`, `bench/rf-debug/README.md`,
`bench/app-ab/README.md`), and `tools/check-wifi-workloads.sh` applies a cap only when
`C3_MAX_TX_POWER_DBM` is set. Keep a cap of 10 dBm or lower, use a channel you may legally use,
and prefer shielded or short-range setups for experiments.

## Licences

Three licences, by area. Every file states its licence: source files and documents in an SPDX
header, and files that cannot carry one (JSON, the licence texts, pinned hash lists, generated
lists, a placeholder certificate) in `REUSE.toml`. `tools/spdx_check.py` checks this in tier 1,
and the tree passes `reuse lint` (REUSE 3.3); the licence texts are also in `LICENSES/`.

- **Palladium Rule Public License v1.0** (`LICENSE`, `LicenseRef-Palladium-Rule-1.0`): our own
  tooling: the oracles, the A/B bench, build and audit scripts, the privacy checker, the SDK
  scripts, tests and the documents we wrote.
- **Apache-2.0** (`LICENSE-APACHE-2.0`): the reconstructed radio-stack C and its build glue,
  firmware apps, and everything derived from ESP-IDF. Files that transcribe retail code or
  data also carry Espressif's copyright line; they are listed in
  `NOTICE.d/espressif-derived.txt`.
- **Zlib** (`LICENSE-ZLIB`): the C reconstructed from Silicon Labs' RAIL library and MGM210L
  module data, under `targets/efr32mg21/src/`. RAIL is Zlib-licensed by Silicon Laboratories
  Inc.; each of these files carries Silicon Labs' copyright line, and all but one header
  (`timer-driver-node.h`) are marked as reconstructed.

See `NOTICE` for the details and the reasoning.
