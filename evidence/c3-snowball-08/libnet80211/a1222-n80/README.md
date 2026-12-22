<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222-full fixes: 14 libnet80211 bodies (a1222-n80)

Lane: claude/a1222-n80, 2026-12-22. Input: audit A-1222-full (11 WRONG, 3 DOUBT plus root cause B in
libnet80211). The fixes follow the audit's table and the two 2026-12-22 A-1222 rulings:
- cases outside the domain are labelled beyond domain (`oracle/rv32/domain_overrides.json`, fail-closed);
- in-domain twins are added where a real value exists;
- the arms the labels leave one-way get a proof for review (files below) or stay analysis debt.

At first submission no proof here was in `tools/infeasible_sites.json`, and each entry stayed
partial until its review approved it.

**Update after review 71 (rebased on the A-1222 holds).** The audit-hold lane's `strength_hold` was
lifted, with a dated note, on the 5 bodies that now regrade strong: recv_action, esp_wifi_mesh_tx,
wifi_mode_set, cnx_auth_done and cnx_sta_scan_cmd. Their in-domain witnesses come from labels and
twins, and their remaining one-way sites are review-71 approved. The other 6 WRONG bodies keep their
holds.

## Before and after

Regrade: `tools/regress.py --keys` over the 14 keys, with `--case-edges`. "Before" is origin/main
`c4a78311`; "after" is this branch. Both runs accept all 14 bodies. Counts are both-way sites over
all sites.

| Key | Before | After | Strength after | New one-way sites | Labelled / cases |
|---|---|---|---|---|---|
| scan_profile_check | 123/125 strong | 114/125 | partial | 0x1e6 0x1ec 0x2a0 0x2a4 0x47c 0x4fc 0x502 0x582 0x586 | 14 / 157 |
| wifi_softap_set_config | 119/120 strong | 111/120 | partial | 0x24 0x146 0x41a 0x430 0x446 0x51e 0x8da 0xa6c | 11 / 151 |
| ieee80211_phy_init | 9/10 strong | 8/10 | partial | 0x9a | 33 / 67 |
| ieee80211_setup_ratetable | 7/8 strong | 5/8 | partial | 0xa6 0xe2 | 114 / 121 |
| ieee80211_recv_action | 11/12 strong | 10/12 | partial | 0x94 | 1 / 18 |
| esp_wifi_mesh_tx | 4/5 strong | 2/5 | partial | 0x22 0x30 | 5 / 15 |
| ieee80211_add_extcap | 9/10 strong | 8/10 | partial | 0x7e | 1 / 10 |
| ieee80211_ioctl_process | 13/14 strong | 10/14 | partial | 0x5c 0x62 0xee | 3 / 10 |
| wifi_mode_set | 11/13 strong | 8/13 | partial | 0x34 0xb8 0xce | 3 / 10 |
| cnx_auth_done | 33/34 strong | 32/34 | partial | 0x266 | 1 / 41 |
| cnx_sta_scan_cmd | 28/29 strong | 20/29 | partial | 0x280 0x284 0x288 0x28c 0x292 0x2b0 0x2b6 0x2bc | 7 / 23 |
| wifi_set_channel_process | 22/23 strong | 21/23 | strong | 0x170 (approved, review 57) | 1 / 22 |
| wifi_set_protocol_process | 14/15 strong | 13/15 | strong | 0x22 (approved, review 57) | 1 / 15 |
| wifi_station_set_config_local_2.constprop.0 | 38/39 strong | 37/39 | strong | 0x1ca (approved, review 57) | 2 / 43 |

The twins recover arms the audit counted as out of domain:
- cnx_auth_done: 5 arms (audit: 27/34 in domain; now 32/34);
- cnx_sta_scan_cmd: 9 arms (audit: 11/29; now 20/29);
- wifi_softap_set_config 0x3a4 (non-hex password) and 0xa5c (AP not started, crypto table set);
- ieee80211_add_extcap 0x6e (g_ic+572 = 0).

The three DOUBT bodies keep strong: their labelled cases reach only sites that approved proofs cover.

**Blast radius.** Some verifier inputs are shared: wave22/27/28/30.py and domain_overrides.json. So
all 389 ledger bodies of the wave22, wave27, wave28 and wave30 families were regraded before
(origin/main) and after (this branch), in `git archive` trees on a build host. 379 are identical in
outcome, both-way count and one-way sites. The 10 that differ are exactly this lane's keys in those
families.

The other four keys are in other families: phy_init (phy), setup_ratetable (rate_tail),
recv_action (wave8) and wifi_mode_set (wave11). For those the only edits are per-body entries in
domain_overrides.json and catalog.py, so no other body's case stream or mutant changes.

## What changed

**Labels** (`oracle/rv32/domain_overrides.json`, keyed by case index and case digest; each reason is in
the file):

