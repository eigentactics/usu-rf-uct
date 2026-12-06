/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*isr_hook_t)(void);

typedef struct {
    uint8_t reserved[20];
    isr_hook_t enter;
    isr_hook_t leave;
} osi_isr_table_t;

extern const osi_isr_table_t *volatile r_osi_funcs_p;
extern void *volatile p_ble_util_buf_env;

extern void r_co_list_push_back(void *list, void *node);
extern uint32_t r_ble_log_internal_x2(uint32_t event, uint32_t arg1,
                                    uint32_t arg2);

extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ble_util_buf.c", .LC0 of ble_util_buf.o, exported by the archive rewrite. */
extern const char ble_util_buf_file[] __asm__("w59_ble_util_buf_LC0");
uint32_t r_ble_util_buf_rx_free_in_isr(uint32_t rx_buf)
{
    uint32_t index = ((rx_buf - UINT32_C(0x7805)) >> 10) & UINT32_C(0xff);
    if (index > 8u)
        r_assert_param(index, rx_buf, ble_util_buf_file, 338);
    uintptr_t node_offset = (index + 24u) * 8u;

    r_osi_funcs_p->enter();

    uintptr_t env = (uintptr_t)p_ble_util_buf_env;
    r_co_list_push_back((void *)(env + 8u), (void *)(env + node_offset));

    r_osi_funcs_p->leave();

    env = (uintptr_t)p_ble_util_buf_env;
    return r_ble_log_internal_x2(UINT32_C(0x2048006a),
                                (uint32_t)(env + node_offset),
                                rx_buf | (index << 16));
}
