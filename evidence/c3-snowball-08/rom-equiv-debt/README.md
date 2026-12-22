<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ROM-equivalence debt: per-item verdicts (rom-equiv lane, 2026-12-21)

This desk pass covers the items recorded as "open ROM-equivalence debt", `ROM_ONLY`, `group_c`,
`blocked-rom-equiv` or `PENDING_EQUIV` across the Wi-Fi and BT archives. It continues the
rom-equiv-01, triage-02, triage-03 and triage-04 work, which the private fixtures
`rom-equiv-01` and `rom-equiv-triage-04/pairs-read.json` hold. Host only: no board was used.
`verdicts.json` has one row per item.

## Method

- For each pair, `tools/rom-override/rom_equiv.py show NAME` was read together with both raw
  listings from `objdump --disassemble=NAME`:
  - the ROM copy from `esp32c3_rev3_rom.elf` (esp-rom-elfs 20260528);
  - the archive copy from the pinned member (sha256 in `sdk/c3-radio-archives.sha256`).
- No listing was cut at labels.
- Caller sets follow the 2026-12-18 ruling: they are the `C3_ROM_OVERRIDE` image's callers.
  - Flash callers are found from relocations: symbol, section symbol, and anchors with addends.
  - ROM callers are found from slot readers, using the snowball-07 `romflow-slot-readers.json`
    census, which was re-read by hand where it mattered.
- Dispatch questions follow the funcs-table initialisers in the pinned archives (`r_ip_funcs_ro`,
  `r_modules_funcs_ro`, `r_plf_funcs_ro`, `ble_base_funcs_reset`) and ESP-IDF's ROM linker
  scripts.
- Verdict words are triage-04's:
  - **EQUAL**: compiler-only, assert-line, dead-difference or designed-indirection;
  - **DIFFERS**: behaviour that only one copy has;
  - **pending**: an argument is missing, and the row names it.

## Verdicts

