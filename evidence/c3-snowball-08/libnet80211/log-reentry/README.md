<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libnet80211: re-entrant app log hook cases (2026-12-21)

**Question.** Nine one-way sites in the strength-ioctl census waited on a "re-entrant log-hook
fixture": an application log hook (`esp_log_set_vprintf`) that runs inside `wifi_log` on the
Wi-Fi task and calls a Wi-Fi API inline (in domain: COORDINATOR-NOTES, "2026-12-21 rulings: log-hook re-entry cases"). Which of them
can such a hook reach, and what does retail do there?

**Answer.** Two of the nine are now two-way through real nested executions:
wifi_softap_set_config 0x586 and 0x598 (117/120 → 119/120). One more, wifi_connect_process 0x26e,
has a hook-reaching window, but its effect needs two bodies this image does not link. The other six
cannot be reached by a log hook at all: no hook-reaching `wifi_log` lies in their windows. They are
proof candidates now.

## When does `wifi_log` run the app's hook?

Retail `wifi_log` (ieee80211_debug.o) calls the OS adapter's log slots (+332, +336, +340) only when
three things hold: `g_osi_funcs_p` is set, its +336 slot is set, and the call's level is at most
`g_log_level`. The level is the third argument, a2. The `bltu` at +0x42 compares `g_log_level`
against a2, and a2 also indexes the level-letter table at +0x50. `g_log_level` is a word in its own
section, `.bss.g_log_level` of libcore.a misc_nvs.o.

Anchor-aware writer census over every C3 Wi-Fi, PHY and BT archive (`objdump -r`):

- The symbol has exactly one store relocation (`R_RISCV_LO12_S g_log_level`), in libnet80211.a
  `esp_wifi_internal_set_log_level`.
- libmesh.a has 464 `HI20` and 498 `LO12_I` references, all loads.
- No relocation names the `.bss.g_log_level` section symbol.

`esp_wifi_internal_set_log_level` is declared only in `esp_private/wifi.h`. ESP-IDF calls it once,
from `esp_wifi_init` → `esp_wifi_set_log_level()` (wifi_init.c), with `WIFI_LOG_INFO` = 3 under the
default `CONFIG_LOG_MAXIMUM_LEVEL` (3). Before `esp_wifi_init` the BSS value 0 suppresses every
call. So in domain, only `wifi_log` calls at level 1 to 3 (ERROR, WARNING, INFO) run the hook.
DEBUG (4) and VERBOSE (5) calls never do.

This is a Kconfig boundary. A non-default `CONFIG_LOG_MAXIMUM_LEVEL` of 4 or 5 would make DEBUG or
VERBOSE calls hook-reaching. Such a build is outside the domain under the Kconfig-gates ruling
(2026-12-20), and every "no hook-reaching wifi_log" disposition below rests on it.

## Mechanism: `oracle/rv32/log_reentry.py`

A case opts in with `memory.log_reentry = {"ordinal", "api", "ifx", "conf"}`. At the n-th
hook-reaching `wifi_log` that the graded body itself calls (a2 ≤ 3, return address inside the body),
the family's `wifi_log` stub runs the requested API. It does not write a modelled store. It enters
the body that retail's handler chain reaches.

**`esp_wifi_set_config(WIFI_IF_AP, conf)` in wifi_softap_set_config's image.** In retail, the call
proceeds as follows:

1. `esp_wifi_set_config` (ieee80211_api.o) allocates a request. It stores type 11, handler
   `wifi_set_config_process` and ifx, copies 184 bytes of `conf` to request+20, and tail-calls
   `ieee80211_ioctl`.
2. On the Wi-Fi task, `current_task_is_wifi_task()` leaves flag bit 0 clear, so
   `ieee80211_ioctl` calls `ieee80211_ioctl_process` directly (+0x1d0). There is no queue and no
   wait.
3. `ieee80211_ioctl_process` calls the handler.
4. For ifx 1, `wifi_set_config_process` calls `net80211_funcs+208` with
   `(request+20, !g_ic[533])` (+0x562..+0x58c).
5. `net80211_softap_funcs_init` stores `wifi_softap_set_config` in that slot (net80211_funcs+128+80).

