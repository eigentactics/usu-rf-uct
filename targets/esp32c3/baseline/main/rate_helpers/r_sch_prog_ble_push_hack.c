/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_prog_env[];
extern uint8_t kick_delay[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t word16 __attribute__((__may_alias__));
typedef uint32_t word32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t address)
{
    return *(const volatile uint8_t *)address;
}

static inline uint16_t load16(uintptr_t address)
{
    return *(const volatile word16 *)address;
}

static inline uint32_t load32(uintptr_t address)
{
    return *(const volatile word32 *)address;
}

static inline void store16(uintptr_t address, uint16_t value)
{
    *(volatile word16 *)address = value;
}

static inline uint32_t report_assertion(uint32_t line)
{
    typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);
    return ((assert_fn)r_plf_funcs_p[8 / 4])(0, "sch_prog.c", line);
}

static inline uint32_t exchange_memory_base(void)
{
    typedef uint32_t (*base_fn)(uint32_t);
    return ((base_fn)r_plf_funcs_p[188 / 4])(0);
}

uint32_t r_sch_prog_ble_push_hack(uint32_t arg0, uint32_t arg1)
{
    const uintptr_t event = arg0;
    const uint32_t index = load8((uintptr_t)sch_prog_env + 0x101u);

    if (load8(event + 25u) != 0)
        return arg0;

    uint32_t mode = load8(event + 28u);
    const uint32_t upper = (uint32_t)load8(event + 23u) << 8;
    if (mode != 0)
        mode = load8(event + 29u);

    if ((upper & 0xe000u) != 0)
        (void)report_assertion(803);
    if ((mode & ~3u) != 0)
        (void)report_assertion(804);

    const uint32_t offset = index << 4;
    uint32_t base = exchange_memory_base();
    store16(base + offset + 14u, (uint16_t)(upper | mode));

    const uint32_t duration = 90u * load8(event + 24u);
    base = exchange_memory_base();
    store16(base + offset + 8u, (uint16_t)((duration + 1024u) >> 1));

    const uint32_t extended = load8(event + 28u);
    const uint32_t flag8 = load8(event + 26u);
    const uint32_t priority = load8(event + 20u);
    uint32_t control = (arg1 << 10) |
                       ((priority > 31u ? 31u : priority) << 11) |
                       (flag8 << 8) | 2u;

    if (extended != 0) {
        const uint32_t flag7 = load8(event + 27u);
        const uint32_t flag9 = load8(event + 30u);

        if ((flag9 & ~1u) != 0)
            (void)report_assertion(262);
        if ((flag8 & ~1u) != 0)
            (void)report_assertion(263);
        if ((flag7 & ~1u) != 0)
            (void)report_assertion(264);

        control |= (flag9 << 9) | (flag7 << 7) | 66u;
    } else if ((flag8 & ~1u) != 0) {
        (void)report_assertion(263);
    }

    base = exchange_memory_base();
    const uint32_t entry = base + offset;
    store16(entry, (uint16_t)control);

    typedef uint64_t (*clock_fn)(uint32_t);
    const uint64_t clock = ((clock_fn)r_modules_funcs_p[708 / 4])(entry);
    const uint32_t coarse_mask = 0x0fffffffu;
    uint32_t coarse = (uint32_t)clock;
    uint32_t fine = (uint32_t)(clock >> 32) + 350u;
    uint32_t result = coarse;

    while (fine > 624u) {
        result = coarse + 1u;
        fine -= 625u;
        coarse = result & coarse_mask;
    }

    const uint32_t target = load32(event + 4u);
    if (((target - coarse) & coarse_mask) > 0x07fffffeu ||
        (target == coarse && load32(event + 8u) < fine)) {
        *(volatile uint8_t *)kick_delay = 1;
        base = exchange_memory_base();
        const uint16_t old_control = load16(base + offset);
        base = exchange_memory_base();
        const uint32_t log_level = load32((uintptr_t)g_bt_plf_log_level);
        store16(base + offset, (uint16_t)((old_control & ~0x38u) | 0x30u));

        if (log_level != 0 && log_level < 0x80000000u) {
            const uint32_t target_fine = load32(event + 8u);
            const uint32_t target_coarse = load32(event + 4u);
            return (uint32_t)ets_printf("BLE_ERR_%d_%d_%d_%d\n", target_coarse, target_fine,
                                        coarse, fine);
        }
        return base;
    }

    *(volatile uint8_t *)kick_delay = 0;
    if ((index & ~15u) != 0)
        result = report_assertion(0x19f8u);

    *(volatile word32 *)(uintptr_t)0x60031100u = 0x80000000u | index;
    return result;
}
