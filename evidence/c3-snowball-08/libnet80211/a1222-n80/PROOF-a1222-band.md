<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# The band argument of ieee80211_phy_init is 1 (phy_init 0x9a, setup_ratetable 0xa6), for review

Author: claude/a1222-n80, 2026-12-22. Archive: the pinned C3 `libnet80211.a` (sha256 `ce1d11b7…1290`),
member `ieee80211_phy.o`. Offsets are from each function's start.

## Sites

| Body | Site | Test | Claim |
|---|---|---|---|
| ieee80211_phy_init | 0x9a | `bne s3,a5(=1)` | taken (band ≠ 1) is infeasible |
| ieee80211_setup_ratetable | 0xa6 | `bne s4,a5(=2)` | fall-through (band = 2) is infeasible |

`s3` in phy_init is its entry a1 (`mv s3,a1` at 0x46), and is callee-saved up to 0x9a.
`s4` in setup_ratetable is its entry a1 (`mv s4,a1` at 0x20), and is callee-saved up to 0xa6.
Fixture cases with a1 ≠ 1 are labelled beyond domain.

## 1. Callers of ieee80211_setup_ratetable

An all-archive relocation census (the 17 pinned archives, `objdump -r`) finds exactly two references,
both `R_RISCV_CALL`:
- ieee80211_phy_init +0x4a, which passes its own a1 unchanged (0x44..0x4a: `mv s0,a0`, `mv s3,a1`,
  `mv s1,a2`);
- ieee80211_set_user_sup_rate +0x4a. That function has no referrer and no ROM binding, and is
  `no-c3-caller` (approved site 0x52, PROOF-ieee80211_setup_ratetable §4).

So setup_ratetable's a1 is phy_init's a1, and §2 settles both sites.

## 2. Callers of ieee80211_phy_init: a1 = 1 at all 8 call sites

The census finds 8 `R_RISCV_CALL` and no other reference. The body is not in the C3 ROM linker
scripts and no ESP-IDF source names it.

| Caller | Offset | a1 |
|---|---|---|
| ieee80211_ifattach | +0xbc, +0xe0 | `li a1,1` at +0xb8, +0xdc |
| wifi_softap_start | +0x228 | `li a1,1` at +0x21c |
| wifi_create_softap | +0xb6 | `zext.b a1,s2`; s2 = chm_get_current_band() (+0x70, `mv s2,a0` +0x7c) |
| wifi_create_sta | +0xb2 | the same: s2 = chm_get_current_band() (+0x70, +0x7c) |
| ieee80211_update_channel | +0x17e | `li a1,1` at +0x172 |
| ieee80211_update_channel | +0x1be | a1 = s6 = (14 < byte vif+322 at +0x1a0) + 1 (§3) |
| ieee80211_protocol_attach | +0x16 | see below |

- `chm_get_current_band` and `chm_get_band_from_chan` (wl_chm.o) are each `li a0,1; ret`. They are
  the only definitions in the 17 archives, not ROM-bound, and named by no C3 ROM linker script
  (the same fact approved for wifi_set_channel_process 0x170, review 57).
- ieee80211_protocol_attach passes its own a1 (`zext.b a1,a1` at +0x8, no write before +0x16). Its
  4 callers (census: 4 `R_RISCV_CALL`, nothing else) pass:
  - ieee80211_set_phy_bw +0x4e and +0x86: a1 = chm_get_current_band() (`mv a1,a0` at +0x2e). No
    call and no other write of a1 lies between +0x2e and either call;
  - ieee80211_set_phy_mode +0xe2 and +0x178: `mv a1,s2` at +0xde and +0x174. Each is reached only
    after `bne s2,s4` falls through (+0xda, +0x170), where s4 = chm_get_current_band() (+0x44). So
    s2 = s4 = 1.

## 3. update_channel +0x1be (conditional)

- +0xf4 asserts the new channel byte c is in 1..14: the other arm logs and hangs.
- At +0x120, s8 = vif+322 (the current channel byte).
- +0x128: if c ≠ s8, +0x12c stores c to vif+322. Otherwise (.L593) the byte already equals c, and the
  path rejoins at +0x134 with nothing stored.
- So vif+322 = c ∈ 1..14 after +0x12c.
- The call at +0x1be is reached only when s8 = 14 (+0x1a4) and s7 ≠ 1 (+0x1aa).
- Its a1 = (14 < s6) + 1, where s6 is vif+322 re-read at +0x1a0. So a1 = 2 needs vif+322 > 14 at
  +0x1a0.

The window +0x12c..+0x1a0 contains:
- one wifi_log call (+0x15c). It is an app-hook point: under the 2026-12-21 log-hook ruling, a
  hooked public Wi-Fi API can run its handler inline on the Wi-Fi task;
- on the channel-14 path, ieee80211_phy_init (+0x17e), ieee80211_ht_deattach and
  ieee80211_set_phy_bw. None of them stores to +322 in the direct-store census below.

Direct-store census of offset 322 (`sb/sh/sw …,322(…)`) over libnet80211:
- wifi_softap_start +0x106 and +0x374;
- ieee80211_update_channel +0x12c;
- wifi_set_channel_process +0x118;
- wifi_set_band_process +0x166 (sh);
- cnx_connect_to_bss +0x13a;
- cnx_csa_fn_process +0x5e.

Every one of these stores a value in 1..14, by the producer analysis in
`../globals/PROOF-update-channel-local.md` §2–3:
- set_channel's primary passes the 1..14 gate;
- set_band needs band 2, which is rejected;
- softap_start stores N+1011 or a copied vif+322;
- connect stores ni+171;
- csa stores g_ic+0x1e4.

**Review 71: CONDITIONAL.**
- The dependency is wider than D1. The window's app-hook point runs handlers inline, so the values the
  listed producers store matter, not only the closure of the writer set.
- The .L596 path also passes vif+322 to chm_set_snd_chan as an interior pointer. That function stores
  only to vif+323, so it is harmless, but the proof should have listed it.
- This section is therefore conditional on PROOF-update-channel-local §2–3, including its lemma D1 and
  its ni+171 and ni+684 lemmas.

**Dependency (original text).** That file's lemma D1 (no store reaches vif+322 other than those listed) is points-to
analysis debt (`../pointsto/DEBT-pointsto.md`). This section is conditional on it, as that proof is.
If the reviewer does not accept a conditional proof, 0x9a and 0xa6 stay one-way debt. The labels
stand either way, because band 2 needs a vif+322 value no listed producer stores.

## 4. Conclusion

For a1 the claim holds unconditionally at 7 of the 8 call sites, and at update_channel +0x1be given
D1. So phy_init 0x9a is never taken, and setup_ratetable's band is never 2 (0xa6 always taken).

## Reproduce

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a
while read sha p; do riscv32-esp-elf-objdump -r $IDF_PATH/$p; done < tools/c3-radio-archives.sha256 \
  | grep -wE 'ieee80211_phy_init|ieee80211_setup_ratetable'      # 8 + 2 R_RISCV_CALL, nothing else
for f in ieee80211_ifattach wifi_create_softap wifi_create_sta wifi_softap_start ieee80211_update_channel \
         ieee80211_protocol_attach chm_get_current_band chm_get_band_from_chan; do
  riscv32-esp-elf-objdump -dr --disassemble=$f $A; done
riscv32-esp-elf-objdump -dr $A | awk '/^[0-9a-f]+ <[^.].*>:$/{f=$2} /\ts[bhw]\t[a-z0-9]+,322\(/{print f,$0}'
```
