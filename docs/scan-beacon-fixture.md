<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# scan_parse_beacon host fixture (Phase 1 of the guarded-scan retirement)

This is Phase 1 of `scan-parse-beacon-brief.md` (not in this repository). It
adds complete C for the three large guarded bodies of `ieee80211_scan.o`, and a
host differential fixture that grades them against the pinned retail objects
(`libnet80211.a` SHA-256 `ce1d11b7…1290`).

| Ledger key | Retail section | C source | Cases | Branches both ways | Exempt |
|---|---|---|---:|---:|---|
| `scan_parse_beacon` | `.text.scan_parse_beacon` (3,748 B) | `targets/esp32c3/baseline/main/rate_helpers/scan_parse_beacon.c` | 1,535 | 177/179 | 0xb0, 0x1c4 |
| `scan_add_ssid.isra.0` | `.text.scan_add_ssid.isra.0` (580 B) | `targets/esp32c3/baseline/main/rate_helpers/scan_add_ssid.c` | 83 | 22/26 | 0x1b2, 0x1b8, 0x1c4, 0x21c |
| `scan_add_ssid_do.constprop.0` | `.text.scan_add_ssid_do.constprop.0` (2,578 B) | `targets/esp32c3/baseline/main/rate_helpers/scan_add_ssid_do.c` | 4,506 | 135/138 | 0xfc, 0x138, 0x17c |

All three pass the verifier in normal mode and with `C3_STRICT_LOGS=1`. The
earlier pilot sources (`passive_scan_path.c`, `trace_scan_parse_beacon.c`,
`scan_insert.c`, `scan_population.c`) were removed in Phase 3 (below), and the
ledger no longer names them.

## ABI

The clones keep the register order that their retail callers use. The C
names are the clone names without the suffix, which is also how
`regress.py` maps ledger keys to targets.

- `int scan_parse_beacon(const uint8_t *rx, const uint8_t *parsed, uint32_t flag)`:
  - `rx` is the RX descriptor: +4 points to an ebuf whose word 1 is the frame;
    +16 is RX control (byte 0 is the RSSI, bit 31 of word 7 is the RX flag);
    +22 is the body length; +24 is a halfword; +44 is the channel record
    (byte 8 is the channel, word 1 is copied to node +32).
  - `flag` is forwarded raw to `scan_profile_check()` and `cnx_update_bss_more()`.
  - Returns 0 or -1.
- `void scan_add_ssid(frame, parsed, int rssi, int rx_info, uint32_t rx_flag, uint32_t ftm_responder)`.
- `void scan_add_ssid_do(struct net80211_scan_bss *e, frame, parsed, int rssi, int rx_info, uint32_t rx_flag)`.

These parameters are register-width because retail forwards a2..a5
untouched; the values stored are a byte, a halfword and a byte. Both bodies
take the scan-result layout from `struct net80211_scan_bss`, a 96-byte
struct added to `net80211/scan.h`. Its offsets agree with `scan_queue_abi.h`
and the pilots. The addition is declaration-only: all 31 existing users of
`scan.h` compile to identical code.

Supported domain, enforced by retail itself:

- `g_ic.sta_vif` and `g_ic.wpa_cb` are non-NULL. Both are dereferenced
  without a check.
- `chm_get_chan_info()` of the RX channel is non-NULL. Otherwise retail logs
  and hangs.
- Element pointers in the parsed record are in-frame. `ieee80211_parse_beacon`
  only stores elements it has bounds-checked, and flags SSIDs longer than 32.
- The scan queue is well formed: the tail is the last node.

## Fixture (`oracle/rv32`, family `scan_beacon`)

The fixture is split across three files:

- `scan_beacon_callbacks.py` holds the stubs, the arena map, and the
  callbacks' behaviour and observation.
- `scan_beacon_cases.py` holds the world builder and the cases for the two
  insertion helpers.
- `scan_beacon_parse_cases.py` holds the `scan_parse_beacon` profiles.

The verifier compiles each graded body from its retail object. Every direct
callee becomes a stub, and same-member callees are made undefined in the
retail object.

Each stub is a bare `ret`. A Python code hook implements the callee from case
memory: return values for the first, second and later call, out-parameters,
the parser output records, and a bump heap behind `_wifi_zalloc` with a
per-call failure mask. Every call is recorded in order with:

