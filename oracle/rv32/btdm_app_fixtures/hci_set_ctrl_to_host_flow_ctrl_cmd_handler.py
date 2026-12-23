# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: hci_set_ctrl_to_host_flow_ctrl_cmd_handler (llm_hci.o, libbtdm_app.a, wave57).

(params, opcode): HCI Set Controller To Host Flow Control. For Flow_Control_Enable
(params[0]) 0..3 it calls r_ip_funcs_p[176] (r_hci_fc_acl_en) with the ACL bit (bit 0) and
answers with its status; a larger value is answered with status 0x12 (invalid parameters)
without the call.

bt-cases (2026-12-22): the generic cases that took the call returned the arena fill from the
callee, which screen (i) labels (its result set is {0, 12}). These cases take the call with
each result, computed as the callee computes it (it is coupled: the ROM census has it read
hci_env and the controller configuration). In both ROM revisions it returns 12 when any of
the first config[13] links (config = r_plf_funcs_p[56/4](), which this fixture answers with
ENV_BUF) is marked in use in hci_env, and otherwise stores the enable bit in hci_fc_env and
returns 0; it stores through no argument. The case sets config[13] = 6 (the default
CONFIG_BT_CTRL_BLE_MAX_ACT) and chooses which links are in use; hci_env is not otherwise
part of this body's fixture, so the result follows from the case's own choice.
Domain: Flow_Control_Enable 0..3 (the specification's values), the HCI command bytes of a
host (esp_vhci_host_send_packet, BT ruling 2026-12-21), any set of links in use."""
ARENA = 0x400000
ENV_BUF = 0x425000
CALLEE = "ip_slot_176"
MAX_ACT = 6

SCENARIOS = (  # (Flow_Control_Enable, links in use)
    (0, ()), (1, ()), (2, (0,)), (3, ()), (1, (5,)),
)


def _fc_acl_en(links):
    return 12 if any(i < MAX_ACT for i in links) else 0


def cases(base):
    from btdm_app_fixtures import case_memory
    (params, opcode), mem = base[0]
    for enable, links in SCENARIOS:
        arena = bytearray(bytes(mem))
        arena[params - ARENA] = enable
        overlay = tuple(getattr(mem, "overlay", ())) + ((ENV_BUF + 13, bytes([MAX_ACT])),)
        yield (params, opcode), case_memory(arena, overlay, {CALLEE: _fc_acl_en(links)})
