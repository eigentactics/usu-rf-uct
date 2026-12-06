/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t r_llm_is_wl_accessible(void);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern uint32_t lld_peer_rpa_to_id(uint8_t *addr, uint8_t *addr_type);
extern void lld_wl_rpa_res(uint8_t *addr, uint8_t *addr_type);
extern uint32_t r_llm_dev_list_search(const uint8_t *addr, uint8_t addr_type);
extern void r_lld_white_list_rem(uint32_t index, const uint8_t *addr,
                                 uint8_t addr_type);
extern void lld_wl_res_rem(uint32_t index);
extern uint8_t *p_llm_env;

/* Use a separate C name so the copy remains an external call to memcpy. */
extern void *copy_command_address(void *dst, const void *src, size_t size)
    __asm__("memcpy");

int hci_le_rmv_dev_from_wlst_cmd_handler(const uint8_t *param, uint16_t opcode)
{
    if (r_llm_is_wl_accessible() == 0) {
        r_ble_log_internal_x1(UINT32_C(0x802e01cd), 12);
        r_llm_cmd_cmp_send(opcode, 12);
        return 0;
    }

    uint8_t addr_type = param[0];
    if ((uint8_t)(addr_type - 2) <= 252) {
        r_ble_log_internal_x1(UINT32_C(0x802e01ce),
                              ((uint32_t)addr_type << 8) | 18u);
        r_llm_cmd_cmp_send(opcode, 18);
        return 0;
    }

    _Alignas(8) struct {
        uint8_t padding[7];
        uint8_t type;
        uint8_t addr[6];
    } peer;

    peer.type = addr_type;
    copy_command_address(peer.addr, param + 1, sizeof peer.addr);

    if (lld_peer_rpa_to_id(peer.addr, &peer.type) == 0)
        lld_wl_rpa_res(peer.addr, &peer.type);

    uint32_t index = r_llm_dev_list_search(peer.addr, peer.type);
    if (index <= 11) {
        uint8_t *entry_flags = p_llm_env + 45u + 10u * index;
        uint8_t flags = *entry_flags;

        if ((flags & 2u) != 0) {
            uint8_t resolved_type = peer.type;
            *entry_flags = (uint8_t)(flags & ((flags & 4u) ? 0xfdu : 0xfcu));
            r_lld_white_list_rem(index, peer.addr, resolved_type);
            lld_wl_res_rem(index);
            r_llm_cmd_cmp_send(opcode, 0);
            return 0;
        }
    }

    r_ble_log_internal_x1(UINT32_C(0x802e01cf), (index << 8) | 18u);
    r_llm_cmd_cmp_send(opcode, 18);
    return 0;
}
