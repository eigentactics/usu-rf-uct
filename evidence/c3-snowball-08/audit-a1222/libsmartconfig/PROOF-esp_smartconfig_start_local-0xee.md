<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# esp_smartconfig_start_local 0xee is always taken in domain (documented precondition)

**Status: REJECTED** by review 75 (2026-12-22, item 1; coordinator ruling the same day). §1's "only entry"
is false: `sc_smartconfig_restart_local` (Wi-Fi task; reached from scan-done, channel time-outs and
init failures) calls `esp_smartconfig_internal_stop` (result ignored) and then
`esp_smartconfig_internal_start`. When the stop's IPC `malloc(24)` fails (in domain), `esp_smartconfig_stop_local`
never runs, `smartconfig_get_status` returns 1 and 0xee falls through. The documented precondition binds
the app, not the library's own restart. The site now has an in-domain witness instead (a status-1 twin of
wave49 case 16; `targets._W49_PRECONDITIONS`), and this proof is withdrawn. The text below is kept for the
record.

Author: a1222-sc (A-1222 fix fan-out), 2026-12-22; revised after review 70 (CHANGES) on the coordinator's
ruling of 2026-12-22 ("active" lasts until `esp_smartconfig_stop_local` actually runs). **Pending
re-review** of this revision. Archive: the
pinned C3 `libsmartconfig.a`, member `sc_sniffer.o`. Audit A-1222 DOUBT on finding 1, coordinator ruling
2026-12-22: "Documented API preconditions bound the domain: calling esp_smartconfig_start while a run
is active … is out of domain."

## Claim

| Site | Outcome claimed unreachable in domain |
|---|---|
| `esp_smartconfig_start_local` 0xee (branch on a0 zero) | the fall-through to 0xf0 (smartconfig_get_status() != 0) |

The fall-through leads into the "already started" log path and returns -1. Its own class A and B
logging guards, 0xf6 and 0xfc, are already approved one-way sites.

## 1. The only entry is esp_smartconfig_start

- `esp_smartconfig_start_local` has one reference in the 17 pinned archives:
  `esp_smartconfig_internal_start` (`sc_sniffer.o` 0x2/0x8 `lui`/`mv`). It passes the function to
  `esp_wifi_ipc_internal`, so the body runs in the Wi-Fi task.
- `esp_smartconfig_internal_start` is declared only in `esp_private/wifi.h`. ESP-IDF calls it only
  from `esp_smartconfig_start` (`components/esp_wifi/src/smartconfig.c:52`).
- So the entry state is that of an app's `esp_smartconfig_start()` call.

`esp_smartconfig.h` lines 74-75, `@attention 2`: "Can not call esp_smartconfig_start twice before it
finish, please call esp_smartconfig_stop first." The coordinator's rulings of 2026-12-22 (audit A-1222
and review 70) define the premise this proof uses:

> **Premise R.** A smartconfig run is *active* from an `esp_smartconfig_start_local` execution that
> reached 0x230 until the next execution of `esp_smartconfig_stop_local`. An `esp_smartconfig_start`
> while a run is active is out of domain, including after an `esp_smartconfig_stop` call that returned
> without `esp_smartconfig_stop_local` running (review 70: `esp_wifi_ipc_internal` returns
> ESP_ERR_NO_MEM when its malloc fails, or returns early when `wifi_init_completed()` is false).