- its argument registers;
- the bytes behind pointer arguments;
- a SHA-256 of the whole 16 KiB arena at the moment of the call.

So the *order of stores relative to calls* is compared, not only the final
memory. Stack pointers are compared by content, never by address.

The modelled inputs are:

- the RX descriptor chain, the parsed-IE record and the frame;
- `g_scan` (type, priority, ss_state, the probe-SSID slots, BSSID, show_hidden,
  max_scan_ap_num) and `g_chm` timers;
- `g_ic` (sta_vif, mesh, queue, wpa/wpa2/wps/wapi tables, ht2040,
  rssi_threshold, mgmt mask, authmode, bytes 756–758);
- NVS (SSID, BSSID, +860, OWE enable), `g_misc_nvs`, and the OWE data;
- three 1,008-byte BSS nodes (the new node, an existing rc node, and the AP of
  a connected STA);
- the scan queue, `scannum`, the mesh root flag, the blacklist flag, and the
  passive-probe bitmap.

The callees cover every name the brief lists that is reachable from these
bodies, plus the OS adapter (`_wifi_zalloc`, `_free`, `_mutex_lock`/`unlock`,
`_timer_arm`/`disarm`) and the supplicant `wpa_parse_wpa_ie`,
`wpa_parse_wpa_ie_scan_only`, `wpa_sta_rx_mgmt` and WAPI parse slots.
`cnx_bss_alloc` and every allocation can return NULL. `wifi_log` is compared
strictly in strict mode.

Negative controls are retail instruction mutations:

| Body | Offset | Mutation |
|---|---|---|
| `scan_parse_beacon` | 0x104 | `li a0,-1` becomes `li a0,0` |
| `scan_add_ssid` | 0x226 | the `scannum` store is dropped |
| `scan_add_ssid_do` | 0xd8 | the RSSI store is dropped |

### Profiles versus the blocker table

The rows below are from [guarded-scan-retirement.md](guarded-scan-retirement.md).

| Row | Host profiles now covering it |
|---|---|
| `scan_parse_beacon` | **Probe matching and channels.** Wildcard / specific-SSID / specific-BSSID / SSID+BSSID probe slots; passive-channel probe trigger (`scan_send_probe`) for 2.4 and 5 GHz channel classes; channel out of range and channel mismatch.<br>**Hidden SSIDs.** Empty and all-zero, with show_hidden, and from a connected AP.<br>**Repeat and update.** Repeat/update of a known node, including the RSSI-low event and the TIM element.<br>**WPS and coexistence.** WPS table, slot and `g_misc_nvs` gate; HT 20/40 coexistence × probe response; extended-capability FTM bit.<br>**OWE.** Both halves of a transition pair, stored-BSSID match and mismatch, first-sighting store, rc copy, open/OWE SSID equality rejection.<br>**Malformed elements.** OWE element absent, short, one-byte remainder, truncated SSID, valid, extra length.<br>**Connected STA.** RSN/WPA/RSNXE/override match.<br>**Profile and insertion.** Encryption policy, profile check, blacklist, mesh event versus `cnx_add_rc`, `cnx_bss_alloc` NULL, scan-only/priority-2 timers, BSSID/profile match and terminate flag. |
| `scan_add_ssid.isra.0` | Allocation failure (entry, 62-byte and 13-byte mesh copies); empty/head/middle/tail insertion; equal RSSI (existing first); limit below, at and above; eviction of the tail, including the new entry, a single node and a long queue; mesh power-save match and mismatch; OWE disabled, absent, failure and channel 0; argument pass-through. |
| `scan_add_ssid_do.constprop.0` | Each security element absent, without a table slot, through the scan-only parser, failing, and with WAPI length truncation. Open/WEP; 43 AKM sets × proto 1–4 × RSN capabilities × TKIP pairwise/group, in both scan modes; RSNE override (AKM union, capability replacement). Visible and hidden SSIDs; HT secondary channel (plain and vendor element); 11b/g/n/LR detection including rate-scan boundaries; WPS; country; the rx-management callback. |
| `scan_add_owe_channel`, `scan_owe_trans_bssid_valid`, `scan_parse_owe_opclass_chan`, `scan_send_probe` | Here, their callers' exact arguments are recorded: element pointers and the six bytes behind BSSID pointers, and both result outcomes. Their own value classes (null/group/self/distinct BSSIDs, opclass length variants, probe index advance) remain in their Wave 22 fixtures. |

