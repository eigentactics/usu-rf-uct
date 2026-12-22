<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libbtdm_app fixture-hook, value and counted-arm audit (bt-audit, 2026-12-21)

This applies to `libbtdm_app.a` the audit that libnet80211 got on 2026-12-20
(`../../libnet80211/hook-audit/README.md` and `VALUE-AUDIT.md`), as the coordinator's BT strength
ruling of 2026-12-21 assigned. Scope: every graded entry with the pinned archive's SHA-256
(2c503e2f…), under both spellings (`libbtdm_app.a` and
`components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a`). That is **1,515 bodies**, all
graded by rv32-capacity (`oracle/rv32/verify.py`); 1,138 were `strong`. Held bodies were run like
the rest but appear here only as counts: held (private); see coordinator. The domain is the BT
domain of the 2026-12-21 rulings (default sdkconfig plus `CONFIG_BT_ENABLED=y`, HCI through
`esp_vhci_host_send_packet`, app-settable `esp_bt_controller_config_t` fields per ruling R1).

Base: main `6e3e6d70`. The generated case pools and tables (`btdm_cases/`, `calleeargs_*.json`,
`tools/rom-survey/*.json`) were the ones bt-strength regraded with; all 1,515 bodies pass on them.

## 1. Hook windows (`hits.json`)

`tools/hook_audit.py` (unchanged method; see the libnet80211 README) ran over all 1,515 bodies. One
change to the tool: it named a Python writer only when the frame was a `*_callbacks.py` file or
verify.py, so libbtdm_app's fixture modules (`btdm_app_fixtures/*.py`, `btdm_world.py`) came out as
verify.py's `run`. The innermost oracle/rv32 frame now wins, with verify.py as the fallback, and a
verify.py fallback also names the innermost frame outside the tool.

**Result: 116 hit groups in 70 bodies.** 28 groups in 12 bodies are held. The other **88 groups
(58 bodies) are all class (a)**: a retail writer makes that change in that window. None is
class (b) on the window alone; the value check (part 2) is where cases fall.

| Writer | Groups | Bodies | Basis |
|---|---:|---:|---|
| `verify.py:wave52_mmio_read` | 60 | 41 | Hardware register re-reads: the generic MMIO model returns a new word on each read. The 2026-12-18 coex batch 4 ruling makes register reads unconstrained unless the C3 TRM documents the field. Every address is in the BT/BLE blocks at 0x60011000/0x60031000, which the TRM does not describe and `soc/reg_base.h` gives no base. |
| `r_llm_activity_free_get` hooks (`_free_act`, `_claim`) | 9 | 9 | The callee stores the activity index through a0, the caller's stack slot. |
| `r_bt_rma_get_ant_by_act` (`_coex`) | 8 | 4 | It stores the TX/RX antenna through a2/a3. |
| `f_nvds_put.py:_walk` (`r_nvds_walk_tag`) | 2 | 1 | Out-parameters (header, next cursor). |
| guest `memcpy` | 2 | 2 | The body's own copy. |
| `btdm_controller_task.py:_receive` | 1 | 1 | `_queue_recv` copies each received item through a1. |
| `lld_priv_rpa_res` (`_rpa_res`) | 1 | 1 | It stores the resolving-list offset through a2. |
| `r_co_util_read_array_size` (`_array_size`) | 2 | 2 | It advances the caller's cursor. |
| `r_co_list_pop_front` (`_pop`) | 1 | 1 | It updates the list head/tail. |
| `r_lld_adv_ext_pkt_prepare` (wave54 stub) | 1 | 1 | It reduces the caller's remaining length. |
| `r_lld_per_adv_dynamic_pti_get` (wave55 world) | 1 | 1 | It writes its output through a1. |

`hits.json` lists every non-held group: body, writer, windows (body pc read → re-read), cases,
addresses, class, basis and value verdict. The list includes windows where coverage does not change.

