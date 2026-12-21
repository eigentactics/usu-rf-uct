<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_setup_ratetable 0x52 never falls through (the VAP argument is never NULL)

Author: strength-cnx (claude/n80-s-cnx), 2026-12-20.
**Review.** Approved with text changes by infeasible review 53 (2026-12-20); this revision applies them. Archive: the pinned C3
`libnet80211.a` (sha256 `ce1d11b7…1290`), member `ieee80211_phy.o`. Offsets are from the named
function.

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| `ieee80211_setup_ratetable` 0x52 | `bnez s0,.L40` | taken only | the fall-through (s0 = 0: `wifi_log`, then `j .` at 0x7a) is infeasible |

The arm rule is the coordinator's 2026-12-18 ruling: arguments are judged from the real callers.
The proof is a dominating guard in the only caller that can run. It does not use the domain
sentence, task ordering or callbacks.

## 1. s0 is the first argument at 0x52

`mv s0,a0` at 0x1a. The only code between that and 0x52 on any path is the OS-adapter call at 0x24
(`g_osi_funcs_p` slot 372, `_wifi_malloc`), a psABI call with s0 callee-saved, and the branch 0x26.
`.L38` (0x52) has the single predecessor 0x26 `bnez a0,.L38`. The other path from 0x26 logs and
returns at 0x50. The later `lw s0,24(sp)` at 0x44 belongs to that return.

## 2. Every reference to the body

Across the 17 pinned archives (`tools/c3-radio-archives.sha256`, `objdump -dr` and `readelf -rW`),
only two relocations name `ieee80211_setup_ratetable` or its section `.text.ieee80211_setup_ratetable`:

| Referrer | Relocation | a0 at the call |
|---|---|---|
| `ieee80211_phy_init` +0x4a | `R_RISCV_CALL` | the caller's own entry a0 (§3) |
| `ieee80211_set_user_sup_rate` +0x4a | `R_RISCV_CALL` | n/a: the caller never runs (§4) |

**References from outside the body (review 53, C0).** An all-offset, anchor-resolving census
(`reloc_census.py`; review 53 item 1 with its own tool) lists every relocation in the 17 pinned
archives that names the body or lands in its `.text.<name>` section through any local, anchor or
section symbol, at any addend. It finds only the two `R_RISCV_CALL` at offset 0 above. No address is taken, and no reference enters
the body anywhere but its start.

There is no `HI20`/`LO12` or data (`R_RISCV_32`) reference, so the address is never taken. No C3
ROM linker script (`components/esp_rom/esp32c3/ld/*.ld`) and no ESP-IDF v6.1.1 source or header
names it.

## 3. The call from ieee80211_phy_init: a0 ≠ 0 by a dominating guard

In `ieee80211_phy_init`:
- 0x1a is `bnez a0,.L55`. Its fall-through 0x1c..0x3e logs, and 0x42 is `j .` (an assert hang), so
  only the taken edge continues.
- `.L55` (0x44) has 0x1a as its only predecessor.
- No instruction from 0x0 to 0x1a writes a0: the prologue stores, a `lui`/`addi` into a5, and
  `lw s4,16(a5)`.
- 0x44..0x48 are `mv s0,a0`, `mv s3,a1` and `mv s1,a2`, which leave a0 unchanged. 0x4a calls
  `ieee80211_setup_ratetable` with that a0.

So a0 ≠ 0 at every execution of the call, however `ieee80211_phy_init` itself was entered.

## 4. ieee80211_set_user_sup_rate never runs

- No relocation in the 17 pinned archives names `ieee80211_set_user_sup_rate` or its section: no
  call, no address.
- No C3 ROM linker script binds it.
- No ESP-IDF v6.1.1 file names it, so it is not public API.

Under the 2026-12-18 ruling (coex batch 4: exported but undeclared functions are in domain only
via real in-domain callers), it has no execution in domain. Its call at +0x4a never happens.

The same facts are already recorded as its `no-c3-caller` disposition, which was checked three
ways (`../dispositions.json`, key `ieee80211_set_user_sup_rate`).

## 5. Conclusion

Every in-domain entry to `ieee80211_setup_ratetable` comes from `ieee80211_phy_init` +0x4a with
a0 ≠ 0. So s0 ≠ 0 at 0x52, and the fall-through is infeasible.

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced:

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a   # sha256 ce1d11b7…1290
D=$(mktemp -d); cd $D && ar x $A ieee80211_phy.o
for f in ieee80211_setup_ratetable ieee80211_phy_init ieee80211_set_user_sup_rate; do
  riscv32-esp-elf-objdump -dr --disassemble=$f ieee80211_phy.o; done
# every relocation naming the body or the dead caller, over the 17 pinned archives
while read sha p; do riscv32-esp-elf-objdump -r $IDF_PATH/$p; done < $OLDPWD/tools/c3-radio-archives.sha256 \
  | grep -E 'ieee80211_set(up_ratetable|_user_sup_rate)'
# two R_RISCV_CALL ieee80211_setup_ratetable at 0x4a (in .text.ieee80211_phy_init and in
# .text.ieee80211_set_user_sup_rate), plus the two sections' own "RELOCATION RECORDS FOR" headers;
# nothing names ieee80211_set_user_sup_rate itself
grep -rn 'ieee80211_set_user_sup_rate\|ieee80211_setup_ratetable' $IDF_PATH/components \
  --include='*.c' --include='*.h' --include='*.ld' --include='*.lf'   # no output
```

## Effect

With the site approved, `ieee80211_setup_ratetable` (`branch_coverage` 7/8) has every other site
two-way, and can move partial → strong.