| Body | Cases | Reason (short) |
|---|---|---|
| wifi_set_channel_process | 5 | band stub 2 (real: constant 1) |
| wifi_set_protocol_process | 1 | protocol code 5 (wrappers post 0..4) |
| wifi_station_set_config_local_2 | 2, 3 | threshold authmode 11/12 (caller rejects) |
| ieee80211_phy_init | 17–32, 49–64, 66 | band ≠ 1 |
| ieee80211_setup_ratetable | 1–30, 61–120 | band ≠ 1 |
| ieee80211_setup_ratetable | 33–40, 43–50, 53–60 | vap+416 ≠ 0 |
| ieee80211_recv_action | 4 | NULL action-table slot |
| wifi_mode_set | 1, 4, 6 | SoftAP slots +192/+196 NULL |
| ieee80211_ioctl_process | 0 | op > 116 |
| ieee80211_ioctl_process | 1 | handler NULL: not shown in domain (fail-closed; debt) |
| ieee80211_ioctl_process | 4 | flags & 3 == 3 with a NULL semaphore |
| esp_wifi_mesh_tx | 1, 3, 5, 9, 12 | ieee80211_output_do result outside its return set |
| ieee80211_add_extcap | 3 | g_ic+572 bit 0 (esp_private-only writer) |
| cnx_auth_done | 9 | coex status ≠ 0 (compiled out) |
| cnx_sta_scan_cmd | 6, 7, 9, 10, 13, 14 | coex status ≠ 0 |
| cnx_sta_scan_cmd | 12 | coex ≠ 0 and scan_bitmap_to_channel_list = 1 (real: 0 or −1) |
| wifi_softap_set_config | 0 | NULL config |
| wifi_softap_set_config | 5, 104 | wpa_funcs+80 NULL |
| wifi_softap_set_config | 11 | hexstr2bin −1 on valid hex |
| wifi_softap_set_config | 18 | band stub 2 |
| wifi_softap_set_config | 22, 41, 138 | pbkdf2_sha1 NULL |
| wifi_softap_set_config | 33, 34, 44 | net80211_funcs +200/+204 NULL |
| scan_profile_check | 17, 23, 35 | wpa_funcs slot +56/+60 NULL |
| scan_profile_check | 16, 22, 34, 144–149 | g_ic+436 NULL: needs a ruling (below) |
| scan_profile_check | 80 | strength stub inconsistent with the table |

**Twins**, appended after every existing case so no index moves:
- cnx_auth_done: case 9 with coex 0 (`twin_zero`);
- ieee80211_add_extcap: case 3 with g_ic+572 = 0 (`twin_zero`);
- cnx_sta_scan_cmd (wave28.py): the 7 coex cases with coex 0. Case 12's twin gets the bitmap call's real
  −1. The band-mode word is set to 1 where the channel check is stubbed to accept channel 6, because
  `chm_check_channel_is_valid` reads that word;
- esp_wifi_mesh_tx (wave27.py): output_do results 258 and 0x300f, which it does return;
- wifi_softap_set_config (wave30.py): a 64-character non-hex password (hexstr2bin −1), and case 22
  with pbkdf2_sha1 set;
- scan_profile_check (wave22.py): a received SSID element of length 0, on which retail
  scan_check_hidden returns 1, as the stub does. Also case 80 with a consistent threshold: authmode 3
  (strength 4) under threshold 6 (strength 7).

**Negative controls** (`oracle/rv32/catalog.py`): the old mutants of ieee80211_recv_action (0x96) and
ieee80211_ioctl_process (0x5a) sat on paths that only the now-labelled cases reach, so the verifier
refused both bodies (no mutant detection). Each was moved to a site that in-domain cases reach:
recv_action 0x32 `li a4,7` → `li a4,6` (HT category), and ioctl_process 0xac `mv s1,a0` →
`li s1,0` (handler result). Both are detected.

## Review 71 (2026-12-22) applied

[REVIEW-71.md](REVIEW-71.md) approved 24 sites. They are now in `tools/infeasible_sites.json`
(reviewer "independent Claude reviewer (coordinator-run), infeasible-review-71, 2026-12-22").

| Body | Approved sites | Strength after |
|---|---|---|
| ieee80211_recv_action | 0x94 | **strong** (10/12; 0x0, 0x94) |
| esp_wifi_mesh_tx | 0x22, 0x30 | **strong** (2/5; 0x22, 0x30, 0x4c) |
| wifi_mode_set | 0x34, 0xb8, 0xce | **strong** (8/13) |
| cnx_auth_done | 0x266 | **strong** (32/34) |
| cnx_sta_scan_cmd | 0x280, 0x284, 0x288, 0x28c, 0x292, 0x2b0, 0x2b6, 0x2bc | **strong** (20/29) |
| ieee80211_ioctl_process | 0x5c, 0xee | partial: 0x62 is debt |
| wifi_softap_set_config | 0x24, 0x41a, 0x430, 0x446, 0x51e, 0x8da, 0xa6c | partial: 0x146 is conditional |

The text changes the review asked for are applied:
- ioctl-prepost: the msg+1 clause, citing the review's 106-handler census;
- softap-slots: the init/deinit state stores, and the corrected ROM escape-row count;
- softap-config: the §4 wording. §2 now cites the deinit-side lifecycle ruling and [P-abort-PMP];
- the conditional notes in band, vap416 and extcap.

