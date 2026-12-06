/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t co_null_bdaddr[6];
extern uint8_t *p_llm_env;

extern int llm_is_non_con_legacy_act_ongoing_check(void);
extern int r_co_bdaddr_compare(const void *lhs, const void *rhs);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint8_t status);

/* Keep the external memcpy call even when built with optimizations. */
extern void *llm_copy_bytes(void *dst, const void *src, size_t count)
    __asm__("memcpy");

int hci_le_set_rand_addr_cmd_handler(const void *params, uint32_t opcode)
{
    uint8_t status;

    if (llm_is_non_con_legacy_act_ongoing_check() != 0) {
        status = 12;
        r_ble_log_internal_x1(UINT32_C(0x802e01c7), status);
    } else if (r_co_bdaddr_compare(params, co_null_bdaddr) != 0) {
        status = 18;
        r_ble_log_internal_x1(UINT32_C(0x802e01c6), status);
    } else {
        llm_copy_bytes(p_llm_env + 18, params, 6);
        status = 0;
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
