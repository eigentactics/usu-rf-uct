<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# cnx_auth_done 0x82 is never taken: sta_get_owe_data() never returns NULL

Author: strength-cnx (claude/n80-s-cnx), 2026-12-20.
**Review.** Approved with text changes by infeasible review 53 (2026-12-20); this revision applies them. Archive: the pinned C3
`libnet80211.a` (sha256 `ce1d11b7…1290`). Offsets are from the named function.

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| `cnx_auth_done` (`wl_cnx.o`) 0x82 | `beqz a0,.L1175` | falls through only | taken is infeasible |

Before the site, 0x76 calls `sta_get_owe_data` and 0x80 copies its result (`mv a1,a0`); a0 is
that result. The verify.py exemption note says the memcmp at 0x6c already dereferenced an earlier
result, so the two calls would have to disagree. That is a "faults first" style argument, so this
proof does not use it. It shows that the callee cannot return NULL at all.

**References from outside the body.** An all-offset, anchor-resolving census (`reloc_census.py`;
review 53 item 1) finds two `R_RISCV_CALL` at offset 0, from `ieee80211_sta_new_state` and
`esp_wifi_auth_done_internal`. The only other relocations into `.text.cnx_auth_done` are the 36
`R_RISCV_32` entries of its own switch table (`.rodata.cnx_auth_done`). They target local labels at
offsets 0x378..0x582, all past 0x82. So nothing enters the body between 0 and 0x82, and the
argument below does not depend on the callers anyway.

## 1. The callee returns g_wifi_nvs + 1052

`sta_get_owe_data` (`ieee80211_sta.o`, `.text.sta_get_owe_data`) is four instructions:
`lui a5,%hi(g_wifi_nvs)`, `lw a0,%lo(g_wifi_nvs)(a5)`, `addi a0,a0,1052`, `ret`. It is the only
definition in the pinned archives. No C3 ROM linker script binds the name, so the call resolves to
this body.

## 2. g_wifi_nvs always holds &s_wifi_nvs

Review 29 already approved this fact (`evidence/c3-snowball-07/smartconfig/proofs/PROOF-band-mode.md`
§2: "`g_wifi_nvs` … is set once, by `net80211_data_ptr_init`, to `&s_wifi_nvs`"). This package adds
an anchor-aware re-check (`g_wifi_nvs-writers.txt`). It follows the 2026-12-19 correction, under
which writer claims must resolve section anchors:

- `g_wifi_nvs` is a 4-byte object in `.data.g_wifi_nvs` of `ieee80211_nvs.o`. Its initial value is
  the data relocation `R_RISCV_32 s_wifi_nvs + 0`.
- **Stores.** `fieldflow.py` over all 17 pinned archives finds one store into the word:
  `net80211_data_ptr_init` (`ieee80211_api.o`) +0x1a, `sw a4,0(a3)`. That store addresses the word
  through the symbol (`R_RISCV_HI20`/`LO12_S g_wifi_nvs`), and a4 = `&s_wifi_nvs` (`lui`/`addi`
  `R_RISCV_HI20`/`LO12_I s_wifi_nvs`). The run also takes `ieee80211_nvs.o`'s anchor `.LANCHOR5`
  (offset 0 of `.data.g_wifi_nvs`) as an alias inside that member. The anchor matters only for the
  60 load-side relocations there (30 `HI20`, 23 `lw`, 7 `mv`), none of which stores.
- **No escapes.** There is no bulk write, no store through a widened pointer, and no escape of the
  word's address.
- **Relocation census.**
  - Every `R_RISCV_LO12_I g_wifi_nvs` (293) is a `lw`.
  - The seven `.LANCHOR5` address formations in `ieee80211_nvs.o` are used only as load bases.
  - No data relocation other than the initialiser names the word.
- **Outside the archives.** No C3 ROM symbol and no ESP-IDF v6.1.1 file names `g_wifi_nvs` or
  `s_wifi_nvs`.
- **Controls.**
  - Name positive control: the same tool and listings find both known writers of `g_ic`+440.
  - Anchor positive control (review 53 A2): `g_mesh_is_started` lives in `.dram1.2` of
    `ieee80211_mesh_quick.o` and is written only through `.LANCHOR4`. `fieldflow.py --follow
    mq.dis=g_mesh_is_started,.LANCHOR4,.dram1.2 0 1` finds both writers,
    `ieee80211_mesh_quick_init` +0x164 and `ieee80211_mesh_quick_deinit` +0x80.
  - Its negative: the name-only run (`g_mesh_is_started` alone) finds 0 writers. So an alias run
    is needed, and the alias path works.

So in every image, at every time, `g_wifi_nvs` = `&s_wifi_nvs`.

## 3. Conclusion

`sta_get_owe_data()` returns `&s_wifi_nvs + 1052`.
- `s_wifi_nvs` is a defined object: global, `.bss.s_wifi_nvs` of `ieee80211_nvs.o`, size 0x5cc = 1484.
- 1052 lies inside it, and 0 ≤ 1052 < 2048.

By the coordinator's 2026-12-18 non-NULL rule (b), the address of a defined object plus such a
constant is never 0. The value does not depend on the caller, the task, timing or any callback.
So a0 ≠ 0 at 0x82, and the taken arm is infeasible.

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced:

```sh
REPO=$PWD; A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a   # sha256 ce1d11b7…1290
D=$(mktemp -d); cd $D && ar x $A wl_cnx.o ieee80211_sta.o ieee80211_nvs.o ieee80211_api.o
riscv32-esp-elf-objdump -dr --disassemble=cnx_auth_done wl_cnx.o | sed -n '1,/ 84:/p'
riscv32-esp-elf-objdump -dr --disassemble=sta_get_owe_data ieee80211_sta.o
riscv32-esp-elf-objdump -dr --disassemble=net80211_data_ptr_init ieee80211_api.o
riscv32-esp-elf-readelf -sW ieee80211_nvs.o | grep -E 'g_wifi_nvs|s_wifi_nvs|LANCHOR5'
riscv32-esp-elf-readelf -rW ieee80211_nvs.o | grep -A2 'rela.data.g_wifi_nvs'
# writer census: listings of the 17 archives in tools/c3-radio-archives.sha256, concatenated as all.dis
riscv32-esp-elf-objdump -dr --no-show-raw-insn ieee80211_nvs.o > nvs.dis
python3 -B $REPO/evidence/c3-snowball-07/strength/lemma-Q/fieldflow.py --follow \
  nvs.dis=g_wifi_nvs,.LANCHOR5,.data.g_wifi_nvs all.dis=g_wifi_nvs,.data.g_wifi_nvs 0 4
python3 -B $REPO/evidence/c3-snowball-07/strength/lemma-Q/fieldflow.py all.dis g_ic,.bss.g_ic 440 4   # control
```

## Effect

With the site approved, `cnx_auth_done` (`branch_coverage` 33/34) has every other site two-way, and
can move partial → strong.
