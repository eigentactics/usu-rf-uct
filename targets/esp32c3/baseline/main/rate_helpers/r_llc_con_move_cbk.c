/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static inline uint32_t load32(const uint8_t *p)
{
    return *(const volatile u32_alias *)p;
}

static inline uint16_t load16(const uint8_t *p)
{
    return *(const volatile u16_alias *)p;
}

static inline uint8_t load8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(volatile u32_alias *)p = value;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(volatile u16_alias *)p = value;
}

static inline void store8(uint8_t *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline uint8_t *load_env(const uint8_t *slot)
{
    return (uint8_t *)(uintptr_t)load32(slot);
}

static inline void report_assertion(uint32_t line)
{
    ((void (*)(uint32_t, const char *, uint32_t))r_plf_funcs_p[2])(
        0, "llc_con_upd.c", line);
}

static inline const uint8_t *get_config(void)
{
    return ((const uint8_t *(*)(void))r_plf_funcs_p[14])();
}

uint32_t r_llc_con_move_cbk(void *arg)
{
    const uint32_t link = (uint8_t)(uintptr_t)arg;
    uint8_t *const slot = llc_env + 4u * link;

    if (load32(slot) == 0)
        report_assertion(1808);

    const uint8_t *config = get_config();
    if (link >= load8(config + 13))
        return (uint32_t)(uintptr_t)config;

    uint8_t *env = load_env(slot);
    if (env == 0 || (load8(env + 68) & 3u) == 3u ||
        (load8(env + 69) & 0x90u) != 0)
        return (uint32_t)(uintptr_t)config;

    const uint32_t task = (link << 8) | 1u;
    uint8_t *msg =
        ((uint8_t *(*)(uint32_t, uint32_t, uint32_t, uint32_t))
             r_modules_funcs_p[50])(267, task, task, 48);
    const uint8_t *plan =
        ((const uint8_t *(*)(uint32_t))r_ip_funcs_p[316])(link);

    if (load32(slot) == 0)
        report_assertion(1818);
    if (plan == 0)
        report_assertion(1819);
    if (load32(plan + 4) == 0)
        report_assertion(1820);

    env = load_env(slot);
    uint32_t min = load32(plan + 12);
    uint32_t max = load32(plan + 16);
    if ((load16(env + 66) & 1u) == 0) {
        if (min <= 3u || max < min)
            report_assertion(1827);
        min -= 3u;
        max -= 3u;
    }

    store8(msg + 4, 5);
    ((void (*)(void *, uint32_t, uint32_t))r_ip_funcs_p[417])(
        msg, link, 0);

    const uint32_t callback = (uint32_t)(uintptr_t)r_ip_funcs_p[382];
    store16(msg + 18, (uint16_t)max);
    store32(msg, callback);
    env = load_env(slot);
    store16(msg + 16, (uint16_t)min);

    const uint16_t interval = load16(env + 14);
    store16(msg + 10, interval);
    store16(msg + 8, interval);
    store16(msg + 12, load16(env + 16));
    store16(msg + 14, load16(env + 18));

    uint8_t flag = 0;
    if ((load16(env + 66) & 1u) != 0) {
        config = get_config();
        if (link < load8(config + 13)) {
            env = load_env(slot);
            if (env != 0)
                flag = (load8(env + 48) >> 1) & 1u;
        }
        flag ^= 1u;
    }

    store8(msg + 44, flag);
    store16(msg + 22, UINT16_MAX);
    void **const modules = r_modules_funcs_p;
    store8(msg + 45, 0);
    store8(msg + 46, 0);
    const uint32_t result = ((uint32_t (*)(void *))modules[56])(msg);

    env = load_env(slot);
    store8(env + 69, load8(env + 69) | 0x80u);
    return result;
}
