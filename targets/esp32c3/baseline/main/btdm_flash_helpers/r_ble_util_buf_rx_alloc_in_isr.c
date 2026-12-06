/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *volatile r_osi_funcs_p;
extern void *volatile p_ble_util_buf_env;

extern void *r_co_list_pop_front(void *list);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_param(uint32_t offset, uintptr_t address,
                           const char *file, uint32_t line);
extern void r_ble_log_internal_x2(uint32_t event, uintptr_t node,
                                  uint32_t offset);

/*
 * The disassembly does not show the bytes at .LC0. Define BLE_RX_ALLOC_LC0
 * as the exact string literal from the object, or supply those bytes as
 * the following link-time symbol.
 */
#ifndef BLE_RX_ALLOC_LC0
extern const char ble_rx_alloc_lc0[] __asm__("w59_ble_util_buf_LC0");
#define BLE_RX_ALLOC_LC0 ble_rx_alloc_lc0
#endif

typedef void (*osi_hook_t)(void);

static osi_hook_t load_osi_hook(unsigned int byte_offset)
{
    const unsigned char *table = r_osi_funcs_p;
    osi_hook_t hook;

    memcpy(&hook, table + byte_offset, sizeof hook);
    return hook;
}

uint16_t r_ble_util_buf_rx_alloc_in_isr(void)
{
    load_osi_hook(20)();

    unsigned char *env = p_ble_util_buf_env;
    void *node = r_co_list_pop_front(env + 8);

    load_osi_hook(24)();

    uint16_t offset = 0;
    if (node != 0) {
        memcpy(&offset, (const unsigned char *)node + 4, sizeof offset);

        if (r_emi_get_mem_addr_by_offset(offset) == 0) {
            uintptr_t address = r_emi_get_mem_addr_by_offset(offset);
            r_assert_param(offset, address, BLE_RX_ALLOC_LC0, 325);
        }
    }

    r_ble_log_internal_x2(UINT32_C(0x20480069), (uintptr_t)node, offset);
    return offset;
}
