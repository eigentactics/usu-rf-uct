/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void (*osi_hook_t)(void);

extern const void *r_osi_funcs_p;
extern unsigned char *p_ble_util_buf_env;

extern void *r_co_list_pop_front(void *list);
extern void *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_param(uint32_t param0, uint32_t param1,
                           const char *file, int line);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t arg1, uint32_t arg2);

/*
 * The disassembly gives the relocation to .LC0, but not its contents.
 * Provide a link-time binding for this symbol to the original .LC0 data.
 * This binding is used only when the first EMI lookup returns NULL.
 */
extern const char r_ble_util_buf_rx_alloc_lc0[] __asm__("w59_ble_util_buf_LC0");

_Static_assert(sizeof(void *) == 4 && sizeof(osi_hook_t) == 4,
               "Requires the ESP32-C3 ILP32 ABI");

static osi_hook_t load_osi_hook(const void *table, unsigned byte_offset)
{
    osi_hook_t hook;
    memcpy(&hook, (const unsigned char *)table + byte_offset, sizeof hook);
    return hook;
}

uint16_t r_ble_util_buf_rx_alloc(void)
{
    load_osi_hook(r_osi_funcs_p, 20)();
    const unsigned char *node = r_co_list_pop_front(p_ble_util_buf_env + 8);
    load_osi_hook(r_osi_funcs_p, 24)();

    uint16_t offset = 0;
    if (node != NULL) {
        memcpy(&offset, node + 4, sizeof offset);
        if (r_emi_get_mem_addr_by_offset(offset) == NULL) {
            void *addr = r_emi_get_mem_addr_by_offset(offset);
            r_assert_param(offset, (uint32_t)(uintptr_t)addr,
                           r_ble_util_buf_rx_alloc_lc0, 278);
        }
    }

    r_ble_log_internal_x2(UINT32_C(0x20480067),
                          (uint32_t)(uintptr_t)node, offset);
    return offset;
}
