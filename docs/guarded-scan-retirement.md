<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Guarded scan retirement experiment

> **Historical record (2026-11-28).** This page records two steps as they were carried out: first
> the two helpers `scan_check_hidden` and `check_bss_queue`, then (under "Retirement board
> acceptance") the seven scan sections listed below. All nine are C in today's image and
> `link_owners.py` reports zero retail-owned sections, so the opening list is no longer current.
> Three more things have changed since:
> - The two helpers, and `free_bss_info` and `clear_bss_queue`, were graded on the host oracle on
>   2026-12-06 (`strong` in the ledger). "Board-only" below describes the state at the time.
> - Since 2026-12-05 the ledger does not credit the board runs on this page as reach for the
>   getter, converter, destructor and queue-drain bodies. `wifi_get_ap_record_process` and
>   `wifi_copy_ap_record` have no host grade and are `candidate` (`reach-unclear`); `free_bss_info`
>   and `clear_bss_queue` are `candidate` (`reach-unclear`) too. The two helpers and the seven
>   sections are `whole` with reach receipts.
> - The logs are in an ignored local directory and are not published, and
>   `queue-campaign-verify.py` is not in this repository.

This experiment removes only `scan_check_hidden` and `check_bss_queue` from
retail ownership in the cumulative removed Wi-Fi image.  It does not change
either implementation or verifier policy.  The remaining retail-owned scan
sections are:

- `scan_parse_beacon`
- `scan_add_ssid.isra.0`
- `scan_add_ssid_do.constprop.0`
- `scan_add_owe_channel`
- `scan_owe_trans_bssid_valid`
- `scan_send_probe`
- `scan_parse_owe_opclass_chan.constprop.0.isra.0`

## Existing evidence and limits

Both retired helpers are historical board-only pilots.  Running

```sh
python3 -B tools/regress.py scan_check_hidden check_bss_queue
```

reports zero host-graded bodies and identifies both as board-only.  There is
therefore no host fixture or host negative control to reproduce.  Do not infer
host differential coverage from the successful build.

The independent retail comparisons are the on-device fixtures documented in
[beacon-oracle.md](beacon-oracle.md):

- `scan_check_hidden` agreed with retail on 32,897 inputs: the captured visible
  SSID, every representable payload length, every all-zero payload, and each
  possible first nonzero position.  Visible SSIDs are the negative control for
  an implementation that treats every element as hidden.
- `check_bss_queue` agreed with retail for an empty queue, a first-entry hit, a
  later-entry hit, and a populated miss.  Every call checked that the Wi-Fi
  mutex was released.  The later hit and miss are negative controls for a
  head-only or unconditional-match implementation.

The cumulative removal image cannot run those comparison helpers because the
retail aliases are intentionally absent.  Acceptance therefore required a
paired board workload, recorded below.

## Host-valid experiment

The initial experiment tree, built cleanly on $RIG_HOST with
`tools/check-wifi-workloads.sh`, produced removed ELF SHA-256
`6aa4f92edcc7ae43cd9427e27d4b79cab65dcf9b73a91c43494760cffdb0c9f0` and
application SHA-256
`f5ebadf8b379dc13d570ac89214a6e1b35880ef270d0ba7eb486f4299bfe1fa4`.
The link audits report:

- `scan_check_hidden` at `0x4200fbde`, owned by
  `libmain.a(scan_check_hidden.c.obj)`;
- `check_bss_queue` at `0x4200fcfa`, owned by
  `libmain.a(check_bss_queue.c.obj)`;
- seven retail-owned scan sections, all from `ieee80211_scan.o`;
- 1,467 linked ledger bodies and zero unknown owners.

The general host unit suite passes 25/25.  Generated reports are intentionally
kept under ignored `local/`; the reproducible ownership gate is
`tools/check-wifi-workloads.sh` without board arguments.

## Board acceptance

Queue job `20261128T082716-6b9514` passed two clean paired rounds on rig p11.
Both rounds passed the eleven-step queue/ownership/output comparison, all five
destructor cases, and the zero-, one-, and three-node queue event comparison.
The removed image observed both replacement bodies from linked callers in its
exact ELF:

- `scan_check_hidden` returned to `scan_profile_check` at `0x42026368`;
- `check_bss_queue` returned to `sta_input` at `0x4203769e`.

The per-round serial logs and caller audits are under the ignored local result
directory `local/cumulative-check/boardq/20261128T082716-6b9514/`.  The
reproducible acceptance command was:

```sh
C3_BOARDQ=$RIG_HOST_2 C3_ROUNDS=2 \
  C3_AP_PSK=<primary-rig-psk> C3_PROBE_PSK=<probe-rig-psk> \
  C3_SOFTAP_CLIENT=ON C3_EXTRA_WORKLOADS=ON C3_API_LINK_SMOKE=ON \
  tools/check-wifi-workloads.sh
```

Keep two distinct BSSIDs visible on the selected channel.  Future regression
runs must retain all of these automated checks:

1. `verify-getter-pilot.py` matches the retail and removed eleven-step queue,
   ownership, and public-record sequence.
2. `queue-campaign-verify.py` matches the lock/unlink/unlock event streams for
   zero-, one-, and three-node queues.
3. The caller audit observes both `scan_check_hidden` and `check_bss_queue` in
   each removed-image round and attributes their return addresses to linked
   callers in that exact ELF.
4. The normal passive scan, WPA2 station association, SoftAP client, extra
   workloads, and API smoke all complete in both retail and removed images.

These probes establish that the two C bodies are live in ordinary Wi-Fi and
that queue ownership remains equivalent.  They do not broaden the supported
domains of the seven retained guarded scan bodies.

## Remaining guarded-section blockers

| Section | Smallest useful next evidence |
| --- | --- |
| `scan_parse_beacon` | Active scan, hidden SSID, channel mismatch, repeat/update, WPS/coexistence, OWE and malformed/optional IE profiles outside its current fixed-channel passive guard. |
| `scan_add_ssid.isra.0` | Queue limit/eviction, allocation failure, equal RSSI, optional population, mesh and OWE insertion paths. |
| `scan_add_ssid_do.constprop.0` | Real optional allocations, callback effects, and additional security and PHY profiles. |
| `scan_add_owe_channel` | OWE transition AP coverage for insertion, duplicate displacement and every rejection path. |
| `scan_owe_trans_bssid_valid` | Null, group, self and distinct transition BSSIDs from real parser callers. |
| `scan_send_probe` | Active-scan broadcast/specific SSID, LR duplicate, peer selection and index-advance traces from both callers. |
| `scan_parse_owe_opclass_chan.constprop.0.isra.0` | Real absent/short, one-byte remainder, valid opclass/channel and extra-length OWE transition IEs from both callers. |

## Retirement board acceptance

The seven sections above are now complete C in the cumulative removed image
(`agent/scan-parse-beacon`), and `link_owners.py` reports zero retail-owned
sections. Queue job `20261128T182032-49da8c`, built from `a5c97f0`, passed two clean
paired rounds on rig p11. The rounds ran in the order retail first, then source first. Each round also passed all existing checks:

- the eleven-step getter pilot;
- the five destructor cases;
- the zero-, one- and three-node queue events;
- the retained caller observations;
- WPA2 association, SoftAP client, extra workloads and API smoke.

The new checks are the `SCANPROF` comparison and the seven-body caller audit. The removed ELF SHA-256 starts
`784c03f6`, and the application SHA-256 starts `38822774`. Per-round logs, `air.pcap`,
`scan-profiles.json` and `link-audit.json` are in the ignored directory
`local/cumulative-check/boardq/20261128T182032-49da8c/` on $RIG_HOST_2.

```sh
C3_BOARDQ=local C3_ROUNDS=2 C3_AP_PSK=<primary-rig-psk> C3_PROBE_PSK=<probe-rig-psk> \
  C3_SOFTAP_CLIENT=ON C3_EXTRA_WORKLOADS=ON C3_API_LINK_SMOKE=ON \
  tools/check-wifi-workloads.sh
```

### Rig

The p11 rig now has an optional OWE-transition pair. It is declared as `"owe"` in
`rigs.json` (see `boardq-rigs.example.json`) and started by
`tools/owe_pair.py`. hostapd runs two BSSes on the spare card `wlx020000000008`
on channel 11:

- `02:43:33:45:58:11`, `C3-Explore-OWE-Open`: an open BSS. Its OWE transition
  element names the OWE BSS and appends operating class 81 and channel 11. It is
  supplied through `vendor_elements`, because hostapd 2.10 writes the element
  without band information.
- `02:43:33:45:58:12`, `C3-Explore-OWE`: a hidden BSS with `wpa_key_mgmt=OWE`,
  `ieee80211w=2` and `owe_transition_ifname`. It carries hostapd's own element
  (BSSID and SSID only), so both element forms are on the air.

The board's captured beacons confirm both elements byte for byte. Rigs without
`"owe"` still run. The checker records their OWE rows as `skipped`, and the
caller audit then does not require the three OWE helpers.

### Profiles

The removed and retail images agreed in both rounds on every controlled BSSID.
They agreed on presence, SSID bytes, channel, authmode and ciphers.

| Profile | Station config | Controlled result, both images and both rounds |
| --- | --- | --- |
| `passive_hidden_plain`, show_hidden | default | primary (WPA2, auth 3); open (auth 0); hidden OWE with empty SSID (auth 9 = OWE, CCMP/CCMP) |
| `active_wildcard`, show_hidden | open SSID, `owe_enabled` | same three |
| `active_specific_ap` | same | primary only |
| `active_specific_owe` | same | hidden OWE, from its probe response with SSID `C3-Explore-OWE` |
| `passive_visible`, no show_hidden | same | primary and open; the hidden OWE BSS is dropped in both images |
| `passive_hidden`, show_hidden | same | all three; hidden OWE with empty SSID |
| `eviction`, `max_scan_ap_num=2`, no show_hidden | same | 2 kept out of 6 visible: primary and open, the two strongest; RSSI gap 4-6 dB, unambiguous |

Note one difference between rounds. In the first image captured in round 1 (retail), the
`active_specific_owe` scan was empty on its first attempt and found the BSS on
its single repeat. That is a `SCANPROF retry` line.

### Caller evidence

Every distinct caller is recorded on the board (`RATE callers`), and each return
address is attributed to a call site in the exact removed ELF. Both rounds recorded the same callers:

| Body | Observed linked callers |
| --- | --- |
| `scan_parse_beacon` | `sta_recv_mgmt` (call at `0x4203b22c`) |
| `scan_add_ssid` | `queue_scan_result`, at both of its call sites (`0x420266fc` and `0x420267b2`) |
| `scan_add_ssid_do` | `scan_add_ssid` (`0x4202a618`); `scan_parse_beacon`, new connection-manager node (`0x420270c4`) |
| `scan_send_probe` | `scan_op_start` (`0x42038aa4`) |
| `scan_owe_trans_bssid_valid` | `open_transition_bss` (`0x42026230`), `owe_transition_bss` (`0x420264f2`) |
| `scan_parse_owe_opclass_chan` | `scan_add_ssid` (`0x4202a5e8`) |
| `scan_add_owe_channel` | `scan_add_ssid` (`0x4202a69c`), with the open BSS's channel 11 |

The six former file-local clones are traced as `--helper` bodies. For each one,
the audit checks that the retail clone is not linked, either as
`scan_add_ssid.isra.0` or as a second definition of the same name. Each round
must reach all seven bodies (`--require-reached`).

### Retail-versus-removed findings

- Job `20261128T181227-e58da1` (`ffec137`, profiles without the retry) failed the
  `SCANPROF` comparison in round 1. In `active_specific_owe`, only the removed
  image listed the hidden OWE BSS. The round's sniffer shows why: the retail
  image sent its probe request for `C3-Explore-OWE` and got no probe response
  from `:12`, while the removed image got one. In round 2, both images listed the
  BSS. The miss is therefore on the air, not in the C. Both images now repeat an
  empty specific-SSID scan up to twice, and the checker itself is unchanged. That job's caller
  audit, run separately, attributed all seven bodies to the same callers.
- No difference was seen in job `20261128T182032-49da8c`.

A negative control on real logs: changing the removed image's hidden OWE record
from authmode 9 to 0 in round 2's log makes the checker fail with
`passive_hidden: owe_hidden authmode retail=9 removed=0`. The
`test_verify_scan_profiles.py` suite covers the other failure modes: a hidden
BSS kept by only one image, eviction over the cap, and an unambiguous survivor
difference.

### Not exercised on hardware

- `scan_send_probe` from `scan_parse_beacon`. That path is the passive-channel
  hidden-AP probe. Channel 11 is an active channel in the default country, so
  only `scan_op_start` called it. The LR duplicate probe and the BSSID-directed
  peer were also not exercised.
- The transition branch of `scan_parse_beacon` that calls `scan_add_ssid` and
  `scan_parse_owe_opclass_chan` directly was never entered, so those
  call sites were not observed. The open BSS reached `open_transition_bss`, but
  each insertion went through `queue_scan_result`. `scan_profile_check` never
  called either OWE helper.
- Eviction of a controlled BSS. The two controlled BSSes visible without
  show_hidden were the two strongest, so only environment APs were evicted. The
  hidden OWE BSS is not listed without show_hidden in either image, so three
  controlled BSSes are never visible together in that scan. Equal-RSSI insertion
  order, allocation failure, mesh, WPS, HT 20/40 coexistence, channel mismatch and
  malformed or optional elements still have host evidence only (see
  [scan-beacon-fixture.md](scan-beacon-fixture.md)).
- The rejection paths of `scan_owe_trans_bssid_valid` (null, group or self
  BSSID) and the absent, short or one-byte-remainder transition elements were
  not tested. The rig carries only valid elements; malformed-beacon injection
  from the monitor card is not implemented.
