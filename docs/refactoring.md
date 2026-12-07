<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Refactoring reconstructed libnet80211 sources

The 1,222 reconstructed bodies were written against raw RV32 disassembly, so
most of them address structures by byte offset. They can be rewritten for
clarity, but every edit must keep the retail behavior. Three checks, from
cheapest to most expensive, cover that.

## 1. Identical code (`codegen_diff.py`)

A cosmetic change (named fields instead of offsets, renamed locals, comments,
formatting) must compile to the same machine code. This compiles each changed
file under `baseline/` at the working tree and at a base revision with its exact
firmware command, then compares instructions, relocations and section
contents, ignoring debug info and compiler-local label numbers.

```sh
source ~/esp/esp-idf/export.sh
python3 -B tools/codegen_diff.py            # changed files vs HEAD
python3 -B tools/codegen_diff.py --base main~2 targets/esp32c3/baseline/main/rate_helpers/sta_input.c
```

It needs a configured build directory (default
`local/cumulative-check/removed`, made by `tools/check-wifi-workloads.sh`).
Identical code needs nothing further.

## 2. Retail re-grade (`regress.py`)

When the code changes, re-grade the function against the pinned retail body on
its fixture: return value, mutable memory, callee-saved registers and ordered
callbacks, plus the fixture's negative control.

```sh
python3 -B tools/regress.py --changed       # only sources that differ from HEAD
python3 -B tools/regress.py 'cnx_*'         # fnmatch over ledger keys
python3 -B tools/regress.py -j 12           # every graded body, ~2 min on 12 cores; needs the case pools (see below)
```

It dispatches each ledger entry to the verifier that knows it (rv32-capacity,
leaf-campaign, parallel-rate, parallel-channel, channel-policy, parallel-queue,
rate-negotiation). At main `063c2982` (2026-12-06) two early scan-record pilots
(`wifi_copy_ap_record`, `wifi_get_ap_record_process`) have no host grade and are
listed as board-only; the ledger does not credit their board evidence either
(`candidate`, `reach-unclear`). The other 1,220 `libnet80211.a` bodies were graded:
1,120 `strong` and 100 `partial` (branch sites excused only by the exemption
table). 1,213 of them were recorded as passing under `C3_STRICT_LOGS=1` with no
log difference (`--archive libnet80211.a`); the seven graded on 2026-12-06 had
no strict-log record. The README's coverage table has the current split.

