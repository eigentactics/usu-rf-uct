/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef void (*osi_hook_t)(void);

struct osi_table {
    unsigned char reserved[20];
    osi_hook_t enter_critical;
    osi_hook_t leave_critical;
};

_Static_assert(offsetof(struct osi_table, enter_critical) == 20,
               "unexpected enter hook offset");
_Static_assert(offsetof(struct osi_table, leave_critical) == 24,
               "unexpected leave hook offset");

extern const struct osi_table *volatile r_osi_funcs_p;
extern unsigned char ke_env[];

extern void r_co_list_push_back(void *list, void *node);
extern void r_ble_log_internal_x2(uint32_t code, uint32_t arg1, uint32_t arg2);

/* Model the RV32 a0 result forwarded by the original tail jump. */
extern uint32_t r_ke_event_set(uint32_t event);

static inline uint32_t load_u16_le(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

uint32_t r_ke_msg_send(void *param)
{
    unsigned char *p = param;

    r_osi_funcs_p->enter_critical();
    r_co_list_push_back(ke_env, p - 12);
    r_osi_funcs_p->leave_critical();

    uint32_t hi2 = load_u16_le(p - 6);
    uint32_t hi1 = load_u16_le(p - 2);
    uint32_t lo2 = load_u16_le(p - 4);
    uint32_t lo1 = load_u16_le(p - 8);

    r_ble_log_internal_x2(UINT32_C(0x404a0237),
                          lo1 | (hi1 << 16),
                          lo2 | (hi2 << 16));
    return r_ke_event_set(3);
}