The verifier therefore sets a0 = request+20 and a1 = !g_ic[533], and enters the graded body:

- the retail body on the retail side;
- the candidate on the candidate side, which is the body the firmware's slot would hold.

The nested body runs on the hooked call's stack and returns to the `wifi_log` return address. Its
callees go to the family's stubs and are recorded and compared like any other call. A
`("log_reentry", api, ifx)` marker in the call trace shows where the hook ran.

The plumbing around the handler touches no state the fixture compares:

- The request is a heap block. Here it is a page at 0x470000, mapped only for registered bodies.
- `wifi_init_completed` is true inside an ioctl handler.
- `pm_wake_up` and `pm_wake_done` (libpp) act outside the body's state.
- After success, `wifi_set_config_process` calls `wpa_funcs+88` = `wpa_config_done` →
  `esp_set_scan_ie`. That sets the scan IEs; wifi_softap_set_config does not read them.

**Fail-closed.** Each of the following raises `LogReentryError`, a `ValueError`, so the case errors
and is never graded as a normal outcome. In the negative-control (mutant) run it is reported as an
infrastructure failure, never as a catch (review 61 C2):

- a case that names a body or API not in `log_reentry.TARGETS`;
- an ordinal that the run does not reach;
- a nested call that does not return to its `wifi_log` (a hang, a fault or the instruction bound
  inside the nested call);
- a config of the wrong length.

**Coverage.** Branch edges that the nested call executes go to a scratch table and are dropped.
Only the outer frame's edges credit coverage.

**Hook audit.** `tools/hook_audit.py` attributes stores by pc. It sees the nested call's stores as
stores by the graded body, not as foreign writes. Each such window is a retail re-entry by
construction, so it needs no (a)/(b) class.

**Isolation.** Bodies and cases without `log_reentry` run as before. `arm()` maps the request page
only for registered bodies. `verify.py` hashes `log_reentry.py` and `wave30_callbacks.py` into every
body's `oracle_files`, because `arm` and `finish` run for every body (review 61 C1).
`stream_hashes.py` hashes the case attribute. `tools/test_log_reentry.py` (tier 1) covers the
level gate, the ordinal, the fail-closed paths and edge isolation with a fake CPU.

## Per-site results

| Body | Site | Hook-reaching `wifi_log` in the window | Result |
|---|---|---|---|
| wifi_softap_set_config | 0x586 | 0x26a INFO (level 3) | **two-way**: case 147 |
| wifi_softap_set_config | 0x598 | 0x26a INFO | **two-way**: case 148 |
| wifi_connect_process | 0x26e | 0x21c WARNING (level 2) | open (case): needs a STA effect, see below |
| wifi_connect_process | 0x274 | 0x21c WARNING | open (proof candidate): a nested `esp_wifi_set_config` cannot store a length > 32 |
| wifi_connect_process | 0xf6, 0xfc | none: 0xd0 and the rmac-timer helper's log are DEBUG (4) | open (proof candidate): OSI timer slots in the window still to check |
| wifi_connect_process | 0x104 | none: the window holds only `wifi_nvs_get`, a load | open (proof candidate) |
| sta_rx_eapol | 0x1e2, 0x1e8 | none: 0x1c0 is VERBOSE (5) | open (proof candidate): needs a no-other-task-writer argument for g_ic+509 |

Per-site text: [`../strength-ioctl/census.json`](../strength-ioctl/census.json).

### wifi_softap_set_config 0x586 and 0x598

**The path to the sites.** 0x586 compares the stored AP SSID (`nvs+876`) with the PMK-info SSID
(`nvs+1204`). 0x598 compares the stored password (+914) with the PMK-info password (+1236). Both are
reached only on the `s5 == 0` path:

- the request equals the stored config and the PMK info, so the entry compares at 0x9e..0xee are
  all equal;
- `wifi_pmk_is_valid` returns 0.

So both pairs are equal at entry. The other arms need one side to change in the window.

**The hook.** On that path, the WPA3-compatible flag (conf+124 bit 2), with menuconfig caps bit 0 and
`wpa_funcs+80` set, reaches the INFO `wifi_log` at 0x26a.

