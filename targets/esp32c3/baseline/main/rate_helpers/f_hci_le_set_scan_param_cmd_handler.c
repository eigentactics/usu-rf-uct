/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uintptr_t alias_word __attribute__((__may_alias__));

typedef uintptr_t (*platform_query_fn)(uintptr_t);
typedef uint32_t (*find_activity_fn)(uint8_t *);
typedef uintptr_t (*alloc_params_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*complete_cmd_fn)(uint32_t, uint32_t);

static uintptr_t load_word(const volatile uint8_t *address)
{
    return *(const volatile alias_word *)address;
}

static void store_word(volatile uint8_t *address, uintptr_t value)
{
    *(volatile alias_word *)address = value;
}

static uint16_t load_half(const volatile uint8_t *address)
{
    return *(const volatile alias_u16 *)address;
}

static void store_half(volatile uint8_t *address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static volatile uint8_t *activity_table(const volatile uint8_t *env)
{
    return (volatile uint8_t *)load_word(env + 8);
}

uint32_t f_hci_le_set_scan_param_cmd_handler(uint32_t command,
                                             uint32_t opcode)
{
    const volatile uint8_t *params = (const volatile uint8_t *)(uintptr_t)command;
    volatile uint8_t *env = p_llm_env;
    volatile uint8_t *table;
    volatile uint8_t *activity;
    volatile uint8_t *scan;
    uintptr_t a0 = command;
    uint8_t index = 0;
    uint8_t policy;
    uint16_t interval, window;
    uint32_t status = 12;

    if (env[215] == 2)
        goto complete;
    env[215] = 1;

    for (;;) {
        a0 = ((platform_query_fn)(uintptr_t)r_plf_funcs_p[56 / 4])(a0);
        if (index >= ((const volatile uint8_t *)a0)[13])
            break;

        activity = activity_table(p_llm_env) + 68u * index;
        if ((uint8_t)(activity[64] - 6u) <= 2u)
            break;
        ++index;
    }

    a0 = ((platform_query_fn)(uintptr_t)r_plf_funcs_p[56 / 4])(a0);
    if (index < ((const volatile uint8_t *)a0)[13]) {
        activity = activity_table(p_llm_env) + 68u * index;
        if (activity[64] != 6)
            goto complete;
    } else {
        status = ((find_activity_fn)(uintptr_t)r_ip_funcs_p[1196 / 4])(&index);
        if (status != 0)
            goto complete;

        activity = activity_table(p_llm_env) + 68u * index;
        activity[64] = 6;
    }

    window = load_half(params + 4);
    interval = load_half(params + 2);
    status = 18;
    if (interval < window || params[0] > 1 ||
        (uint16_t)(window - 4u) > 0x3ffcu ||
        (uint16_t)(interval - 4u) > 0x3ffcu ||
        params[6] > 3)
        goto complete;

    policy = params[7];
    if (policy > 3)
        goto complete;

    env = p_llm_env;
    if (env[198] == 0 && policy > 1)
        goto complete;

    activity = activity_table(env) + 68u * index;
    if (load_word(activity) == 0) {
        uintptr_t allocation =
            ((alloc_params_fn)(uintptr_t)r_modules_funcs_p[200 / 4])(0, 0, 0, 16);
        store_word(activity, allocation);
    }

    table = activity_table(p_llm_env);
    scan = (volatile uint8_t *)load_word(table + 68u * index);
    scan[2] = 1;
    scan[4] = params[0];
    store_half(scan + 6, load_half(params + 2));
    store_half(scan + 8, load_half(params + 4));
    scan[0] = params[6];
    scan[1] = params[7];
    table[68u * index + 64] = 6;
    status = 0;

complete:
    ((complete_cmd_fn)(uintptr_t)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