Reproduce (generated pools in place, ESP-IDF sourced):

    uv run --script tools/hook_audit.py NAME... --out DIR

The 1,515 bodies take about 2 minutes on 8 processes.

## 2. Values (`value-check.json`)

Each (a) writer was judged as VALUE-AUDIT.md judges them: consistent, labelled or not judged.

| Callee | Verdict | Basis |
|---|---|---|
| MMIO (wave52) | consistent | Any value (ruling above). |
| `_queue_recv` (`btdm_controller_task`, case 24) | consistent | The messages carry events 7, 2 and 8. The flash senders `r_btdm_task_post_impl` and `_from_isr_impl` accept exactly events 2, 7, 8, 9, 10, 11 and 13 (their shift-mask test); ROM's direct senders were not censused, and none is needed for these values. |
| `memcpy` | consistent | A real copy. |
| `r_co_list_pop_front` | consistent | The hook repeats the ROM function exactly (head = head->next; tail cleared when empty). |
| `r_co_util_read_array_size` | consistent | The hook repeats the ROM function (decimal digits at \*cursor, cursor advanced, value returned). |
| `r_bt_rma_get_ant_by_act` | consistent (120 calls) | With no matching rule (the two rule callees return 0), ROM copies `txant_dft`/`rxant_dft` (`r_sdk_config_get_opts()` +28/+29, i.e. `esp_bt_controller_config_t`). `esp_bt_controller_init` does not validate them, so any byte is in domain (ruling R1). |
| `lld_priv_rpa_res` | consistent (4 calls) | Two calls return 0 and store nothing; two return 1 with offsets 0x0c60 and 0x0c94, both 0x0c60 + 52k, k < 10, as the archive's loop stores. |
| `r_lld_adv_ext_pkt_prepare` | consistent (45 calls) | ROM stores rem − min(rem, 254 − hdr) when rem ≠ 0, with hdr ≤ 63. Each call enters with rem 0 (30 calls; retail leaves it) or 4 (15; retail stores 0). The stub's return value (16) is a stub result, the counted-arm question of part 3. |
| `r_nvds_walk_tag` | not judged | `f_nvds_put` is `runs_from: stub` (bound to 0 by default), so it has no in-domain caller (bt-strength class no-in-domain-caller). |
| **`r_llm_activity_free_get`** | **87 cases labelled** | ROM sets \*id = 0, then walks the activities (68-byte entries at `p_llm_env`+8, state byte +64) up to `cfg[13]` = `ble_max_act` (1..10, validated by `esp_bt_controller_init`). It returns 0 with \*id = the first index whose state is 0, else 7 with \*id = `ble_max_act`. The hooks write a fixed index (2 or 3) whatever the table holds; the scripted failures return 7 while a free activity exists, or 9, which ROM never returns; and the generic and searched cases answer without the table or configuration ROM reads. `tools/bt_hook_value_check.py` replays the model on each call: 14 of 101 calls are consistent and 87 are not, one per case. |
| **`r_lld_per_adv_dynamic_pti_get`** | **2 cases labelled** | ROM writes out[0..8] from the coexistence PTI configuration (`bt_rf_coex_cfg_p`->[56]). The world output also writes out[10], and its PTI values would need a census of the `r_bt_rf_coex_cfg_set` callers. |

The 89 inconsistent cases (87 + 2) are labelled through
`oracle/rv32/domain_overrides.json`, each by index and `targets.case_digest` (arguments, memory and
extras: fail closed, review 59). Every reason ends "(bt-audit)".

    uv run --script tools/bt_hook_value_check.py NAME... --out FILE.json

**Rebuild candidates (not done).** The `r_llm_activity_free_get` hooks could compute ROM's answer
from the case's own activity table and configuration, as hook-audit2 did for the libnet80211
regdomain hook. The fixture scenarios would then choose the index through activity states, not a
fixed number. That would probably restore most of the arms lowered below. It changes verifier
input for 10 bodies, so I left it for a separate change.