**Why a nested call that completes is not enough.** It refreshes the PMK info too, either through the
PSK derive at 0x8de..0x918 or through `.L443` at 0xaf8. The first case below shows this:
0x586 stays equal.

**What reaches the other arms.** The nested call fails after it stores the new SSID, or the new
password, and before that refresh:

- its 6th `wifi_nvs_set` (item 23, the SSID) fails: case 147, 0x586 taken;
- its 7th (item 24, the password) fails: case 148, 0x598 falls through.

A `wifi_nvs_set` failure is the same in-domain NVS write failure the family's existing `fail_at`
cases use. The outer call's own `wifi_nvs_set` calls succeed.

**What retail does then.** It copies the nested call's SSID and password into the PMK info and
derives a PMK for them (`.L417`). The C candidate does the same on all 149 cases.

The cases are the last three of the body's stream (146..148); cases 0..145 are unchanged:

| Case | Nested request | Nested failure | 0x586 | 0x598 |
|---|---|---|---|---|
| 146 | SSID `OtherAP` | none (control) | equal | equal |
| 147 | SSID `OtherAP` | 6th `wifi_nvs_set` | **differs** | not reached |
| 148 | same SSID, password `abcdefgh` | 7th `wifi_nvs_set` | equal | **differs** |

**Hidden checks that catch a wrong answer.** Two plausible candidate mutations fail only on the new
cases. A writer who "knows" both pairs are equal at entry would drop the PMK-info re-check at
`rate_helpers/wifi_softap_set_config.c:306`:

- `if (0)`, which skips the PMK-info refresh: behavior_failure at case 147, 7 arena bytes differ.
- Re-checking only the SSID, not the password: behavior_failure at case 148, 8 arena bytes differ.

Both mutants pass cases 0..146, and they passed every case before this change. The pinned retail
mutation, the family's negative control, is still caught.

### wifi_connect_process 0x26e and 0x274

The cache-full WARNING at 0x21c reaches the hook. From there, `.L818` finds an empty cache slot,
`.L853`/`.L820` follow, and the body re-reads the stored STA SSID length at 0x264.

**0x26e (length 0).** The hook would call `esp_wifi_set_config(WIFI_IF_STA)` with an empty SSID.
`wifi_set_config_process`'s STA arm stores the length through
`wifi_station_set_config_local_2.constprop.0` (+0x40: `strnlen`, clamped to 32). Neither body is
linked in wifi_connect_process's image, so this needs a sibling-image effect: run those retail
bodies on the outer machine's state and copy back their writes. `log_reentry.py` fails closed
for this API on this body until that exists.

**0x274 (length > 32).** The same clamp means a nested `esp_wifi_set_config` cannot produce it.
Other writers of `g_wifi_nvs+4` (the NVS load) still need a census.

### The six sites with no hook-reaching window

**wifi_connect_process 0xf6 and 0xfc.** The window from the entry tests (0x34, 0x46) to the
re-reads (0xf0, 0xfa) calls these, and nothing else:

- `ieee80211_espnow_get_init_flag`, a load;
- `wifi_check_and_handle_rmac_timer_pending`, which logs at DEBUG and reaches OSI timer slots
  224/228/232/236 through `wifi_set_rmac_timer`;
- `wifi_log` at 0xd0, DEBUG;
- `wifi_nvs_get`, a load.

A proof must still show that those timer slots run no app code inline.

**wifi_connect_process 0x104.** Between 0xdc and 0x100 there is only `wifi_nvs_get`, so no call can
run app code.

**sta_rx_eapol 0x1e2 and 0x1e8.** Between 0xf8 and 0x1c8 the only call is the VERBOSE `wifi_log` at
0x1c0. The sites need a proof that no other task writes `g_ic+509` in that window. That is
ordinary writer-census work, not a log hook.

## No retail hang or fault

All three new cases return normally on retail and C. No nested re-entry hung or faulted.

## Reproduce

    . $IDF_PATH/export.sh
    python3 -B tools/regress.py wifi_softap_set_config         # 149 cases, 119/120 two-way
    python3 -B -m unittest tools.test_log_reentry

The regrade proof that existing grading is unchanged is in [`regrade.md`](regrade.md).
