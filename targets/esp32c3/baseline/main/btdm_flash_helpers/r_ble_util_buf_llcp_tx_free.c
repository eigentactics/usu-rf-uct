/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef struct {
    uint32_t reserved[5];
    void (*interrupt_disable)(void);
    void (*interrupt_restore)(void);
} ble_osi_prefix_t;

extern const ble_osi_prefix_t *volatile r_osi_funcs_p;
extern void *volatile p_ble_util_buf_env;

extern void r_co_list_push_back(void *list, void *element);
extern uint32_t r_ble_log_internal_x2(uint32_t code, uint32_t arg1,
                                      uint32_t arg2);

extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ble_util_buf.c", .LC0 of ble_util_buf.o, exported by the archive rewrite. */
extern const char ble_util_buf_file[] __asm__("w59_ble_util_buf_LC0");
uint32_t r_ble_util_buf_llcp_tx_free(uint32_t address)
{
    uint32_t quotient = (address - UINT32_C(0x1c00)) / UINT32_C(27);
    uint32_t index = quotient & UINT32_C(0xff);
    uintptr_t offset = (index + UINT32_C(4)) * UINT32_C(8);

    if (index > 19u)
        r_assert_param(index, address, ble_util_buf_file, 235);

    r_osi_funcs_p->interrupt_disable();

    void *env = p_ble_util_buf_env;
    r_co_list_push_back(env, (void *)((uintptr_t)env + offset));

    r_osi_funcs_p->interrupt_restore();

    uintptr_t element = (uintptr_t)p_ble_util_buf_env + offset;
    return r_ble_log_internal_x2(UINT32_C(0x20e30066),
                                 (uint32_t)element,
                                 address | (index << 16));
}
