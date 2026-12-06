/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];
extern uint8_t rwip_rf[];
extern uint8_t btdm_slp_err[];
extern uint8_t btdm_pwr_state[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

/* The configuration fields are relative to the symbol, not its contents. */
extern uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef int32_t i32_alias __attribute__((__may_alias__));

typedef uint32_t (*test_fn)(void);
typedef const volatile uint8_t *(*config_fn)(void);
typedef uint64_t (*clock_fn)(void);
typedef uint32_t (*duration_test_fn)(int32_t *);
typedef uint32_t (*convert_fn)(int32_t);
typedef void (*action_fn)(void);
typedef void (*word_action_fn)(uint32_t);
typedef action_fn action_slot __attribute__((__may_alias__));

#define U8_AT(base, offset) \
    (*(const volatile uint8_t *)((base) + (offset)))
#define U16_AT(base, offset) \
    (*(const volatile u16_alias *)((base) + (offset)))
#define U32_AT(base, offset) \
    (*(volatile u32_alias *)((base) + (offset)))
#define I32_AT(base, offset) \
    (*(const volatile i32_alias *)((base) + (offset)))
#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))
#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

static uint32_t sleep_failed(uint32_t reason)
{
    U32_AT(btdm_slp_err, 0) = reason;
    return 0;
}

static int32_t limit_duration(int32_t duration, uint32_t deadline,
                              uint32_t reference)
{
    const uint32_t mask = UINT32_C(0x0fffffff);
    if (deadline == UINT32_MAX)
        return duration;

    uint32_t forward = (deadline - reference) & mask;
    int32_t delta = forward <= UINT32_C(0x08000000)
                  ? (int32_t)forward
                  : -(int32_t)((reference - deadline) & mask);
    return delta < duration ? delta : duration;
}

uint32_t r_rwip_sleep(void)
{
    if ((U16_AT(rwip_env, 22) & 1u) == 0 &&
        SLOT(r_modules_funcs_p, 312, test_fn)() == 0)
        return sleep_failed(2);

    if (SLOT(r_plf_funcs_p, 56, config_fn)()[14] != 1 ||
        SLOT(r_plf_funcs_p, 52, test_fn)() == 0)
        return sleep_failed(1);

    if (U32_AT(btdm_pwr_state, 0) != 0)
        return sleep_failed(3);
    if (U16_AT(rwip_env, 22) != 0)
        return sleep_failed(4);

    /* On RV32 ILP32 the low and high words arrive in a0 and a1. */
    uint64_t clock_words = SLOT(r_modules_funcs_p, 708, clock_fn)();
    uint32_t coarse = (uint32_t)clock_words;
    uint32_t fine = (uint32_t)(clock_words >> 32);
    uint32_t advance = (624u - fine < U16_AT(rwip_env, 20)) ? 3u : 2u;
    uint32_t reference = (coarse + advance) & UINT32_C(0x0fffffff);

    int32_t duration = I32_AT(sdk_cfg_priv_opts_bytes, 36);
    duration = limit_duration(duration, U32_AT(rwip_env, 8), reference);
    duration = limit_duration(duration, U32_AT(rwip_env, 0), reference);
    duration = limit_duration(duration, U32_AT(rwip_env, 4), reference);

    if (duration <= I32_AT(sdk_cfg_priv_opts_bytes, 40) ||
        SLOT(r_osi_funcs_p, 148, duration_test_fn)(&duration) == 0)
        return sleep_failed(6);

    uint32_t cycles = SLOT(r_modules_funcs_p, 672, convert_fn)(duration) - 1u;
    if (cycles < U32_AT(rwip_env, 16) + 1u)
        return sleep_failed(6);

    if (SLOT(r_plf_funcs_p, 56, config_fn)()[23] == 1 &&
        SLOT(r_plf_funcs_p, 212, test_fn)() == 0)
        return sleep_failed(5);

    if (SLOT(r_plf_funcs_p, 56, config_fn)()[23] == 0 &&
        SLOT(r_modules_funcs_p, 144, test_fn)() == 0)
        return sleep_failed(5);

    U32_AT(btdm_pwr_state, 0) = 1;
    void **ip_table = r_ip_funcs_p;
    U32_AT(btdm_slp_err, 0) = 0;
    SLOT(ip_table, 304, action_fn)();

    REG32(0x60042004u) = cycles;
    REG32(0x6003100cu) = 8u;
    if (U8_AT(rwip_env, 24) == 0)
        REG32(0x60042000u) |= UINT32_C(0x80000000);

    SLOT(r_modules_funcs_p, 692, word_action_fn)(16u);
    (*(const volatile action_slot *)(rwip_rf + 44))();

    word_action_fn notify = SLOT(r_osi_funcs_p, 152, word_action_fn);
    if (notify != 0)
        notify(cycles);

    return 2;
}
