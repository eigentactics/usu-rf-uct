<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# usu-rf-uct

Verified C reimplementations of vendor radio stacks, for hardware people already own.
The name is a pun on *usufruct*: the right to use and enjoy property that belongs to another.

The first targets are Espressif's prebuilt radio libraries for the **ESP32-C3** (RV32IMC) and
**ESP32-S3** (Xtensa LX7), as shipped with **ESP-IDF v6.1.1**: Wi-Fi (`libnet80211`, `libpp`,
`libcore`, `libmesh`, `libespnow`, `libsmartconfig`, `libwapi`), PHY and RF test (`libphy`,
`libbtbb`, `librftest`, `libbttestmode`), coexistence (`libcoexist`), the BLE controller
(`libbtdm_app`) and BLE mesh (`libble_mesh`). Each function body of each pinned archive is
rebuilt as C at the retail ABI, graded against the retail object code, and recorded in a
ledger with the strength of its evidence.

A third target has started: Silicon Labs' **RAIL** radio library on the **EFR32MG21**
(Arm M33), the chip in IKEA's STYRBAR remote, from Simplicity SDK 2025.6.1. It is an early
slice: a few functions and data tables, graded and relinked the same way (see the Status table
and `targets/efr32mg21/`).

**Bring your own SDK.** This repository contains no vendor binaries. Anything that must
come from the vendor (retail data objects, case pools, catalogs) is regenerated from your
own ESP-IDF or Simplicity SDK checkout, whose archives are checked against pinned SHA-256s first.

## Status

| Target | What works | Strength |
|---|---|---|
| ESP32-C3 | Reconstructed C for every body of 16 pinned archives; Wi-Fi, BLE controller and BLE mesh images link with no retail radio code or data sections. | All 8,321 ledger bodies pass their RV32 oracle. Public reduced receipts exist for all entries; 1,517 have committed raw per-body grading receipts, while 6,804 are explicitly marked historical and need regenerated case pools plus regrading for full public receipts (`ledger/README.md`). 2,283 are `whole` (a board run showed a real caller reaching the C, recorded in a reach receipt), 6,038 are `candidate` (board reach not yet shown). See below. |
| ESP32-C3 Rust pilot | 615 Wi-Fi bodies are implemented in pinned `no_std` Rust and graded as separate RV32IMC objects by the same differential oracle as the C. | 244 `candidate`, 570 `strong`, 45 `partial`, 371 `whole`; 484 link in the default selectable Rust firmware and 371 have Rust-specific board caller receipts. |
| ESP32-S3 | The C3 Wi-Fi MAC C (`libnet80211`, `libpp`, `libcore`) compiles for Xtensa and relinks into IDF apps; `libphy`/`libcoexist` bodies are graded by the Xtensa oracle. | Experimental: 367 S3 ledger entries, 125 `whole` (a board run reached the C from a verified call site) and 242 `candidate` (304 `strong`, 62 `fixture-held`, 1 `provisional`). See below. |
| EFR32MG21 (IKEA STYRBAR) | The [RAIL target](targets/efr32mg21/) has 195 reimplemented driver bodies. Cumulative Thread firmware tests reached radio HAL, PA, channel-control, timer, packet, FIFO and IEEE 802.15.4 replacements during startup, channel-25 scans and HTTP requests. | 1 `candidate`, 7 `fixture-held`, 188 `strong`, 194 `whole`. 8 data sections match the pinned objects and their firmware relinks, including the coherent 2.4 GHz channel config and shared metadata. |

The chips' mask ROMs stay in place. Some ledger bodies (982 on the C3) have copies in ROM
that a normal link uses instead of the C; that C runs only in the opt-in `C3_ROM_OVERRIDE`
build. The ledger marks them with `runs_from: rom`.

### Coverage and evidence (ESP32-C3, from `ledger/esp32c3.json`)

