/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*osi_hook_t)(void);

struct osi_adv_tx_slots {
    unsigned char prefix[20];
    osi_hook_t enter;
    osi_hook_t leave;
};

extern const struct osi_adv_tx_slots *volatile r_osi_funcs_p;
extern unsigned char *volatile p_ble_util_buf_env;

extern uint32_t r_emi_free_em_mapping_by_offset(uint32_t offset);
extern void r_co_list_push_back(void *list, void *node);
extern uint32_t r_ble_log_internal_x2(uint32_t event, uintptr_t node,
                                     uint32_t value);

extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ble_util_buf.c", .LC0 of ble_util_buf.o, exported by the archive rewrite. */
extern const char ble_util_buf_file[] __asm__("w59_ble_util_buf_LC0");
uint32_t r_ble_util_buf_adv_tx_free(uint32_t offset)
{
    const uint32_t index =
        ((offset - UINT32_C(0x2400)) >> 11) & UINT32_C(0xff);
    const uint32_t node_offset = (index + 45u) * 8u;

    if (index > 9u)
        r_assert_param(index, offset, ble_util_buf_file, 478);

    r_emi_free_em_mapping_by_offset(offset);

    r_osi_funcs_p->enter();
    unsigned char *env = p_ble_util_buf_env;
    r_co_list_push_back(env + 24u, env + node_offset);
    r_osi_funcs_p->leave();

    env = p_ble_util_buf_env;
    return r_ble_log_internal_x2(UINT32_C(0x20c0006e),
                                (uintptr_t)(env + node_offset),
                                offset | (index << 16));
}