| Item | Archive | Verdict | What follows |
|---|---|---|---|
| `ieee80211_search_node` | libnet80211 | **pending, narrowed to one heap lemma** | stays in `PENDING_EQUIV`; see below |
| `wDev_IndicateAmpdu` | libpp | DIFFERS (placeholder: the rev3 ROM copy is a bare `ret`), **moot** | already terminal no-c3-caller; the debt closes |
| `ppGetTxQFirstAvail_Locked` | libpp | EQUAL (compiler-only) | no-c3-caller (desk 3); the debt closes |
| `hal_mac_is_low_rate_enabled` | libpp | EQUAL (compiler-only) | no-c3-caller (desk 4); the debt closes |
| `wDev_GetNoiseFloor` | libpp | EQUAL (designed indirection: `wDevCtrl_ptr`, compiler-only) | no-c3-caller (desk 4); the debt closes |
| `rssi_margin` | libpp | DIFFERS (re-confirmed) | stays `ROM_ONLY`/group_c; terminal disposition needs a ruling (R3) |
| `pm_enable_sleep_delay_timer`, `pm_disable_sleep_delay_timer` | libpp | DIFFERS (re-confirmed) | stay `ROM_ONLY`; terminal disposition needs a ruling (R3) |
| `vnd_hci_command_handler_wrapper` | libbtdm_app | **EQUAL** (compiler-only) | override is not a route (R4) |
| `llm_rpa_renew_to_handler` (static twin) | libbtdm_app | DIFFERS (archive assert stub, ROM full handler); **the archive static is discarded in a retail link** | propose no-c3-caller; correct the libbtdm_app README |
| 18 option-gated BT handlers (`PENDING_EQUIV`) | libbtdm_app | **pending on a domain ruling (R1)** | the gate bytes are identified; both values are 1 under the default config |
| 8 hook-gated BT bodies (`PENDING_EQUIV`) + 1 `PENDING_HIGH_SLOT` | libbtdm_app | pending (unchanged: the #1320 build guard) | no change |
| 3 held BT bodies (one hook-gated, one high-slot, one `ROM_ONLY`) | libbtdm_app | not examined (held; see coordinator) | — |
| `ppResortTxAMPDU` | libpp | not examined (held; see coordinator) | — |
| 6 coex pointer-slot bodies, `rom1_txpwr_cal_track` | libcoexist, libphy | closed earlier (snowball-07 `PAIRS-coex-6.md`; libphy `dispositions-supersede-05.json`) | — |

### `ieee80211_search_node`

triage-04 left one difference. The archive copy guards a1 (the frame header) against NULL in two
places:
- `beqz` before reading the ethertype bytes +12/+13 on the ifx 0 path;
- `bnez` before `cnx_node_search` on the ifx 1 path.

ROM has neither guard. Every other part of the pair reconciles, as triage-04 recorded:
- the `net80211_funcs` slots +4, +24 and +60;
- `g_ic_ptr` against `g_ic`.

The pair is EQUAL (dead-difference) once every caller is shown to pass a non-NULL a1. The
override image's caller set is:

| Caller | a1 | Status |
|---|---|---|
| flash `ieee80211_output_do` (+0xa4) | its own a1 (s6) | **non-NULL**: +0x16 `beqz a1` returns 258 before the call, and s6 is callee-saved across the only call in between (the osi lock) |
| flash `ieee80211_amsdu_send_check` (+0x56) | `*(*(eb+4)+4)` (s2) | dereferenced at +0x2a/+0x2e before the call. This is "faults first" (ruling 2026-12-18), so it is not a basis on its own |
| flash `ieee80211_amsdu_encap_check` (+0x4a) | `*(*(eb2+4)+4)` | open |
| flash `ieee80211_output_process` (+0xce, +0x1a6) | `*(*(eb+4)+4)` | open |
| ROM `ieee80211_output_process` through `net80211_funcs`+28 (0x40044102) | `*(*(eb+4)+4)` (s8) | open |

No other ROM reader of slot +28 appears in the rev3 census. A flow-insensitive cross-check
confirms it:
- it took every rev3 function that names `net80211_funcs` and every `lw …,28(…)` in it;
- the other hits are stack reloads, eb+28 flag loads that `slli`/`srli` consume, and one jump
  through `g_esp_mesh_quick_funcs_ptr`+28 in `sta_input`.
rev0 and rev101 are outside the default `ESP32C3_REV_MIN_3` domain. Every open row needs the same fact:
for every eb that reaches the TX output path, `eb+4` (the lldesc) and `lldesc+4` (the frame
buffer) are non-NULL. That is the points-to lane's L-EB4 plus a buffer-pointer lemma on `lld+4`
(`pointsto/eb/README.md`; `pointsto/DEBT-pointsto.md`: no lemma closed).
- `esf_buf_alloc_dynamic` sets both fields.
- The static type-5 ebs leave `eb+4` at 0 (eb README).
- So the lemma also needs type 5 to stay off these paths.

**What unblocks it:** a closed L-EB4/L-LLD4 lemma, or a reviewed proof of the same fact. Then:
1. move the name from `PENDING_EQUIV` to `TRIAGE_04_EQUAL`;
2. **desk:** run `rom_override.py ledger` and the override image build;
3. **board:** an apiz1r-style `C3_ROM_OVERRIDE` round with `ieee80211_search_node` in
   `C3_ROM_OVERRIDE_ONLY`. Ordinary STA traffic enters it from `ieee80211_output_process`, so
   the queue-item-2 scenario z1 is enough.

### Wi-Fi bodies with no caller in either image (the 2026-12-18 debt class)

- `wDev_IndicateAmpdu`, `ppGetTxQFirstAvail_Locked`, `hal_mac_is_low_rate_enabled` and
  `wDev_GetNoiseFloor` already carry a terminal no-c3-caller disposition.
- This read agrees with triage-02 on the three EQUAL pairs:
  - `ppGetTxQFirstAvail_Locked`: ROM computes `48*q` with shifts and selects with
    `seqz; neg; and`, where the archive uses `mul` and a branch;
  - `hal_mac_is_low_rate_enabled`: the same MMIO test, materialised differently;
  - `wDev_GetNoiseFloor`: ROM reaches `wDevCtrl` through `wDevCtrl_ptr`, which the archive's
    `wdev_data_init` sets to the same anchor (`.LANCHOR2`, the `.data.wDevCtrl` object) that the
    archive copy addresses. ROM sign-extends in a register where the archive reloads the byte.
- So none of these is a behaviour question. The debt was only that no caller exists to grade, and
  under the 12-21 BT ruling (the `wDev_IndicateAmpdu` precedent) no-c3-caller closes it.
- No board action.

### `rssi_margin`, `pm_enable_sleep_delay_timer`, `pm_disable_sleep_delay_timer`

These are re-confirmed as DIFFERS.
- **`pm_enable_sleep_delay_timer`**: the archive copy ends with a store of 1 to `g_pm+440`, and
  ROM has no store.
- **`pm_disable_sleep_delay_timer`**: the archive copy stores 0 to `g_pm+440` before the
  tail call, and ROM has no store.
- **`rssi_margin`**: `rom_equiv.py` classes it `differs`. The constant sets differ as triage-02
  hazard 4 describes (a signed 127 sentinel against unsigned-byte comparisons).

The image reads `g_pm+440` in `pm_wake_done`, so the difference is live in domain. Retail runs
the ROM copies, so our C (graded against the archive) cannot stand in for them, and no board
action exists.

Note: the ledger has `pm_disable_sleep_delay_timer` as `whole`, from a pre-05975e31 override
receipt. The receipt is a reach fact and stays valid, but the C it reached differs from what
retail runs.

### `vnd_hci_command_handler_wrapper`

**EQUAL.** Both copies tail-call `r_modules_funcs_p`+628 (`r_vnd_hci_command_handler`). The
only difference is the scratch register that holds the target: ROM uses t1, the archive a5. The
target reads a0..a3 only (C6-5), so a5 is dead at the jump.

Retail reaches the ROM copy (0x400317c4) through ROM's `vshci_msg_handler_tab` (rodata
0x3ff1b57c, message 0x1105). That table is behind ROM `TASK_DESC_VSHCI`, which ROM
`r_vshci_init` registers (ip slot +1320, called from flash `esp_vshci_init`). No flash code names
the wrapper. The override image therefore cannot route a caller to our C: the referrer is ROM
rodata, and the C is already selectable in `bodies-bt.json`.

