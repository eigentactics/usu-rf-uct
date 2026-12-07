<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 Rust libnet80211: safety architecture and divergence record

The owner's goal is a robust and secure Rust libnet80211 that plugs in at link time
(`C3_NET80211=retail|c|rust`). This page states what that claim rests on today, what is
measured, and what is not yet done. Reviewers should be able to check each line against a tool
in this repository.

## The rules (coordinator, 2026-12-06)

- **Match retail on its defined input domain.** Every port passes the RV32 differential oracle in
  its normal mode, with its negative control: one empty-body mutant per body, caught. No verifier is
  relaxed for Rust. Strict-log mode, which most C entries record, is **not yet run for Rust** as a gate. A
  2026-12-06 audit regrade found three ports whose log output differed from retail.
  `addba_response_txcb` (shortened format, no BSSID arguments) now logs as retail does and passes
  strict mode. Two stay open: `get_channel_max_bandwidth` omits retail's "rd is null" log (the fix is
  written, but the port is `whole` and its reach receipt binds the object a board run observed, so
  it waits for the next board batch); and `scan_add_ssid_do.constprop.0` logs one generic message
  where retail uses specific security-classification formats.
- **Where retail is memory-unsafe on malformed input, Rust is safe instead.** Out-of-bounds reads
  and writes, and overflow, are examples. Each such case is a *named security divergence*, with:
  - a witness input showing retail's unsafe behaviour;
  - a test of the Rust behaviour.

  It is graded as a divergence, never as a match.
- **No panics in shipped code** (checked on every tier-2 archive build). The goal beyond that is
  `unsafe` confined to a documented ABI boundary per member, and input-facing code linted against
  panicking indexing, unchecked arithmetic and unwraps. That is not yet true of most of the crate:
  see the unsafe posture and the Clippy sweep below.

## What is enforced now

| Property | Tool | When |
|---|---|---|
| The shipped `libnet80211_rust.a` is the graded bytes | the archive build rebuilds every port with `--expect-object-sha256` (`tools/net80211.cmake`) | tier 2 |
| No panic machinery in the shipped archive | `tools/audit_c3_net80211.py`: no symbol naming `panic`, `unwrap_failed`, `slice_index_fail` or `bounds_check`, across all 614 objects (built with `overflow-checks=on`, `panic=abort`) | tier 2 |
| Every libnet80211 body comes from the selected implementation; no retail section survives | `tools/audit_c3_net80211.py` | tier 2 |
| The `unsafe` documentation and lint posture only improves | `tools/rust_safety_audit.py check` against `targets/esp32c3/rust/safety-baseline.json` | tier 1 |
| Clippy findings across every `port_name` cfg only go down; declared denies hold | `tools/rust_clippy_audit.py check` against `targets/esp32c3/rust/clippy-baseline.json` (below) | wherever the pinned toolchain has clippy (`_needs` kind `clippy`, tier 2) |
| Rust ports are robust on malformed frames beside retail | `oracle/rv32/fuzz_rust.py` (below) | campaigns on a build host; not a gate yet |

### Unsafe posture (baseline 2026-12-06)

`python3 -B tools/rust_safety_audit.py report` counts each module's `unsafe {` blocks. It counts
a block as undocumented when no `// SAFETY:` comment is within the four lines above it.

- At the baseline, **4,049 of 4,215 blocks were undocumented** (4,049 of 4,395 on 2026-12-06,
  after the station ports).
- 12 small modules were fully documented and carried all three input-path denies
  (`clippy::arithmetic_side_effects`, `clippy::indexing_slicing`, `clippy::unwrap_used`); 13
  today, with `ieee80211_sta_rx.rs`. Three more carry the denies with undocumented blocks left:
  `ieee80211_crypto.rs` (1), `ieee80211_input.rs` (3) and `ieee80211_timer.rs` (34).
- `lib.rs`, which holds most ports, declares no input-path deny.
- Most undocumented blocks are in:
  - `lib.rs` (2,973);
  - `ieee80211_ht_member.rs` (445);
  - `wl_offchan.rs` (205);
  - `ieee80211_sta_member.rs` (150);
  - `ieee80211_nvs_member.rs` (97).

The ratchet makes those numbers monotone:
- a module may not gain undocumented blocks or lose a deny;
- a new module must start fully documented with all three denies.

Migration is incremental, input-facing members first.

### Clippy sweep (baseline 2026-12-06)

A `#![deny(clippy::…)]` is only checked when Clippy runs, and one `cargo clippy` sees one
`port_name` cfg. `tools/rust_clippy_audit.py` runs clippy-driver once per port (618 runs, a few
seconds on a build host) with the graded build's crate flags plus the panic and input-path lints as
warnings. A site seen under several cfgs counts once. `dead_code`, `unused_imports` and
`unused_macros` are left out: whether an item is used depends on the active cfg.

