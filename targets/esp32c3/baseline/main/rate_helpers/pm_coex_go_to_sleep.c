/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"
#include "pp/pm.h"

extern void **g_osi_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_CFG_BYTES ((const volatile uint8_t *)(const void *)&g_pm_cfg)
#define PM_OFFSET(field) offsetof(struct pm, field)

static inline uint32_t pm_load32(unsigned offset)
{
    return *(const volatile alias_u32 *)(const void *)(PM_BYTES + offset);
}

static inline void *osi_slot(unsigned byte_offset)
{
    return ((void *volatile *)g_osi_funcs_p)[byte_offset / 4u];
}

/*
 * The original forwards the RV32 a0 register between calls and on return,
 * including across calls whose C interfaces may not declare a return value.
 */
#define RV_CALL_CLOBBERS \
    "ra", "a3", "a4", "a5", "a6", "a7", \
    "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"

#ifndef __riscv
#define DEFINE_DIRECT_CALL(symbol) extern uint32_t symbol(uint32_t); static inline uint32_t call_##symbol(uint32_t value) { return symbol(value); }
#else /* __riscv */
#define DEFINE_DIRECT_CALL(symbol)                                      \
    static inline uint32_t call_##symbol(uint32_t value)                \
    {                                                                   \
        register uint32_t a0 __asm__("a0") = value;                      \
        __asm__ volatile ("call " #symbol                               \
                          : "+r"(a0) :                                  \
                          : "a1", "a2", RV_CALL_CLOBBERS);               \
        return a0;                                                      \
    }
#endif /* __riscv */

DEFINE_DIRECT_CALL(ppCheckTxIdle)
DEFINE_DIRECT_CALL(ppCheckTxConnTrafficIdle)
DEFINE_DIRECT_CALL(pm_go_to_sleep)
DEFINE_DIRECT_CALL(pm_enable_sleep_delay_timer)
DEFINE_DIRECT_CALL(pm_enable_disconnected_sleep_delay_timer)

#ifndef __riscv
static inline uint32_t call_gpio_debug(void) { extern void wifi_gpio_debug(uint32_t, uint32_t); wifi_gpio_debug(7u, 1u); return 0; }
#else /* __riscv */
static inline uint32_t call_gpio_debug(void)
{
    register uint32_t a0 __asm__("a0") = 7u;
    register uint32_t a1 __asm__("a1") = 1u;
#endif /* __riscv */

#ifndef __riscv
static inline uint32_t call_indirect(void *target, uint32_t value) { return ((uint32_t (*)(uint32_t))target)(value); }
#else /* __riscv */
    __asm__ volatile ("call wifi_gpio_debug"
                      : "+r"(a0), "+r"(a1) :
                      : "a2", RV_CALL_CLOBBERS);
    return a0;
}
#endif /* __riscv */

#ifndef __riscv
static inline uint32_t call_timer_arm(void *target, uint32_t delay) { return ((uint32_t (*)(void *, uint32_t, uint32_t))target)((void *)(PM_BYTES + PM_OFFSET(coex_restart_timer)), delay, 0); }
#else /* __riscv */
static inline uint32_t call_indirect(void *target, uint32_t value)
{
    register uint32_t a0 __asm__("a0") = value;

    __asm__ volatile ("jalr ra, 0(%1)"
                      : "+r"(a0) : "r"(target)
                      : "a1", "a2", RV_CALL_CLOBBERS);
    return a0;
}

static inline uint32_t call_timer_arm(void *target, uint32_t delay)
{
    register uint32_t a0 __asm__("a0") =
        (uint32_t)(uintptr_t)(PM_BYTES + PM_OFFSET(coex_restart_timer));
    register uint32_t a1 __asm__("a1") = delay;
    register uint32_t a2 __asm__("a2") = 0;

    __asm__ volatile ("jalr ra, 0(%3)"
                      : "+r"(a0), "+r"(a1), "+r"(a2) : "r"(target)
                      : RV_CALL_CLOBBERS);
    return a0;
}
#endif /* __riscv */

uint32_t pm_coex_go_to_sleep(uint32_t request)
{
    volatile uint8_t *const pm = PM_BYTES;
    uint32_t result = call_indirect(osi_slot(264), request);

    if (pm[PM_OFFSET(on_channel)] == 0 || pm[PM_OFFSET(probing)] != 0)
        return result;

    result = call_gpio_debug();
    result = call_indirect(osi_slot(400), result);
    if (result == 0)
        return result;

    uint32_t state = pm_load32(PM_OFFSET(coex_schm_status));
    if (state != 0 && state != 4 && state != 64)
        return result;

    if (request != 0)
        pm[PM_OFFSET(wifi_slice)] = 0;

    if (state == 4) {
        volatile uint32_t *const control =
            (volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_BLOCK_REG;
        uint8_t saved = pm[PM_OFFSET(awaiting_beacon)];
        pm[PM_OFFSET(awaiting_beacon)] = 0;
        pm[PM_OFFSET(reserved_21d)] = saved;

        uint32_t control_value = *control;
        pm[PM_OFFSET(rx_buffered)] = 0;
        *control = control_value | WIFI_MAC_TXQ_BLOCK_SLEEP_MASK;

        uint8_t mode = pm[PM_OFFSET(state)];
        if (mode != PM_STATE_WAKE && pm[PM_OFFSET(wake_null_pending)] == 0) {
            if (mode == PM_STATE_DREAM)
                return call_pm_enable_sleep_delay_timer(result);
            return result;
        }

        if (PM_CFG_BYTES[0] != 0 ||
            pm_load32(PM_OFFSET(coex_active_count)) != 0) {
            pm[PM_OFFSET(wake_deferred)] = 1;
        } else {
            result = call_ppCheckTxConnTrafficIdle(1);
            if (result != 0)
                pm[PM_OFFSET(wake_deferred)] = 1;
        }
        return call_pm_go_to_sleep(result);
    }

    if (state == 0) {
        result = call_ppCheckTxIdle(1);
        if (result != 0) {
            (void)call_indirect(osi_slot(228),
                                (uint32_t)(uintptr_t)(
                                    PM_BYTES + PM_OFFSET(coex_restart_timer)));
            uint32_t delay = pm_load32(PM_OFFSET(coex_period_rest)) + 1000u;
            result = call_timer_arm(osi_slot(240), delay);
        }
    }

    if (pm[PM_OFFSET(disconnected_state)] == PM_DISCONNECTED_AWAKE)
        return call_pm_enable_disconnected_sleep_delay_timer(result);

    return result;
}