| Archive | Bodies | Whole | Candidate | `strong` | `partial` | `none` | `unreproduced` | `revoked` | Branch sites both ways |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| libnet80211 | 1,222 | 773 | 449 | 1,120 | 100 | 0 | 0 | 0 | 6,777 / 6,969 |
| libpp | 920 | 461 | 459 | 894 | 26 | 0 | 0 | 0 | 2,212 / 2,242 |
| libcore | 4 | 4 | 0 | 4 | 0 | 0 | 0 | 0 | 9 / 9 |
| libphy | 293 | 174 | 119 | 289 | 4 | 0 | 0 | 0 | 711 / 716 |
| libcoexist | 96 | 34 | 62 | 96 | 0 | 0 | 0 | 0 | 259 / 259 |
| libmesh | 560 | 185 | 375 | 235 | 291 | 0 | 31 | 3 | 3,715 / 6,256 |
| libespnow | 51 | 49 | 2 | 7 | 44 | 0 | 0 | 0 | 194 / 423 |
| libsmartconfig | 102 | 0 | 102 | 66 | 36 | 0 | 0 | 0 | 818 / 1,357 |
| libwapi | 42 | 0 | 42 | 27 | 15 | 0 | 0 | 0 | 131 / 158 |
| libbtbb | 35 | 0 | 35 | 35 | 0 | 0 | 0 | 0 | 11 / 11 |
| librftest | 218 | 0 | 218 | 202 | 16 | 0 | 0 | 0 | 768 / 792 |
| libbttestmode | 217 | 0 | 217 | 199 | 18 | 0 | 0 | 0 | 394 / 451 |
| libbtdm_app | 1,515 | 585 | 930 | 1,165 | 298 | 0 | 47 | 5 | 5,371 / 6,262 |
| libbtdm_app_flash | 1,539 | 0 | 1,539 | 973 | 522 | 44 | 0 | 0 | 4,296 / 6,342 |
| libble_mesh | 1,302 | 18 | 1,284 | 1,167 | 97 | 38 | 0 | 0 | 7,042 / 7,353 |
| libopenthread_br | 205 | 0 | 205 | 196 | 6 | 0 | 3 | 0 | 655 / 668 |
| **Total** | **8,321** | **2,283** | **6,038** | **6,675** | **1,473** | **82** | **81** | **8** | |

`whole` needs a reach receipt (`tools/reach-receipts/`, one per whole body: the image hash, the
observed caller, the workload and its result); `tools/reach_receipts.py check --without-evidence`
enforces that in tier 1. Until 2026-12-05 the ledger counted 8,198 bodies as whole, crediting a
link or an oracle pass as reach; 6,998 of them were demoted to `candidate` when that rule was made
mechanical. `candidate_class` says why a body is still a candidate (for example linked but not
shown reached, ROM-bound, not linked). The strength columns are the oracle grade and did not change.

The 2026-12-06 strength audit (`evidence/c3-strength-audit-01/`, `tools/strength_audit.py`) applied the
labels' own definitions mechanically. 17 `strong` bodies whose verifier exemption table excused branch
sites without a reviewed proof became `partial`, and 43 whose recorded grade does not reproduce on
today's oracle became `unreproduced`, 7 of which a bounded triage then found diverging from retail
(`revoked`, the fix queue); tier 1 keeps both from coming back (a strong body may not rest on
unproven exemptions, and the never-executed exemption count and the `unreproduced` count only go down).
It started from a board finding: a ROM-bound P-256 body graded on cases that never ran its loop hung
on the first real input (`r_bigHexInversion256`, since fixed and regraded).

Eight bodies are `revoked`: today's oracle shows their C diverging from retail. The three ROM-bound ones
(`r_hci_cmd_received`, `r_lld_scan_frm_eof_isr`, `r_llm_scan_start`) run the chip's mask ROM in every image, including
the ROM-override build, which no longer selects revoked bodies. The other five have no fallback that
keeps their archive out of the link (linking the retail body would put retail radio code back in), so
they still run as C in the images that link them: the BLE images for the two `libbtdm_app` bodies,
the ESP-WIFI-MESH peer image for the three `libmesh` ones. Until they are fixed, treat board results
from those images as covering this known-divergent C; tier 1 keeps this list equal to the ledger's.

Known-divergent C in the removal images: `r_lld_adv_pkt_rx_connect_ind_hack`, `f_llc_op_phy_upd_ind_handler`, `esp_mesh_best_effort_tx`, `esp_mesh_ap_list_update_invalid`, `mesh_select_parent`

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

Every S3 entry is graded on two independent emulators (xtemu and Unicorn's Xtensa port, which
agree on all of them). 125 are `whole`: a coverage build of our libphy and libcoexist on an
ESP32-S3 board reached each one's C from a real call site (a `call8`/`callx8` ending at the
recorded return address), under Wi-Fi traffic, RF calibration boots, TX power and channel changes
and BLE coexistence (`tools/reach-receipts/esp32s3/`); the rest are `candidate`. `strong` means every retail
mutation was caught or its survivor class was approved by a second reviewer. A **fixture-held**
entry was graded on a stored case search that still leaves retail mutation survivors without a
class, so it can never be `strong` until the fixture is fixed; `survivors-pending` waits on a
survivor review, `provisional` on an open silicon question. The ledger records each entry's
source bytes (`source_sha256`, `source_closure_sha256`); those files are published byte for byte
(`ledger/graded-verbatim.txt`), so the hashes bind what you read here. `source_kind` says who
wrote each source (worker, Claude writer, coordinator smoke or fix, or the C3 reconstruction).