Still board-only (Phase 2): real callers (`sta_recv_mgmt`) with active scans,
a hidden-SSID AP, an OWE transition pair, enough BSSIDs to force eviction, and
the real supplicant parser on WPA2/WPA3/OWE beacons.

### Exemptions (`assert_hangs` in `verify.py`)

- **`scan_parse_beacon` 0xb0**: an assert hang. With `chm_get_chan_info()`
  NULL, retail logs `%s %d` and then executes `j .`.
- **`scan_parse_beacon` 0x1c4**: the taken edge needs `sta_vif == NULL` with
  s8 set. s8 is set only after the OWE path dereferences `g_ic.sta_vif` at
  0x3de or 0x4f8, so a NULL interface faults first.
- **`scan_add_ssid_do` 0xfc, 0x138, 0x17c**: the taken edge is
  `g_ic.wpa_cb == NULL`. Retail logs "function not found" and continues. At
  0x310 it then loads `wpa_cb->wpa_sta_rx_mgmt` unchecked, so every such run
  faults (checked: `UC_ERR_READ_UNMAPPED`). The NULL-slot edges are reached.
- **`scan_add_ssid` 0x1b2, 0x1b8**: head and tail are non-NULL right after
  the new node is linked.
- **`scan_add_ssid` 0x1c4 (not taken), 0x21c (taken)**: the evicted tail has
  a successor, which needs a malformed queue. `case_search.py` reached 0x21c
  only by writing junk (0xffffffba) into the tail node's `next` word. That
  case was not stored.

The current `ledger_sync.py` rule makes any exempted edge `partial`. A
dry-run sync through a ledger copy with the new sources gives:

| Ledger key | Branch coverage | Strict logs | Evidence |
|---|---:|---|---|
| `scan_parse_beacon` | 177/179 | true | partial |
| `scan_add_ssid.isra.0` | 22/26 | true | partial |
| `scan_add_ssid_do.constprop.0` | 135/138 | true | partial |

`scan_op_start` (4/5), `scan_next_channel` (19/20) and `scan_profile_check`
(123/125) are partial for the same reason.

### Retirement bar

The coordinator accepted `partial` evidence as the retirement bar for these
three bodies (`ledger_sync.py` policy is unchanged). Every edge that is not
reached both ways is a reasoned `assert_hangs` exemption: a retail hang or
fault path, or an outcome the ABI cannot produce. The strict mutation sweeps
below leave only argued equivalents.

| Body | Edge | Reason |
|---|---|---|
| `scan_parse_beacon` | 0xb0 | assert hang (`chm_get_chan_info()` NULL: log, then `j .`) |
| `scan_parse_beacon` | 0x1c4 | `sta_vif` NULL faults at 0x3de/0x4f8 before s8 can be set |
| `scan_add_ssid_do` | 0xfc, 0x138, 0x17c | `g_ic.wpa_cb` NULL faults at 0x310 |
| `scan_add_ssid` | 0x1b2, 0x1b8 | head/tail cannot be NULL after linking |
| `scan_add_ssid` | 0x1c4, 0x21c | the tail has a successor only in a malformed queue |

The three entries were `candidate` in the ledger until board rounds recorded real
callers reaching the C; they are `whole` now, with reach receipts under
`tools/reach-receipts/`. Their strength stays `partial`. The ledger keeps their
earlier `evidence` link (`progress.py`, which required one file there, is not in
this repository); the `contract` text links this document.

## Mutation sweeps

The sweeps use `tools/mutation_sweep.py --direct --all-functions`, which
mutates every function in the file, static helpers included.

| Body | Mutants | Killed (normal) | Killed (strict) | Uncompilable | Survivors (strict) |
|---|---:|---:|---:|---:|---:|
| `scan_add_ssid` | 38 | 35 | 35 | 0 | 3 |
| `scan_add_ssid_do` | 415 | 397 | 403 | 1 | 11 |
| `scan_parse_beacon` | 799 | 756 | 756 | 0 | 43 |