Still conditional, and not in `infeasible_sites.json`:

| Proof | Sites | Waits for |
|---|---|---|
| band | phy_init 0x9a, setup_ratetable 0xa6 | PROOF-update-channel-local §2–3 |
| vap416 | setup_ratetable 0xe2 | vap points-to lemma |
| extcap | add_extcap 0x7e | g_ic census residuals |
| softap-config §2 | softap_set_config 0x146 | g_ic+436 census, below |
| scan-profile-slots | 0x1ec, 0x2a4, 0x502, 0x586 | g_ic+436 census, below |
| scan-profile-tablenull (new, for review) | 0x1e6, 0x2a0, 0x4fc, 0x582 | g_ic+436 census, below |

**g_ic+436 census** ([CENSUS-a1222-gic436.md](CENSUS-a1222-gic436.md)), as review 71 and the
coordinator asked:
- 6 of the 13 INDEXED rows are bounded away from +436..+439.
- 7 rows reduce to node and table-cell points-to lemmas and stay open.
- One BULK row is held (private); see coordinator.

So review 53's +436 fact is not yet re-closed, and approved site 0x618 stays as the coordinator
left it, pending.

## Proofs (original list)

| File | Sites |
|---|---|
| [PROOF-a1222-band.md](PROOF-a1222-band.md) | phy_init 0x9a; setup_ratetable 0xa6 (conditional, see §3) |
| [PROOF-a1222-vap416.md](PROOF-a1222-vap416.md) | setup_ratetable 0xe2 (heap points-to caveat) |
| [PROOF-a1222-action-tables.md](PROOF-a1222-action-tables.md) | recv_action 0x94 |
| [PROOF-a1222-output-do.md](PROOF-a1222-output-do.md) | mesh_tx 0x22, 0x30 |
| [PROOF-a1222-extcap.md](PROOF-a1222-extcap.md) | add_extcap 0x7e |
| [PROOF-a1222-ioctl-prepost.md](PROOF-a1222-ioctl-prepost.md) | ioctl_process 0x5c, 0xee (0x62 stays debt) |
| [PROOF-a1222-softap-slots.md](PROOF-a1222-softap-slots.md) | wifi_mode_set 0x34, 0xb8, 0xce; softap_set_config 0x41a, 0x446, 0xa6c |
| [PROOF-a1222-softap-config.md](PROOF-a1222-softap-config.md) | softap_set_config 0x24, 0x146, 0x430, 0x8da, 0x51e |
| [PROOF-a1222-coex.md](PROOF-a1222-coex.md) | cnx_auth_done 0x266; cnx_sta_scan_cmd 0x280, 0x284, 0x288, 0x28c, 0x292, 0x2b0, 0x2b6, 0x2bc |
| [PROOF-a1222-scan-profile-slots.md](PROOF-a1222-scan-profile-slots.md) | scan_profile_check 0x1ec, 0x2a4, 0x502, 0x586 |

If every proof is approved, the bodies grade strong except:
- ieee80211_ioctl_process (0x62 debt);
- scan_profile_check: hold (below), 5 table-NULL sites pending a ruling, and the no-op reset stub;
- setup_ratetable and phy_init, if the reviewer does not accept the conditional parts.

## Open items

- **scan_profile_check, table NULL.** The a1222-n80 and review-71 rulings put both windows out of
  domain. The proof (PROOF-a1222-scan-profile-tablenull.md) is written for review and is conditional
  on the g_ic+436 census. 0x47c is not claimed.
- **scan_profile_check stays held.** Its parse-output value check is held (see coordinator). The
  scan_reset_cipher_and_akm stub is still a no-op, so the 16 sites the audit lists under the real reset
  keep their credit only from preset state. That is the next fix for this body: model the reset's
  stores, or twin each site through a writer that survives it.
- **ieee80211_ioctl_process 0x62.** A NULL handler needs a census of the msg+4 stores at the 123
  ieee80211_ioctl call sites. Case 1 is labelled fail-closed until then.
- **Consistency.** cnx_sta_scan_cmd case 6 stubs `chm_check_channel_is_valid` to 1 with the band-mode
  word 0, on which the real function returns 0. The audit did not flag this; it is labelled anyway (coex).

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced and the generated tables in place
(oracle/README.md):

```sh
printf '%s\n' scan_profile_check wifi_softap_set_config ieee80211_phy_init ieee80211_setup_ratetable \
  ieee80211_recv_action esp_wifi_mesh_tx ieee80211_add_extcap ieee80211_ioctl_process wifi_mode_set \
  cnx_auth_done cnx_sta_scan_cmd wifi_set_channel_process wifi_set_protocol_process \
  wifi_station_set_config_local_2.constprop.0 > /tmp/keys.txt
python3 -B tools/regress.py --keys /tmp/keys.txt --report local/a1222.json --case-edges local/a1222-edges
python3 -B tools/ledger_sync.py local/a1222.json --without-evidence
```