- **No panic sources.** No `panic!`, `unwrap`, `expect`, `unreachable!`, `todo!` or
  `unimplemented!` anywhere in the crate.
- **One declared-deny violation, fixed.** `ieee80211_action_vendor.rs` denies
  `arithmetic_side_effects` but had `i32::from(length) + 1`. It cannot overflow (a u8 plus one);
  it is now `wrapping_add(1)`. All 614 objects still rebuild to their ledger hashes.
- **48 `not_unsafe_ptr_arg_deref` (error), fixed.** 33 safe `extern "C"` entry points in `lib.rs`
  passed raw-pointer arguments into unsafe calls, and 33 ports failed Clippy on them. The C ABI
  forces the raw pointers, so each is now `pub unsafe extern "C" fn` with a `# Safety` contract
  (every pointer argument meets the retail body's contract). Rust code reaches these symbols only
  through `extern` declarations, so no call site changed. All 614 objects still rebuild to their
  ledger hashes, every grade reproduces, and no port fails Clippy.
- **252 `missing_safety_doc`**, all in `lib.rs`: the same documentation debt the unsafe ratchet
  counts.
- **132 `arithmetic_side_effects`** (lib.rs 104, HT 20, station 6, NVS 1, FTM 1) and
  **5 `indexing_slicing`** (lib.rs 3, NVS 2), in modules that do not yet declare those denies.
  `overflow-checks=on` and the archive audit's zero panic symbols mean none of them compiles to a
  panic path, but each needs its intent stated.
- **45 `clashing_extern_declarations`**: one extern symbol declared with different signatures in
  different modules, an ABI hazard to reconcile.

The ratchet fails if any (module, lint) count rises, if more ports fail Clippy, or if a new module
has any panic-source, input-path or error-level finding. Every module is listed, clean ones at zero.

## Robustness fuzzing on the exact graded objects

`oracle/rv32/fuzz_rust.py` runs a port's graded RV32 object, the bytes the archive ships, beside
the pinned retail body. Both run in the verifier's Unicorn machines. Unmapped memory there is a
hard fault, so out-of-bounds reads outside the emulated regions are detected, not hidden.

**Inputs.** They start from the port's own fixture cases. Mutations touch:
- the bytes each case writes: frames, IEs and records;
- the non-pointer arguments of the catalog prototype.

Pointer fields are typed from the seed cases (any seed storing an address in or near a mapped
region). They are never byte-mutated, only set to NULL. A garbage pointer is not something a
peer can send.

**Scopes.** Every finding is counted in one of three scopes:
- `frame`: only non-pointer bytes were mutated;
- `null-pointer`: a pointer field was also set to NULL;
- `arguments`: an integer argument was also mutated. These are caller-contract cases.

**Classes.**

| Class | Meaning | Action |
|---|---|---|
| `rust-fault` | Rust faults where retail does not | a defect: fix the port |
| `matched-fault` | both fault just past the arena | retail overrun candidate: a divergence-record entry once the field is shown peer-controlled |
| `matched-wild` | both fault at a wild address within a page of a fixture region (arena, code, stack) | almost always record state the seed never set up: triage only |
| `matched-null` | both fault in the null page (a null pointer plus a small offset) | reported separately |
| `needs-triage` | both fault at a wild address farther than a page from every fixture region | not assumed to be fixture noise: triage each (rule of 2026-12-06, `oracle/rv32/fuzz_triage.py`) |
| `retail-fault` | retail faults, Rust does not | an existing divergence in Rust's favour: record it |
| `differs` | both return, but results differ | in domain: port bug; beyond it: named divergence |
| `rust-extra-read` | Rust reads outside the written bytes where retail does not | an eager overread: fix |
| `stray-read` | retail reads background bytes the case never wrote | fixture coverage note |

### Campaign 3 (2026-12-06; 41 receive-side ports; 120 s each; 17.4 M inputs)

The ports covered:
- IE and frame parsers: RSN, WPA, WAPI, HT capability, WME, action, beacon, scan beacon,
  HT 20/40 coexistence, OWE operating class, hidden-SSID check, FTM;
- element search;
- action receive: generic, vendor, ESP-NOW, the block-ack trio, SA query, off-channel;
- RFID;
- decap for WEP, TKIP, CCMP, GCMP and SMS4, and the generic decap;
- CCMP, CMAC and GMAC decrypt, and ESP-NOW decrypt;
- CSA, cipher selectors, and the STA/AP receive callbacks.

**Results.**
- **No `rust-fault` in the `frame` or `null-pointer` scope**, on any of the 41 ports. In the
  `arguments` scope a 60 s seed-1 re-run (claims audit, 2026-12-06) finds `rust-fault` in
  `ccmp_decap` (1), `gcmp_decap` (2) and `tkip_decap` (1), and `differs` in those three and
  `sms4_decap` and `ieee80211_decap`. See the triage table: every one is outside the callers'
  argument domain, and an in-domain sweep finds no difference. The campaign's own reports are not
  published.
- **Two port-fidelity defects found and fixed**, by the `differs` class:
  - `ieee80211_parse_wapi`, reachable from a peer's element length;
  - `scan_parse_ht2040_coex`, a state-word width mismatch.

  The differential oracle's fixed cases had missed both.
- The element-search family (`ieee80211_find_elem`, `_find_ie`, `_find_elem_match`) is clean
  under frame mutation: 0.6–0.9 M inputs each, no fault and no overread.
- The cipher selectors, SA query, RFID, off-channel and block-ack receive paths are clean.

**Triage.**

| Port | Class (frame scope) | Status |
|---|---|---|
| `ccmp_decap`, `gcmp_decap`, `tkip_decap`, `sms4_decap`, `ieee80211_ccmp_decrypt` | `matched-fault` | The driving byte (arena 0x865) feeds the fixture's TID stub. Real `ieee80211_gettid` returns at most 15, so this is out of domain, not a frame overrun. The fixture field needs typing before these counts mean anything. |
| `ftm_parse_data` | `matched-fault` at the arena end | A length word in the parsed record drives the read. To do: show whether a peer controls it. |
| `ieee80211_crypto_aes_128_cmac_decrypt`, `ieee80211_crypto_gmac_decrypt` | `matched-fault` | Mutated record bytes produce an offset. To do: frame field or caller metadata? |
| `ieee80211_parse_beacon` | `matched-fault` just past the arena; `retail-fault` with a NULL record | **Triaged.** Every overrun is driven by `rx+0x16`, the receive descriptor's frame length, set above the buffer the fixture wrote. The driver sets this field from the received buffer, so it is a driver-contract field, not peer input. Mutating the beacon's IE bytes alone never faulted. The NULL-record `retail-fault` is still open. |
| `ieee80211_recv_action` | `retail-fault`, `matched-wild` | **Triaged: out of domain.** Driven by arena 0x3a04–0x3a07, a slot of the static block-ack receive action table. Retail jumps through the corrupted code pointer and loops. Static tables are not peer input; the fixture's table words need pointer typing. |
| `scan_parse_beacon`, `sta_rx_csa` | `retail-fault` (null-pointer scope only) | Retail dereferences a record pointer the fuzzer set to NULL, and Rust does not. That's a caller-state case, not peer input. To confirm per field before any entry. |
| `scan_parse_ht2040_coex` | `differs` | **Port defect, fixed.** Retail compares the whole 32-bit station state word at `sta+0x98` with 5 (`lw`), but the port read one byte. With nonzero upper bytes, retail returned early and the port went on to update `bss+0x2e0`. Valid states have zero upper bytes, so the graded domain never exposed it. Now a 32-bit read; regraded and accepted; a 60 s re-fuzz shows no difference. |
| `ieee80211_parse_wapi` | `differs` | **Port defect, fixed (peer-reachable).** Retail passes the WAPI parser `zext.b(len + 2)` but the notify callback the untruncated `len + 2`. The port passed the byte-wrapped value to both, so a peer-sent element with length 254 or 255 gave notify 0 or 1 instead of 256 or 257. The C reconstruction was already right. Fixed, regraded and accepted; a 60 s re-fuzz shows no difference. The fixture hole is closed: see Fuzzer-found oracle cases. |
| `ieee80211_parse_rsn` | `differs` | Driven by arena 0x8c4–0x8c6, which looks like configuration state, not frame bytes. To classify. |
| `ieee80211_recv_action_vendor_esp_now` | `rust-extra-read` | **Port overread, fixed; first named divergence.** The port read each element's length before its ID, so with one byte left it read one past the frame where retail did not. Retail itself reads that byte when the last byte is a lone ID 221: see `DIV-recv_action_vendor_esp_now-1` below. The port now rejects first. Regraded and accepted; a 60 s re-fuzz shows no overread. |
| `ccmp_decap`, `gcmp_decap`, `tkip_decap` (and `differs` in these, `sms4_decap`, `ieee80211_decap`) | `rust-fault`, `differs` (arguments scope) | **Out of domain; closed (2026-12-06).** Found by the claims audit's 60 s re-run. Every example examined has a header-length argument no caller passes: at least 0xffff for the cipher decaps, below 24 for `ieee80211_decap` (all 20 kept of its 5,747). In the faulting examples the receive descriptor pointer is also null; masked to 16 bits, both bodies fault at the same wild address. An in-domain sweep agrees: every seed case and every valid 802.11 header length (24 to 36, even), and for `ieee80211_decap` frame lengths up to 1,600 bytes past the header (about 54,000 combinations), gives no `rust-fault`, `differs` or extra read in any of the five ports. |

## Fuzzer-found oracle cases

Every fuzz or review finding that exposes a fixture hole becomes a permanent oracle case, so the
differential oracle itself would catch the defect again, without the fuzzer:
- `oracle/rv32/fuzz_cases/<target>.json` holds sparse byte diffs on the target's own fixture
  cases, each with its origin;
- `targets.cases()` appends them after the family's cases, for every grade, C or Rust;
- `oracle/rv32/fuzz_cases.py` adds cases by hand or straight from a `fuzz_rust.py` report.

| Target | Cases | Origin | Proof |
|---|---:|---|---|
| `ieee80211_parse_wapi` | 21 | campaign 3 `differs`: WAPI element length 253, 254 and 255, on every base case whose profile points at the frame and sets the WAPI callbacks (case 1 leaves them unset, so it is excluded) | The pre-fix Rust object (`865dc42e…`) is now rejected: case 22, the notify-callback trace differs. The fixed object and the C reconstruction are accepted, 30 cases each. |
| `scan_parse_ht2040_coex` | 20 | campaign 3 `differs`: station state word 0x105, 0xff05, 0x10005 and 0x80000005 on every base case in the RUN state | The pre-fix Rust object (`06a3306a…`) is now rejected: case 10, the arena and the log trace differ. The fixed object and the C reconstruction are accepted, 26 cases. |
| `scan_parse_beacon` | 2 | independent cross-model review (F-01): an OWE transition element of length 11 whose SSID length is 0xf6 or 0xff | The port checked the bound in 8 bits, so 246 to 255 wrapped and it read past the element; retail rejects the element. Fixed (32-bit bound). The previous object differs on both cases; the fixed object and the C reconstruction are accepted (1,537 cases). |
| `ieee80211_parse_rsn` | 4 | independent cross-model review (F-02): SAE-EXT-KEY or FT-SAE (802.11r on) offered together with SAE, plus campaign 3's untriaged `0x8c4` row | The port fell through to plain SAE; retail keeps the SAE-EXT-KEY or FT-SAE selection. Fixed. The previous object differs on all four; the fixed object and the C are accepted (125 cases), and the reviewer's 24,192-input AKM sweep finds no difference. |
| `ieee80211_regdomain_update` | 2 | independent cross-model review (F-03): a Country element of length 0 | Retail handles it without reading past the element (the triplet count is a byte); the port kept a negative count and read on. Fixed. Not reachable from a frame today: the beacon parser drops short Country elements. The previous object differs on both; the fixed object and the C are accepted (39 cases). |
| `ieee80211_parse_rsn` | 1 | campaign 3 re-run, `differs` (2026-12-06): an RSN element whose AKM count is 0 with nothing after it, with the profile's AKM word preset | Retail leaves the profile's AKM mask unchanged on that path; the port stored 0. Fixed. The previous object differs; the fixed object and the C are accepted (126 cases). |

## Divergence record

Entries live in `targets/esp32c3/rust/divergences.json`. `oracle/rv32/rust_divergences.py check`
replays each witness on the pinned retail body and on the port rebuilt to its graded object hash.
`tools/test_c3_rust_divergences.py` checks the record in tier 1. It runs the replay wherever the
oracle's generated tables exist (tier 3, `_needs.py`), as grading does.

| Id | Port | Retail behaviour (witness) | Rust behaviour | Peer-reachable |
|---|---|---|---|---|
| `DIV-recv_action_vendor_esp_now-1` | `ieee80211_recv_action_vendor_esp_now` | An ESP-NOW vendor action frame whose last byte is a lone element ID 221. Retail reads that element's length one byte past the frame end (witness: fixture case 18, element ID 0xdd at body+8 and as the last byte; retail reads `end`). It then always rejects, since `length + 1 >= 1 >= remaining`. | Rejects with the same result (0x306a) without reading past the frame. | yes |

The return value and memory are identical on every input. The divergence is only the
out-of-bounds read, so the differential oracle grades the port as a match. The record states the
difference, and the replay proves the read still happens in retail and never in Rust.

The format for each entry:

- **Name:** `DIV-<port>-<n>`.
- **Retail witness:** the input (arguments plus arena writes) and retail's faulting address.
- **Rust behaviour:** what the port returns instead. It must be safe, and the domain test must
  still match retail.
- **Test:** a fixture case marked beyond-domain (`domain_label.py`) that the verifier runs on
  both bodies, and that expects the named difference.
- **Grade:** `divergence`, never `match`.

## Not yet done

- Fuzzing is a campaign tool, not a gate. A short, fixed-seed smoke run per input-facing port
  could join tier 2 once the open triage is closed.
- The 45 clashing extern declarations (Clippy sweep above).
- Migrating `lib.rs` and the large member modules to documented ABI boundaries.