These results were obtained on the development case pools, which are not
published; a regenerated pool is not the graded one (`docs/RELEASE.md`, "Tier 3
and the case pools"). 38 of the 1,222 bodies had published raw receipts at that
commit; a grade whose receipt is marked historical cannot be reproduced from
this tree.

Deliberate mutations it catches: a field offset off by one
(`wifi_set_rx_policy`), `<=` changed to `<` (`cnx_node_search`) and a dropped
`- 1` (`ieee80211_regdomain_max_chan`). During the first struct migration it
also caught a real misreading: `esp_wifi_sta_prof_is_rsn_internal` rewritten
to treat WAPI as RSN returned 1 where retail returns 0.

## 3. Board workload (`check-wifi-workloads.sh`)

Functions whose behavior depends on timing, hardware or real frames need the
paired retail/source board run. Optional workloads widen what it exercises:

| Variable | Effect |
|---|---|
| `C3_AP_PSK` | Host AP runs WPA2-CCMP with this PSK and the board joins it |
| `C3_SOFTAP_CLIENT=ON` + `C3_PROBE_PSK` | Host leaves its AP and joins the board's SoftAP as a WPA2 station |
| `C3_COVERAGE=ON` | Every reconstructed source is instrumented; the probe prints each entered function and its caller |
| `C3_EXTRA_WORKLOADS=ON` | Getters, modem power save, a background scan, disconnect/reconnect and a SoftAP deauth, printed deterministically |

`tools/coverage_report.py` maps a coverage log onto the ledger. The
probe waits for `WIFI_EVENT_STA_CONNECTED` before it stops the STA; earlier it
stopped in the auth state, so association (and the WPA2 handshake) only ran
when timing happened to allow it.

Coverage instrumentation changes timing. A first version of the hook scanned
the trace table on every call; with every source instrumented, the C SoftAP
then missed the host's auth frames after a full STA connection, which looked
like a reconstruction bug until the uninstrumented build passed. Keep the hook
constant-time, and confirm any coverage-only failure on a plain build.

## Bisecting a board failure (`hybrid_board.py`)

`tools/hybrid_board.py` builds a hybrid image that keeps chosen
`libnet80211.a` members (`--keep`, `--keep-all-but`) or single functions
(`--keep-function`) as retail code, drops the matching C sources, and runs the
SoftAP-client sequence once. Halve the member list until the failure follows a
member, then narrow to functions. Run the plain hybrid (`--keep` with nothing)
as a control first.

## Log fidelity

The RV32 oracles stub `wifi_log`, so by default they never compare log text or
values. Two checks cover that:

- `uv run --script tools/string_diff.py --build local/cumulative-check/removed --output local/string-diff.json`
  compares the string literals each function references with retail.
- `C3_STRICT_LOGS=1 python3 -B tools/regress.py` hooks `wifi_log` in both
  images and compares every call's format and decoded arguments. Failing
  receipts include both log traces.

`tools/fix_logs_from_traces.py` pairs retail and C log calls by position from
a strict report and swaps in the retail literals; rerun strict regress after
each round. `tools/restore_log_strings.py` does a weaker, static version
(one-to-one pairing by printf conversions) and its output needs review.

### libble_mesh (both builds)

`verify_ble_mesh.py` honours `C3_STRICT_LOGS=1`:

- standard `libble_mesh.a`: each `bt_mesh_lib_log_{error,warn,info,debug}(fmt, ...)`
  call is compared as (level, format text, decoded values); `bt_hex` is
  emulated (hex of the first 64 bytes), so a `%s` of its result compares the
  buffer.
- `log_compressed/libble_mesh.a`: the retail objects have no format text and
  call `ble_mesh_lib_compressed_out(level, index, argc, size_type[argc],
  arg[argc])` and `ble_mesh_lib_compressed_buf_out(level, index, buf_idx, buf,
  uint8_t len)`. The shared C logs through `bt_mesh_lib_log_*`, so the record
  compared is (level, values with `__func__` removed, hex buffers truncated to
  the uint8_t length), as `ble_log_compress.py` (not in this repository) builds it. Wording and the log
  index cannot be compared in this build; keep the C correct for the standard
  build.

`tools/mesh_log_sites.py` lists the retail log calls and formats per
function; `tools/restore_mesh_logs.py` pairs C calls with them statically
(by level, arity and .LC order), or from a strict report with
`--mark`/`--unmark` (a unique marker in every C format identifies the C call
behind each traced log; addr2line cannot, because -Os cross-jumps the
`log(X); return` tails). It copies only formats and function names: other
strings in a trace are runtime values the C must compute. Review every
batch: a fixture that reaches one arm of a selected format makes the trace
pass collapse the selection to a constant.

A second rig in radio range must also override `C3_SCAN_CHANNEL`,
`C3_AP_SSID`, `C3_AP_BSSID` and `C3_PROBE_SSID`.

## Struct layouts

- `targets/esp32c3/baseline/main/rate_helpers/net80211/ic.h` names the parts of `g_ic` that are
  known, pinned by `_Static_assert`. Files migrate one at a time: a file that
  includes the header uses `struct ieee80211com g_ic`, while unmigrated files
  keep `extern uint8_t g_ic[]`. Both refer to the same retail storage.
- `targets/esp32c3/baseline/main/rate_helpers/net80211/osi_funcs.h` defines the ESP32-C3
  `struct wifi_osi_funcs` jump table (`g_osi_funcs_p`), matching ESP-IDF v6.1.1
  `wifi_os_adapter.h` and pinned by `_Static_assert`. Files can replace raw
  `g_osi_funcs_p[offset / 4]` casts with `g_osi_funcs_p->_mutex_lock(...)`,
  `g_osi_funcs_p->_timer_disarm(...)`, `g_osi_funcs_p->_wifi_zalloc(...)`, etc.
- `targets/esp32c3/baseline/main/rate_helpers/net80211/chm.h` defines `struct chm_state`
  (`*g_chm`), covering all 21 `wl_chm.o` fields (channel op state, lock
  callback/priority, min/max timers, home/current channel, 14-entry channel
  table). All of `wl_chm.o` is migrated to `chm.h` + `osi_funcs.h`.
- `targets/esp32c3/baseline/main/rate_helpers/net80211/nvs.h` defines `struct wifi_nvs`
  (`*g_wifi_nvs`, 1484 bytes), mapping all 91 NVS items from
  `wifi_nvs_cfg_init()` plus `nvs_handle`.

`tools/structmap.py` recovers field maps (offset, width, signedness,
readers and writers) from the retail object code. It is the evidence base for
naming fields:

```sh
python3 -B tools/structmap.py --output local/structmap/retail.json
```

Name a field only with evidence: a single-purpose accessor, an ESP-IDF
consumer (`esp_wifi_driver.h`, `wpa_supplicant`), or a copy to or from a
documented structure. Leave the rest as `reserved_<offset>`.