So an in-domain start that follows a start reaching 0x230 also follows an `esp_smartconfig_stop_local`
execution after it. (The earlier version of this section derived that from "the app called
`esp_smartconfig_stop`", which does not follow: review 70.)

## 2. smartconfig_get_status() != 0 needs SnifGlob+17 != 0

`smartconfig_get_status` (`sc_sniffer.o`), with a5 = `&SnifGlob` (`.LANCHOR1`):
- 0x8 loads the word at +20.
  - If it is 0, 0xc/0x10 test the byte at +17. If that byte is 0, the function goes to 0xc6 and
    returns a0 = 0.
  - If the word is non-zero, `.L275` (0x4c) returns 0 (0xc0) unless the word is 1 and the byte at +17
    is non-zero (0x52/0x56).
- Every non-zero result therefore needs the byte at +17 to be non-zero.

## 3. Writers of SnifGlob+16..+17

The method is that of `PROOF-snifglob-state.md`:
- review 29's `nvsscan.py`, with the object range set to 16..18;
- over every libsmartconfig member;
- `SnifGlob` aliased, plus `.LANCHOR1` in `sc_sniffer.o`;
- the callees that receive `&SnifGlob` (`TOUCH_Deal_with`, `KISS_Deal_with`, `sc_pack_handle`,
  `TOUCH_Find_sync_ht20`) scanned seeded.

`PROOF-snifglob-state.md` §1 shows that only libsmartconfig members reference the symbol. The scan
reports no bulk write, no unknown-offset store and no seeded hit. Every store over +16..+17:

| Writer | Store | Bytes +16, +17 after |
|---|---|---|
| `esp_smartconfig_start_local` 0x1ac | halfword store of 0 at +16 | 0, 0 |
| `esp_smartconfig_start_local` 0x230 | byte store at +17 of 1 (set at 0x22e) | -, 1 |
| `esp_smartconfig_stop_local` 0xf2 | halfword store at +16 of 1 (set at 0xf0) | 1, 0 |
| `esp_smartconfig_stop_local` 0x1ca | halfword store at +16 of the word at +20 = 1 (loaded at 0x1c6) | 1, 0 |
| `esp_smartconfig_stop_local` 0x292 | halfword store at +16 of 1 (set at 0x1c4) | 1, 0 |
| `esp_smartconfig_stop_local` 0x368 | halfword store at +16 of 1 (set at 0x1c4) | 1, 0 |

The byte at +17 is 0 at boot (`.bss`). The only store that makes it non-zero is
`esp_smartconfig_start_local` 0x230.

## 4. esp_smartconfig_stop always clears it after a start

Consider a start that reached 0x230. 0x1ac stored halfword 0 there earlier, so afterwards +16 = 0 and
+17 = 1. In the next `esp_smartconfig_stop_local` execution (its only entry is `esp_smartconfig_stop`, through
`esp_smartconfig_internal_stop` and IPC; a stop call whose IPC fails does not run it and so, by premise R,
does not end the run):
- The halfword loaded at 0xc (offset +16) is non-zero, so 0x18 goes to `.L43` (0x5e).
- 0x5e/0x64: the byte at +16 is 0, not 1, so the function goes to `.L47` (0x98).
- `.L47` runs straight through to 0xec. Its calls (`esp_wifi_scan_stop`, `esp_wifi_clear_ap_list`,
  `sc_printf` on failure) return to it.
- 0xec loads the word at +20. `PROOF-snifglob-state.md` (approved) puts it in {0, 1, 3}:
  - 0: 0xf2 stores halfword 1;
  - 1: 0x1ca stores halfword 1 (a5 = 1);
  - 3: 0x1c6 → 0x286 → 0x35c → 0x368 stores a4 = 1.
- In every case +17 becomes 0.

Only `esp_smartconfig_start_local` writes +17 = 1, and only the sequence above clears it again.
Between a start that set it and the next stop, no other store touches it (§3).

## 5. Conclusion

By premise R (§1), in domain every `esp_smartconfig_start` that follows a start reaching 0x230 also
follows an `esp_smartconfig_stop_local` execution after that start. That execution leaves +17 = 0 (§4),
and nothing else sets it (§3). A start that did not reach 0x230 left +17 as it found it. So at 0xe6,
+17 = 0, `smartconfig_get_status` returns 0, and 0xee is always taken.

Review 70 answered the earlier note: a start after SC_STATUS_LINK_OVER without a stop is also out of
domain (the stop documentation: "Whether connect to AP succeed or not, this API should be called to free
memory taken by smartconfig_start"); premise R covers it, since no `esp_smartconfig_stop_local` ran.

## The case that reached the arm

Only the generic wave49 case 16, whose `smartconfig_get_status` stub returned 3, reached the arm.
- The wave49 screen's precondition check (`targets._W49_PRECONDITIONS`) now labels it: "smartconfig_get_status
  result 0x3: esp_smartconfig_start while a run is active …".
- Its twin takes result 0.