The six mutants killed only in strict mode in `scan_add_ssid_do` choose
between two log texts or change a logged value.

Survivors, all argued:

- **`scan_add_ssid` (3)**:
  - `head == NULL && tail == NULL`: both are non-NULL after linking (the same
    invariant as 0x1b2 and 0x1b8).
  - The OWE opclass and channel initial values: the callee writes both
    whenever it returns non-zero, and otherwise the entry is freed unread.
- **`scan_add_ssid_do` (11)**:
  - Boolean-only values (`sae_mode(km, 2)`, `use_override = 2`, and
    `return -2` where callers test `== 0`).
  - `memset(&ovr_data, 1)`: the override record is read only after a
    successful parse has filled it.
  - Five numerals inside comments.
- **`scan_parse_beacon` (43)**:
  - **11, low 16 bits only:** only the low 16 bits of `passive_channel_bit()`
    are observable, because the bitmap is a halfword. These are the mutants of
    the 149–177 arm, whose bits are all at or above 21. GCC folds the
    undefined `- 21` shift to 0 there. They also include the 29 and 45 bounds,
    which admit only offsets that are not multiples of 4.
  - **4, redundant length tests:** `len < 10` and `len <= 9` in both OWE
    helpers. For `len == 10` the next test, `ssid_len + 10 >= len`, already
    returns 0.
  - **4, clamp at 32:** `> 32` → `>= 32` and `> 32` → `> 31` give identical
    results.
  - **3, zero offsets:** `OWE_SSID_LEN` is 0, so `owe - 0` equals `owe + 0`.
  - **5, overwritten or unobservable copies:**
    - a 7-byte copy whose 7th byte, `owe[78]`, is overwritten before the next
      call;
    - `open_bssid[7]`;
    - one byte past the 6-byte `open_bssid` copy;
    - `wps_info[23]` and `wps_info[25]`: stack-frame padding, which no case
      can observe.
  - **5, boolean-only values.**
  - **1, `owe_channel` initial value:** never read.
  - **2, comment numerals.**
  - **8, assert-hang path:** the `wifi_log` arguments before the
    `chm_get_chan_info()` hang. The run never returns, so they can't be
    graded on the host.

Real gaps found by the sweeps were closed with new cases before the final
runs:

- rate-scan bounds and the 0x7f mask;
- an absent RSN element with override+WPA;
- 5 GHz channels 104–128;
- an OWE SSID one byte short, and an empty OWE SSID;
- scan type bit 0 alone;
- a hidden non-transition BSS with an existing node;
- a 1-byte SSID on the transition path;
- OWE-enabled non-transition beacons at priorities 2 and 4;
- `g_misc_nvs` byte 3;
- node byte 10 bit 0.

Example hidden checks:

- Removing the WAPI `(uint8_t)` length truncation fails at case 23 of
  `scan_add_ssid_do`.
- Swapping the HT secondary-channel mapping fails at case 56.
- `transition || hidden` fails at case 1131 of `scan_parse_beacon`.
- Swapping the probe-response/beacon type (5/8) fails at case 225.
- Putting a new entry ahead of existing entries with equal RSSI (`>=` → `>`) fails at
  case 5 of `scan_add_ssid`.

`case_search.py` (new `ScanBeaconConfig`) ran 150 s per body with the
candidate attached and found no divergence. It reached no exempted edge,
except `scan_add_ssid` 0x21c through the malformed queue above. The summaries
are in `fixtures/scan-beacon/` (not published).

## Retail behaviour reproduced, not changed

- **NULL `wpa_cb` table.** `scan_add_ssid_do`'s NULL-table checks are
  ineffective: with `g_ic.wpa_cb` NULL it logs "wpa_parse_wpa_ie function not
  found" and then faults at 0x310.
- **SSID overrun.** `scan_add_ssid_do` `strncpy`s the SSID with the element's
  own length into the 32-byte field. A length over 32 would overrun the
  96-byte entry, but `ieee80211_parse_beacon` flags such SSIDs, so this is
  unreachable from the real caller.
- **WAPI length.** The WAPI element length + 2 is truncated to a byte before
  the parser call, so lengths 254 and 255 become 0 and 1.
- **Unclassified entries are still queued.** Several "Invalid AP …" and "PMF
  required but TKIP-only" paths leave `authmode` at 17, and the entry is
  queued anyway.
