/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t g_bt_plf_log_level[];
extern void *p_lld_env;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t read8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t read16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t read32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void write16(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u16 *)addr = (uint16_t)value;
}

static inline void write32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uintptr_t descriptor_base(void)
{
    typedef uintptr_t (*map_fn)(uint32_t);
    return ((map_fn)r_plf_funcs_p[188 / 4])(0x1400u);
}

static inline void report_assert(uint32_t line)
{
    typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", line);
}

/*
 * The machine-code ABI has eleven arguments, not seven: it consumes a7
 * and the low bytes of three incoming stack words. The full signature
 * below preserves that ABI under the requested external symbol.
 */
uint32_t r_lld_adv_ext_pkt_prepare_set_hack(
    uint32_t adv_index, uint32_t descriptor, uint32_t header_bits,
    uint32_t flag6_enable, uint32_t flag7_enable, void *offset_arg,
    uint32_t cursor12, uint32_t cursor4, uint32_t stack0,
    uint32_t stack1, uint32_t stack2)
{
    typedef uint32_t (*duration_fn)(uint32_t, uint32_t);
    typedef uintptr_t (*offset_source_fn)(void);
    typedef uintptr_t (*priority_fn)(uint32_t);

    const uintptr_t env = read32((uintptr_t)lld_adv_env + adv_index * 4u);
    const uint32_t primary_descriptor = read8(env + 135u) * 9u;
    const uint32_t len4 = (uint8_t)stack1;
    const uint32_t length = (uint8_t)((uint8_t)stack0 + len4 + 1u);
    const duration_fn packet_duration =
        (duration_fn)r_modules_funcs_p[1];
    uint32_t offset_flag = (uint32_t)(uintptr_t)offset_arg;
    uint32_t duration;
    uint32_t units = 0;

    if (descriptor == primary_descriptor) {
        const uint32_t multiplier = read8(env + 147u);
        duration = (packet_duration(length, read8(env + 142u)) + 150u)
                   * multiplier;
    } else {
        duration = packet_duration(length, read8(env + 144u));
        if (descriptor == read8(env + 135u) * 9u + 1u)
            write32(env + 112u, duration);
    }

    if (offset_flag != 0) {
        const uintptr_t source =
            ((offset_source_fn)r_ip_funcs_p[0x914 / 4])();
        const uint32_t adjustment = read32(source + 28u);
        if (adjustment != 0)
            duration = duration - 150u + adjustment;
        else
            duration += 300u;

        if (duration > 0x257ed4u) {
            offset_flag = 0;
        } else {
            const uint32_t quantum = duration <= 0x3bfc3u ? 30u : 300u;
            units = duration / quantum + 1u;
            write16(env + (descriptor == primary_descriptor ? 122u : 124u),
                    units);
            duration = units * quantum;
            if (quantum == 30u)
                offset_flag = 0;
        }
    }

    const uint32_t descriptor_offset = descriptor * 14u;
    const uint32_t low8 = read8(env + 145u);
    const uint32_t short_interval =
        read16((uintptr_t)p_lld_env + 212u) < 51u;
    if ((low8 & 0xc0u) != 0)
        report_assert(688u);

    uintptr_t base = descriptor_base();
    write16(base + descriptor_offset + 8u,
            low8 | (short_interval << 6) | (units << 8) |
            (offset_flag << 7));

    const uint32_t phy_bits = (uint32_t)read8(env + 144u) << 5;
    const uint32_t high_units = units >> 8;
    if ((phy_bits & ~0xe0u) != 0)
        report_assert(796u);
    if ((high_units & ~0x1fu) != 0)
        report_assert(797u);

    const uint32_t word10_offset = descriptor_offset + 10u;
    base = descriptor_base();
    write16(base + word10_offset, phy_bits | high_units);

    uint32_t word = read16(cursor12);
    base = descriptor_base();
    write16(base + descriptor_offset + 12u, word);
    write16(cursor12, read16(cursor12) + (uint8_t)stack2);

    const uint32_t flag7 =
        flag7_enable != 0 ? (read8(env + 140u) & 1u) << 7 : 0;
    const uint32_t flag6 =
        flag6_enable != 0 ? (read8(env + 139u) & 1u) << 6 : 0;
    if ((header_bits & ~0x0fu) != 0)
        report_assert(294u);

    base = descriptor_base();
    write16(base + descriptor_offset + 2u,
            header_bits | flag6 | flag7 | (length << 8) | 0x20u);

    word = read16(cursor4);
    base = descriptor_base();
    write16(base + descriptor_offset + 4u, word);
    write16(cursor4, read16(cursor4) + len4);

    base = descriptor_base();
    word = read16(base + descriptor_offset);
    base = descriptor_base();
    const priority_fn get_priority =
        (priority_fn)r_modules_funcs_p[416 / 4];
    write16(base + descriptor_offset, word & 0x7fffu);

    const uintptr_t priority = get_priority(4u);
    if (priority != 0) {
        if ((int32_t)read32((uintptr_t)g_bt_plf_log_level) > 2) {
            const int value = read8(priority + 5u);
            const int enabled = read8(priority + 4u);
            ets_printf("TX PTI [EXT ADV DATA] [EN%d] [%d] \n", enabled, value);
        }

        const uint32_t priority_bits = (uint32_t)read8(priority + 5u) << 8;
        if ((priority_bits & 0xf000u) != 0)
            report_assert(831u);

        base = descriptor_base();
        word = read16(base + word10_offset);
        base = descriptor_base();
        write16(base + word10_offset, (word & 0xf0ffu) | priority_bits);

        const uint32_t enable_bits = (uint32_t)read8(priority + 4u) << 12;
        base = descriptor_base();
        word = read16(base + word10_offset);
        base = descriptor_base();
        write16(base + word10_offset, (word & 0xefffu) | enable_bits);
    }

    return duration;
}
