/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;

typedef void (*osi_hook_t)(void);

/* rwip_time_t: the RV32 ABI returns this two-word struct in a0/a1.
 * hs  (a0): the 28-bit half-slot clock latched by the sample request;
 * hus (a1): 624 minus the latched half-microsecond countdown.
 * Callers (r_sch_arb_insert, r_sch_alarm_set, r_rwip_sleep, ...) use both words. */
typedef struct {
    uint32_t hs;
    uint32_t hus;
} rwip_time_t;

rwip_time_t r_rwip_time_get(void)
{
    volatile uint32_t *const clock_reg =
        (volatile uint32_t *)(uintptr_t)0x6003101cU;
    volatile uint32_t *const fine_reg =
        (volatile uint32_t *)(uintptr_t)0x60031020U;
    const uint32_t request_bit = UINT32_C(0x80000000);

    *clock_reg = *clock_reg | request_bit;
    while ((*clock_reg & request_bit) != 0U) {
    }

    ((osi_hook_t)r_osi_funcs_p[5])();

    void *volatile *const hooks = *(void **volatile *)&r_osi_funcs_p;
    const uint32_t clock = *clock_reg;
    const uint32_t fine = *fine_reg;

    ((osi_hook_t)hooks[6])();

    rwip_time_t now = {clock & UINT32_C(0x0fffffff), UINT32_C(624) - fine};
    return now;
}
