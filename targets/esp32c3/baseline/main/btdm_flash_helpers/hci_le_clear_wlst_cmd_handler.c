/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile p_llm_env;

extern uint32_t r_llm_is_wl_accessible(void);
extern void r_lld_white_list_rem(uint8_t index, const uint8_t *addr,
                                 uint8_t addr_type);
extern void lld_wl_res_rem(uint8_t index);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t arg);

int hci_le_clear_wlst_cmd_handler(const void *param, uint16_t opcode)
{
    (void)param;

    if (r_llm_is_wl_accessible() == 0) {
        r_ble_log_internal_x1(UINT32_C(0x802e01c9), 12);
        r_llm_cmd_cmp_send(opcode, 12);
        return 0;
    }

    for (uint8_t index = 0; index < 12; ++index) {
        uint8_t *entry = p_llm_env + 36 + 10 * index;
        volatile uint8_t *fields = entry;
        uint8_t flags = fields[9];

        if ((flags & 0x01u) == 0)
            continue;

        fields[9] = (uint8_t)(flags & ((flags & 0x04u) ? 0xfdu : 0xfcu));
        uint8_t addr_type = fields[8];
        r_lld_white_list_rem(index, entry, addr_type);
        lld_wl_res_rem(index);
    }

    r_llm_cmd_cmp_send(opcode, 0);
    return 0;
}