With this verdict the C and the code retail runs are equal, but reach of *our C* is impossible in
any image (R4).

### `llm_rpa_renew_to_handler` (the static twin)

The two copies differ:
- the archive member `llm_task.o` holds a LOCAL 38-byte body: `r_assert_err(0, "llm_task.c", 163)`
  through `r_plf_funcs_p`+8, then `return 0`;
- ROM has a LOCAL full handler of the same name at 0x4002dc2c, which uses `p_llm_env`+196 and
  `r_modules_funcs_p`+196.

In a default image neither of them is the handler for message 6:
1. `r_ip_funcs_ro` slot +0x558 names `r_llm_msg_handler_tab_p_get`. `esp32c3.rom.bt_funcs.ld:717`
   binds that name to ROM, whose body returns ROM's `llm_msg_handler_tab` (0x3ff1b208), not the
   flash table.
   - The flash `.rodata.llm_msg_handler_tab` is the archive static's only referrer, and its only
     referrer is the flash `r_llm_msg_handler_tab_p_get`.
   - So under `--gc-sections` the archive static should not be linked at all.
   - This contradicts the libbtdm_app README ("its `llm_msg_handler_tab` still reaches the retail
     body").
2. `ble_base_funcs_reset` stores `r_ke_task_schedule_hack` at `r_modules_funcs`+380.
   - That scheduler first asks `r_modules_funcs`+972 (`r_ke_task_handler_get_overwrite`), which
     maps message 6 to `llm_rpa_renew_to_handler_hack` (`llm.o`).
   - ROM's static copy runs only if some lookup bypasses the overwrite. ROM
     `r_ke_task_handler_get` has no direct ROM caller (only its stub).

**Link check (build host, 2026-12-21).** `tools/check-ble-workload.sh retail` was built at main
100692af (ELF sha256 `16842f08…86ea0f`, NimBLE host, `CONFIG_BT_CTRL_BLE_SECURITY_ENABLE=y`).
- Its map lists both `.text.llm_rpa_renew_to_handler` and `.rodata.llm_msg_handler_tab` of
  `llm_task.o` under "Discarded input sections".
- `nm` shows `llm_rpa_renew_to_handler` = 0 (A, `ble_test.ld`) and `r_llm_msg_handler_tab_p_get` =
  0x400013bc (A, ROM). `llm_rpa_renew_to_handler_hack`, `r_ke_task_schedule_hack` and
  `r_ke_task_handler_get_overwrite` are linked from flash.

So the archive static is **not linked in retail**. Its only referrer is a discarded table, and no
image we build can call it. Proposed disposition: **no-c3-caller**, by the same reasoning as the
12-21 BT ruling, because the ROM twin is a different (LOCAL, unbound) function. The libbtdm_app
README sentence "its `llm_msg_handler_tab` still reaches the retail body" should be corrected. The
same map also discards `.text.vnd_hci_command_handler_wrapper`, which is consistent with the
previous section.

### Option-gated BT handlers (18)

Each archive handler calls `r_plf_funcs_p`+240 and tests one byte of the result. ROM has no gate.
- Slot 240 holds `r_sdk_config_get_opts_ext`, which is flash, not ROM-bound. It returns
  `&sdk_cfg_opts_ext` (sdk_config.o, .bss, 40 bytes).
- Its only direct writer is `sdk_config_set_opts_ext`. That copies 40 bytes from
  `esp_bt_controller_config_t`+32, and `btdm_controller_init` +0x1dc..+0x1e0 is its only caller.
- With the ESP-IDF v6.1.1 `esp_bt.h` layout:
  - byte +24 is `ble_50_feat_supp` (cfg+56). It gates `hci_le_set_phy_cmd_handler`,
    `ll_phy_req_handler`, `ll_phy_rsp_handler`, `llc_op_phy_upd_ind_handler`,
    `lld_phy_upd_cfm_handler` and `r_lld_adv_dynamic_pti_process`.
  - byte +32 is `enc_en` (cfg+64). It gates the 11 encryption handlers and
    `lld_con_param_upd_cfm_handler`.
- With `BT_CONTROLLER_INIT_CONFIG_DEFAULT()` under the default sdkconfig plus BT, both bytes are 1:
  - `enc_en` = `BLE_SECURITY_ENABLE` = `CONFIG_BT_CTRL_BLE_SECURITY_ENABLE` (default y);
  - `ble_50_feat_supp` = `CONFIG_BT_BLE_50_FEATURES_SUPPORTED` (Bluedroid, the default host;
    default y).
- `esp_bt_controller_init` validates neither field.

So the verdict turns on the domain (R1):
- **If the BT controller config is pinned to the default initialiser:** the gate is always taken
  the ROM way, and the 18 pairs become EQUAL (dead-difference). They still need a CFG-based
  writer census of `sdk_cfg_opts_ext` through the returned pointer. A windowed scan of 138 flash
  readers of slot 240 found no store through the result, but that is indicative only.
  - **Desk:** move the 18 to `TRIAGE_04_EQUAL`, then rebuild `removed-romov`.
  - **Board:** the existing BLE connection rounds in `removed-romov` (with `C3_BLE_SMP=ON` for
    the encryption handlers; PHY-update commands over VHCI for the PHY handlers).
- **If the 2026-12-18 hand-written-config ruling extends to `esp_bt_controller_config_t`:** an
  application may pass `enc_en = false` or `ble_50_feat_supp = false`, so the archive rejects
  where ROM proceeds. All 18 are then terminal DIFFERS and move to `ROM_ONLY`.

## Rulings needed

- **R1.** Does the 2026-12-18 hand-written `wifi_init_config_t` ruling extend to
  `esp_bt_controller_config_t`, for `enc_en` and `ble_50_feat_supp`? This decides the 18
  option-gated pairs either way.
- **R2.** (Information.) `ieee80211_search_node` waits only on the eb lemma. Should the points-to
  lane take L-EB4 plus `lld+4` as its next target?
- **R3.** A terminal disposition for `ROM_ONLY` bodies whose ROM copy is live and differs
  (`rssi_margin`, `pm_enable_sleep_delay_timer`, `rx11NRate2AMPDULimit`, ...). Our C can never
  run in place of retail, and neither no-c3-caller nor rig-gap fits.
- **R4.** May an EQUAL verdict plus a silicon hit on the ROM copy count toward coverage for
  `vnd_hci_command_handler_wrapper`? The hit would be a JTAG hardware breakpoint at 0x400317c4
  while a vendor HCI command is sent over VHCI. Otherwise it needs a terminal disposition like R3.
- **R5.** `llm_rpa_renew_to_handler`: no-c3-caller, based on the retail link map. The
  libbtdm_app README paragraph also needs a correction (another lane's file, so it is not edited
  here).

## Rulings applied (coordinator, 2026-12-21)

- **R1:** the 18 option-gated handlers left `PENDING_EQUIV` and are now `ROM_ONLY`
  (`rom_override.RULED_1221_ROM_ONLY`).
- **R3:** no-c3-caller, with the note "ROM copy runs instead, differs", for the non-held `ROM_ONLY`
  candidates:
  - libpp: `rssi_margin` (which leaves group_c) and `pm_enable_sleep_delay_timer`;
  - libbtdm_app: the 18 above plus 11 more.
  - Not applied:
    - the five CCA bodies and `lld_con_estab_ind_handler`, which are already
      disabled-by-esp-idf;
    - the `whole` entries;
    - held bodies.
- **R5:** `llm_rpa_renew_to_handler` is no-c3-caller.
- **R2:** goes to the points-to lane.
- **R4:** a JTAG hit on the EQUAL ROM copy counts. It is a board item for
  `vnd_hci_command_handler_wrapper`.

## Regenerate

    . ~/esp/esp-idf/export.sh
    for n in ieee80211_search_node wDev_IndicateAmpdu ppGetTxQFirstAvail_Locked \
             hal_mac_is_low_rate_enabled wDev_GetNoiseFloor rssi_margin \
             pm_enable_sleep_delay_timer pm_disable_sleep_delay_timer \
             vnd_hci_command_handler_wrapper; do
        python3 -B tools/rom-override/rom_equiv.py show $n
    done
    # raw listings: riscv32-esp-elf-objdump -dr --disassemble=NAME <member.o>  and
    #               riscv32-esp-elf-objdump -d --disassemble=NAME esp32c3_rev3_rom.elf
    # static twin (rom_equiv.py has no row): objdump -d --start-address=0x4002dc2c \
    #     --stop-address=0x4002dc6c esp32c3_rev3_rom.elf; objdump -dr -j .text.llm_rpa_renew_to_handler llm_task.o
    # gate bytes: objdump -d --disassemble=<handler> libbtdm_app.a members; readelf -r plf_funcs.o (slot 0xf0)