- **Mesh-copy leak.** `scan_add_ssid` frees only the entry when the OWE
  element fails to parse after the mesh copies were made, so the 62-byte and
  13-byte copies leak.
- **Eviction.** At `max_scan_ap_num`, `scan_add_ssid` evicts the tail even
  when it is the new entry; `scannum` is unchanged, and `free_bss_info` runs
  under `g_wifi_global_lock`.
- **Assert hang.** `scan_parse_beacon` spins forever when
  `chm_get_chan_info()` returns NULL.
- **Probe bitmap.** `passive_scan_send_probereq` is a 16-bit map. Channels 128
  and above map to bits at or above 16 and are never remembered, and invalid
  channels share bit 0. This is irrelevant on the 2.4 GHz-only C3.
- **Raw values forwarded.** The raw results of
  `ieee80211_regdomain_chan_in_range()` and `scan_check_hidden()`, not
  booleans, become `scan_profile_check()`'s fourth argument.
- **Duplicate log text.** The +152 and +156 element mismatches log the same
  "RSNE Override IE did not match correctly".

## Reproduce

The commands below do not run from a clean checkout as they stand. `verify.py` needs generated
oracle tables that are not shipped, and reports `infrastructure_failure` without them. First build
the image (`tools/check.sh 2`), then generate `oracle/rv32/calleeargs_live.json`,
`calleeargs_btdm.json` and `calleeargs_links.json` with the three generators listed in
`oracle/README.md` (they need the packages in `requirements.txt`). The last two lines call
`evidence/scan-beacon/regress_phase3.py`, which is in the development tree only.

```sh
export PATH=$HOME/.local/bin:$PATH; source ~/esp/esp-idf/export.sh
for n in scan_parse_beacon scan_add_ssid scan_add_ssid_do; do
  uv run -q --script oracle/rv32/verify.py $n targets/esp32c3/baseline/main/rate_helpers/$n.c --receipt local/$n.json
  C3_STRICT_LOGS=1 uv run -q --script oracle/rv32/verify.py $n targets/esp32c3/baseline/main/rate_helpers/$n.c --receipt local/$n.strict.json
  python3 -B tools/mutation_sweep.py --direct --strict -j 16 --all-functions $n
  uv run -q --script oracle/rv32/case_search.py $n --source targets/esp32c3/baseline/main/rate_helpers/$n.c --seconds 150 --seed 7
done
python3 -B evidence/scan-beacon/regress_phase3.py strict    # regress through a ledger copy
python3 -B evidence/scan-beacon/regress_phase3.py           # ... and ledger_sync dry run
```

## Integration (Phase 3, host side)

The cumulative removed image compiles `scan_parse_beacon.c` through the
`integration_targets.py` registry, which retires the retail body. It compiles
`scan_add_ssid.c` and `scan_add_ssid_do.c` beside the four helpers in the
`scan_start` block of `integration.cmake`.

The seven guarded sections lose their last retail caller, so
`check-wifi-workloads.sh` now runs `link_owners.py` without `--allow-retail`.
The pilot experiment (`trace_scan_parse_beacon.c`, `passive_scan_path.c`,
`scan_insert.c`, `scan_population.c`, the `C3_TRACE_SCAN_PARSE_BEACON` /
`C3_REPLACE_SCAN_INSERT` / `C3_REPLACE_SCAN_POPULATION` /
`C3_REPLACE_PASSIVE_PATH` options, the `scan_parse_beacon_retail` /
`scan_add_ssid_retail` / `scan_populate_ssid_retail` aliases and
`verify-passive-path.py`) is removed. It was never part of the cumulative
image, because the getter-pilot images force those options off. The
historical device results remain in [beacon-oracle.md](beacon-oracle.md).
`capture-passive-pair.py --soak-seconds` relied on the pilot's `SCAN ABI` /
`SCAN DECISIONS` lines and no longer has a producer.

One behaviour changes in the image. Before, retail `scan_parse_beacon` kept
its own file-local `passive_scan_send_probereq`, while the C `scan_start`
cleared the copy in `ieee80211_scan_data.c`. Both now use the C copy, so the
one-probe-per-passive-channel limit resets at every scan start, as it does in
retail firmware.