**libphy hardware A/B (ab1, 2026-12-05; harness `targets/esp32s3/phy_ab/`, evidence not published).**
Two ESP32-S3 boards, each with its own AP on a different channel, ran 94 runs across five images:
retail, our strong libphy only, the experimental all-accepted libphy, and each of the two libphy
images combined with our libcoexist and Wi-Fi MAC. Strong libphy alone matched retail in regular
operation. Adding our MAC and libcoexist reproduced the known 3-5% throughput gap (larger on a busy
channel) and added 0.6 ms to Wi-Fi start with partial calibration; both are attributed to the
MAC/coexistence side, not the PHY. Of the two anomalies found:
- **Explained:** with strong libphy alone, a few stored calibration bytes (202, 370-378) were 1
  below retail's on one board. They are an analog RC-calibration reading taken about 100 µs after
  start; code placement shifts that moment by a few tens of µs, which moves the value by 1 LSB. It
  is not a defect in the C: the oracle has no notion of time, and every `strong` entry passes its
  stack-fill and arena-seed re-grading: all 287 at once on 2026-12-06, on both engines (17,434
  stack-fill and 17,142 arena-seed runs), published in reduced form in
  `ledger/esp32s3-fill-variants.json`. Every grade since runs those variants itself. The A/B report now compares those bytes
  as timing readings within ±1 of retail's pooled envelope.
- **Open, under investigation:** the experimental all-accepted libphy with our MAC and libcoexist
  lost host reachability for 40-60 s in 2 of 4 runs on one board, one of them after a 10 s idle.

| Strong libphy vs retail | Result |
|---|---|
| PHY start and calibration time | same (full and partial calibration, both boards) |
| TX power read-back at 2 / 6 / 10 dBm | exact |
| AP-side signal per TX power step | same |
| Channel-change (reassociation) times | same |
| Throughput | within retail's spread on one board; -1.6% on the other (unconfirmed) |
| Panics, unexpected resets, errors | none |

Each graded entry of both ledgers has a public receipt in `ledger/receipts/` (see
`ledger/README.md`); `tools/grade_receipts.py check` keeps them bound to the published sources.

## How a body is verified

1. **Differential oracle.** The retail body and the C candidate run side by side in an
   emulator on the same inputs: register arguments, memory arenas, and scripted callees.
   Return values, memory writes, preserved registers and the ordered sequence of calls
   (with their arguments) must match. RV32 bodies run under Unicorn
   (`oracle/rv32/verify.py`); Xtensa bodies run under `xtemu`, our own Python LX7 emulator,
   and are cross-checked on Unicorn's Xtensa port (`oracle/xtensa/`).
2. **Coverage.** Case sets come from searches that drive every retail conditional branch
   both ways (`branch_coverage`). A one-way site needs a reviewed infeasibility proof
   (`tools/infeasible_sites.json`), otherwise the grade is `partial`.
3. **Mutation gate.** Every retail body is mutated automatically (flipped branches, changed
   immediates, dropped stores). A case set that cannot tell a mutant from retail has a
   *survivor*.
4. **Survivor classes.** Each survivor is classified (for example equivalent, beyond the
   supported input domain, unobservable) and the class is approved by a reviewer other
   than the one who wrote the fixture (`oracle/xtensa/oracle/survivor-approvals.json`).
   A negative control (an empty body) must fail; if it passes, the grade is `none`.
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
| `oracle/rv32/`, `oracle/xtensa/` | The differential oracles, fixtures and case-search code; `regenerate-cases.py` and `case-manifest.json` |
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
behave exactly like Espressif's in every corner. All of this project's own radio tests ran
with conservative transmit caps (10 dBm, `CONFIG_ESP_PHY_MAX_WIFI_TX_POWER=10`, or lower);
keep a cap like that, use a channel you may legally use, and prefer shielded or
short-range setups for experiments.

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
  Inc.; each of these files carries Silicon Labs' copyright line and is marked as reconstructed.

See `NOTICE` for the details and the reasoning.