## Ledger effect (lowering exceptions needed)

The labelled bodies were regraded (all accepted) and `tools/ledger_sync.py --without-evidence` was
applied to the entries that are not `unreproduced`:

| Body | Ledger before | After | Strength |
|---|---|---|---|
| `f_hci_le_set_scan_param_cmd_handler` | 15/15 | 6/15 | **strong → partial** |
| `hci_le_set_adv_en_cmd_handler` | 25/25 | 22/25 | **strong → partial** |
| `f_hci_le_ext_create_con_cmd_handler` | 42/45 | 26/45 | partial |
| `f_hci_le_set_per_adv_param_cmd_handler` | 13/14 | 11/14 | partial |
| `f_hci_le_set_scan_en_cmd_handler` | 27/28 | 26/28 | partial |
| `hci_le_set_adv_param_cmd_handler` | 25/26 | 23/26 | partial |
| `r_lld_per_adv_dynamic_pti_process` | 7/15 | 7/15 | partial (labels change no counted arm) |

Three labelled bodies are `unreproduced`, and their ledger rows were left alone: ledger_sync would
have set their strength from this regrade, which is outside this audit. Their measured coverage
moves as follows: `f_hci_le_create_con_cmd_handler` 35/36 → 20/36,
`f_hci_le_set_ext_adv_en_cmd_handler` 66/68 → 61/68 and `lld_adv_end_ind_handler_hack`
47/48 → 44/48. The two strength changes carry a dated `notes` line, which
`tools/grade_receipts.py` requires.

## 3. Counted arms reached only by searched or hand-written cases (`counted-arms.json`)

The 2026-12-18 audit standard requires every counted arm to be reached by an in-domain case. Here
each case is tagged by where it comes from (`tools/case_sources.py`):
- generic `base` cases;
- `searched` cases (`btdm_cases/`, sparse random byte diffs over the arena: stub-result slots,
  globals and heap fill, plus arguments);
- `fixture` cases (`btdm_app_fixtures/`, hand-written) and `bttm` cases;
- `world` cases (`btdm_world.py`).

For each two-way in-body site of the strong, non-held bodies, `tools/counted_arms.py` (fed by
`regress.py --case-edges`) lists the arms that no generic case reaches.

| | Count |
|---|---:|
| Strong, non-held bodies (after part 2) | 1,015 |
| Two-way sites | 1,828 |
| Arms reached only by searched / hand / world cases | **1,907 in 521 bodies** |
| … searched only | 1,515 |
| … fixture only | 215 |
| … fixture and searched | 117 |
| … searched and world | 60 |
| … in ROM-bound / flash / `runs_from: stub` bodies | 962 / 922 / 23 |

**Not done: deciding these arms.** Per the 2026-12-18 ruling, each arm needs one line: the callee
returns the real callee can give, the globals some in-domain writer stores, and the arguments real
callers pass (for HCI handlers, any HCI parameter under the BT ruling). libmesh needed three
automated screens to do this (`targets._w5x_stub_domain`: stub result sets from
`tools/stub_retsets.py`, caller-argument tables and a global-writer census, made path-sensitive
in review 45). libbtdm_app (wave53–57) has none of them yet, and its searched cases change stub
slots, globals and arguments together. No arm was labelled on the strength of this census, and no
ledger entry changed because of it. A ruling is requested (handover).

Arms that generic cases reach are not shown to be in domain either: the generic cases are filled
arenas with default stub answers. The census narrows the question; it does not answer it.

    uv run --script tools/case_sources.py SOURCES.json NAME...
    python3 -B tools/regress.py --keys KEYS --case-edges EDGES --receipts RC
    python3 -B tools/counted_arms.py SOURCES.json EDGES RC HELD.json OUT.json

(The tools are in `tools/` next to this file; HELD.json is the private held list.)
