/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void (*osi_hook_t)(void);

struct osi_funcs_layout {
    unsigned char reserved[20];
    osi_hook_t enter;
    osi_hook_t leave;
};

_Static_assert(offsetof(struct osi_funcs_layout, enter) == 20,
               "Unexpected OSI enter hook offset");
_Static_assert(offsetof(struct osi_funcs_layout, leave) == 24,
               "Unexpected OSI leave hook offset");

extern const struct osi_funcs_layout *r_osi_funcs_p;
extern void *p_ble_util_buf_env;
extern void *r_co_list_pop_front(void *list);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);

void *r_ble_util_buf_llcp_tx_alloc(void)
{
    r_osi_funcs_p->enter();
    void *buf = r_co_list_pop_front(p_ble_util_buf_env);
    r_osi_funcs_p->leave();

    const unsigned char *bytes = buf;
    uint32_t value = (uint32_t)bytes[4] | ((uint32_t)bytes[5] << 8);
    r_ble_log_internal_x2(UINT32_C(0x20e30065), (uint32_t)(uintptr_t)buf, value);
    return buf;
}
