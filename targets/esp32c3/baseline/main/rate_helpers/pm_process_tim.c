/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/debug.h"
#include "pp/pm.h"

extern void **g_osi_funcs_p;

uint32_t pm_process_tim(uint32_t, uint32_t);

/*
 * The entry also consumes the incoming a1. Capture it before any C
 * prologue can reuse it, without changing the public symbol.
 */
#ifndef __riscv
static uint32_t pm_process_tim_impl(uint32_t, uint32_t);
uint32_t pm_process_tim(uint32_t a0, uint32_t a1) { return pm_process_tim_impl(a0, a1); }
#else /* __riscv */
__asm__(
    ".pushsection .wifislprxiram.39,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl pm_process_tim\n"
    ".type pm_process_tim,@function\n"
    "pm_process_tim:\n"
    "tail pm_process_tim_impl\n"
    ".size pm_process_tim, .-pm_process_tim\n"
    ".popsection\n"
);
#endif /* __riscv */

/*
 * ABI views of the calls: a uint64_t result captures a0 and a1 on
 * RV32 ILP32. These declarations describe register traffic, not the
 * original source-level prototypes.
 */
extern uint64_t slice_threshold(uint64_t, uint32_t)
    __asm__("pm_is_in_wifi_slice_threshold");
extern uint32_t go_to_wake(uint32_t, uint32_t)
    __asm__("pm_go_to_wake");
extern uint32_t enable_dream_timer(uint64_t)
    __asm__("pm_enable_dream_timer");
extern uint64_t disable_sleep_delay_timer(uint32_t, uint32_t)
    __asm__("pm_disable_sleep_delay_timer");
extern uint32_t sleep_now(uint64_t)
    __asm__("pm_sleep");
extern uint64_t disable_active_timer(uint32_t, uint32_t)
    __asm__("pm_disable_active_timer");
extern uint32_t active_timeout_process(uint32_t, uint32_t)
    __asm__("pm_active_timeout_process");

typedef uint64_t (*clock_call_t)(uint32_t, uint32_t);
typedef uint32_t (*timer_call_t)(uint32_t, uint32_t, uint32_t);

/* Retail loads and stores each g_pm field separately; the volatile view
   keeps those accesses. */
#define PM (*(volatile struct pm *)&g_pm)

/* The two words of a u64 g_pm field, loaded one at a time. */
static inline uint32_t pm_word(const volatile uint64_t *field, unsigned index)
{
    return ((const volatile uint32_t *)field)[index];
}

static inline uint64_t read_clock(uint32_t a0, uint32_t a1)
{
    return ((clock_call_t)g_osi_funcs_p[264 / 4])(a0, a1);
}

static inline uint32_t set_timer(uint32_t id, uint32_t delay)
{
    return ((timer_call_t)g_osi_funcs_p[408 / 4])(id, 0, delay);
}

static uint32_t pm_process_tim_impl(uint32_t, uint32_t)
    __asm__("pm_process_tim_impl")
    __attribute__((used, noinline, section(".wifislprxiram.39")));

static uint32_t pm_process_tim_impl(uint32_t a0, uint32_t a1)
{
    uint8_t mode = PM.state;

    if (mode != PM_STATE_DREAM) {
        if (mode != PM_STATE_WAKE || a0 != 0 || a1 != 0)
            return a0;

        uint8_t active = PM.tbtt_quick_wake;
        PM.rx_buffered = 0;
        if (active == 0)
            return 0;

        uint64_t regs = disable_active_timer(0, 0);
        return active_timeout_process(0, (uint32_t)(regs >> 32));
    }

    if (a0 != 0) {
        uint64_t now = read_clock(a0, a1);
        if ((uint32_t)slice_threshold(now, 5000) == 0) {
            PM.wake_deferred = 1;
            return 0;
        }

        uint32_t hi = pm_word(&PM.wifi_slice_end, 1);
        PM.rx_buffered = 1;
        uint32_t lo = pm_word(&PM.wifi_slice_end, 0);
        uint64_t deadline = ((uint64_t)hi << 32) | lo;
        if (now < deadline)
            (void)set_timer(1, lo - (uint32_t)now);

        uint32_t result = go_to_wake(1, 0);
        g_pm_cnt.timset++;
        return result;
    }

    if (a1 != 0) {
        uint64_t now = read_clock(a0, a1);
        uint64_t regs = slice_threshold(now, 1000);
        if ((uint32_t)regs == 0)
            return 0;

        PM.rx_buffered = 1;
        uint32_t result = enable_dream_timer(regs);
        uint32_t hi = pm_word(&PM.wifi_slice_end, 1);
        uint32_t lo = pm_word(&PM.wifi_slice_end, 0);
        uint64_t deadline = ((uint64_t)hi << 32) | lo;
        if (now < deadline) {
            uint64_t remaining = deadline - now;
            uint32_t delay = PM.beacon_timeout;
            if (remaining < delay)
                delay = (uint32_t)remaining;
            result = set_timer(2, delay);
        }

        g_pm_cnt.dtimset++;
        return result;
    }

    uint8_t pending = PM.wake_null_pending;
    PM.rx_buffered = 0;
    if (pending != 0 || PM.sleep_null_pending != 0)
        return 0;

    return sleep_now(disable_sleep_delay_timer(0, 0));
}
