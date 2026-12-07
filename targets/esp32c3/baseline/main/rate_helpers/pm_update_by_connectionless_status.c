/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;

extern void wifi_gpio_debug(uint32_t, uint32_t);
extern void wifi_event_post(uint32_t, const void *, size_t);
extern void pm_wake_done(void);
extern void pm_wake_up(void);
extern uint32_t pm_get_connectionless_status(void);
extern uint32_t pm_coex_separate_connectionless_window(void);

/* Slots are byte offsets divided by the RV32 pointer size. */
enum {
    OSI_TIMER_STOP = 228 / 4,
    OSI_TIMER_ARM_US = 240 / 4,
    OSI_GET_TIME = 264 / 4,
    OSI_COEX_ACTIVE = 400 / 4
};

/* Some exit paths expose the raw a0 left by a call, even for void APIs. */
#define RV_CALL_CLOBBERS \
    "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6", \
    "a3", "a4", "a5", "a6", "a7", "memory"

#ifndef __riscv
/* S3 (Xtensa): a void callee's raw a0 is only a leftover nobody computes on (0 stands for it); a callee with a
 * result returns it, which this body branches on (S3 port-glue audit D2: the connectionless status). */
#define DEFINE_RAW_CALL(wrapper, symbol) static inline uint32_t wrapper(uint32_t a0) { (void)a0; symbol(); return 0; }
#define DEFINE_RAW_RESULT_CALL(wrapper, symbol) static inline uint32_t wrapper(uint32_t a0) { (void)a0; return symbol(); }
#else /* __riscv */
#define DEFINE_RAW_CALL(wrapper, symbol)                              \
    static inline uint32_t wrapper(uint32_t incoming_a0)             \
    {                                                               \
        register uint32_t r0 __asm__("a0") = incoming_a0;            \
        __asm__ volatile("call " #symbol                             \
                         : "+r"(r0) :                                \
                         : "a1", "a2", RV_CALL_CLOBBERS);              \
        return r0;                                                  \
    }
#define DEFINE_RAW_RESULT_CALL(wrapper, symbol) DEFINE_RAW_CALL(wrapper, symbol)
#endif /* __riscv */

DEFINE_RAW_CALL(raw_wake_done, pm_wake_done)
DEFINE_RAW_CALL(raw_wake_up, pm_wake_up)
DEFINE_RAW_RESULT_CALL(raw_get_status, pm_get_connectionless_status)
DEFINE_RAW_RESULT_CALL(raw_coex_window, pm_coex_separate_connectionless_window)

#ifndef __riscv
static inline uint32_t raw_gpio_debug(uint32_t pin, uint32_t state) { wifi_gpio_debug(pin, state); return 0; }
#else /* __riscv */
static inline uint32_t raw_gpio_debug(uint32_t pin, uint32_t state)
{
    register uint32_t r0 __asm__("a0") = pin;
    register uint32_t r1 __asm__("a1") = state;
#endif /* __riscv */

#ifndef __riscv
static inline uint32_t raw_osi_call(unsigned slot, uint32_t incoming_a0) { void *target = g_osi_funcs_p[slot]; return ((uint32_t (*)(uint32_t))target)(incoming_a0); }
#else /* __riscv */
    __asm__ volatile("call wifi_gpio_debug"
                     : "+r"(r0), "+r"(r1) :
                     : "a2", RV_CALL_CLOBBERS);
    return r0;
}
#endif /* __riscv */

#ifndef __riscv
static inline uint32_t raw_timer_arm_us(void *timer, uint32_t duration) { void *target = g_osi_funcs_p[OSI_TIMER_ARM_US]; return ((uint32_t (*)(void *, uint32_t, uint32_t))target)(timer, duration, 0); }
#else /* __riscv */
static inline uint32_t raw_osi_call(unsigned slot, uint32_t incoming_a0)
{
    void *target = g_osi_funcs_p[slot];
    register uint32_t r0 __asm__("a0") = incoming_a0;

    __asm__ volatile("jalr ra, 0(%[target])"
                     : "+r"(r0)
                     : [target] "r"(target)
                     : "a1", "a2", RV_CALL_CLOBBERS);
    return r0;
}

static inline uint32_t raw_timer_arm_us(void *timer, uint32_t duration)
{
    void *target = g_osi_funcs_p[OSI_TIMER_ARM_US];
    register uint32_t r0 __asm__("a0") = (uint32_t)(uintptr_t)timer;
    register uint32_t r1 __asm__("a1") = duration;
    register uint32_t r2 __asm__("a2") = 0;

    __asm__ volatile("jalr ra, 0(%[target])"
                     : "+r"(r0), "+r"(r1), "+r"(r2)
                     : [target] "r"(target)
                     : RV_CALL_CLOBBERS);
    return r0;
}
#endif /* __riscv */

uint32_t pm_update_by_connectionless_status(void)
{
    raw_osi_call(OSI_TIMER_STOP, (uint32_t)(uintptr_t)&g_pm.connectionless_wake_interval_timer);
    uint32_t a0 =
        raw_osi_call(OSI_TIMER_STOP, (uint32_t)(uintptr_t)&g_pm.connectionless_wake_window_timer);

    uint8_t was_awake = g_pm.connectionless_awake;
    g_pm.connectionless_interval_armed = 0;
    if (was_awake != 0) {
        g_pm.connectionless_awake = 0;
        a0 = raw_gpio_debug(17, 1);
        a0 = raw_wake_done(a0);
    }

    if (g_pm.disconnected_state <= 1 && !g_pm.started)
        return a0;

    uint32_t status = raw_get_status(a0);
    a0 = status;

    if (g_pm.connectionless_wake_interval != 0) {
        wifi_event_post(22, NULL, 0);
        uint32_t duration = (uint32_t)g_pm.connectionless_wake_interval * 1000u;
        raw_timer_arm_us(&g_pm.connectionless_wake_interval_timer, duration);

        uint64_t now = ((uint64_t (*)(void))g_osi_funcs_p[OSI_GET_TIME])();
        g_pm.connectionless_interval_start = now;
        a0 = raw_gpio_debug(16, 2);
        g_pm.connectionless_interval_armed = 1;
    }

    uint32_t window;
    if (status == UINT32_MAX - 1u) {
        window = UINT16_MAX;
    } else if (status == UINT32_MAX) {
        window = (uint32_t)g_pm.connectionless_wake_interval * 1000u;
    } else {
        window = (uint32_t)(uint16_t)status * 1000u;
    }

    g_pm.connectionless_window_time = window;

    a0 = raw_osi_call(OSI_COEX_ACTIVE, a0);
    if (a0 != 0)
        return raw_coex_window(a0);

    if (status == 0)
        return a0;

    raw_wake_up(a0);
    g_pm.connectionless_awake = 1;
    a0 = raw_gpio_debug(17, 0);

    if (status > (uint32_t)INT32_MAX)
        return a0;

    return raw_timer_arm_us(&g_pm.connectionless_wake_window_timer, (uint32_t)(uint16_t)status * 1000u);
}
