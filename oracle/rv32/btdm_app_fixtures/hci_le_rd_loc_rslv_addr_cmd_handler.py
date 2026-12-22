# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Hand fixture: hci_le_rd_loc_rslv_addr_cmd_handler (llm_hci.o, libbtdm_app.a, wave57).

(params, opcode): HCI LE Read Local Resolvable Address. It allocates the command-complete
event, then, for a peer identity address type of 0 or 1 (params[0]), asks
r_ip_funcs_p[640] (r_lld_res_list_local_rpa_get) for the RPA of the identity address
params[1..6], writing it after the status byte; any other type is answered without the call.

bt-cases (2026-12-22): the generic cases that took the call returned the arena fill from the
callee, which screen (i) labels (its result set is {0, 2}). These cases take the call with
the result 2. Consistency with the state the callee reads (it is coupled): in both ROM
revisions the callee looks the identity address up in the resolving list and returns 2,
storing nothing, when the address is not there, so 2 is what it returns for an address the
list does not hold, e.g. the empty list after HCI_Reset. The case fixes no resolving-list
state (that list lives in controller RAM outside the fixture). Result 0 also stores the
6-byte RPA through a2 and is not used here (it would need a hook).
Domain: address types 0 and 1 (public, random), the HCI command bytes of a host
(esp_vhci_host_send_packet, BT ruling 2026-12-21), callee result 2."""
ARENA = 0x400000
CALLEE = "ip_slot_640"

SCENARIOS = (  # (address type, identity address)
    (0, bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66])),
    (1, bytes([0xc1, 0xb2, 0xa3, 0x94, 0x85, 0xf6])),
)


def cases(base):
    from btdm_app_fixtures import case_memory
    (params, opcode), mem = base[0]
    for kind, addr in SCENARIOS:
        arena = bytearray(bytes(mem))
        off = params - ARENA
        arena[off:off + 7] = bytes([kind]) + addr
        yield (params, opcode), case_memory(arena, getattr(mem, "overlay", ()), {CALLEE: 2})
