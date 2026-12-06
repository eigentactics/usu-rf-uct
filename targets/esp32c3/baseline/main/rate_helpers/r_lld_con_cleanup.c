/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t g_event_empty[];
extern void *sdk_cfg_priv_opts;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t read8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static uint16_t read16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static uint32_t read32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static void write8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static void write32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static void **read_table(void ***symbol)
{
    return *(void **volatile *)symbol;
}

static void *read_entry(void **table, unsigned byte_offset)
{
    return ((void *volatile *)table)[byte_offset / 4u];
}

#define MODULE(offset, type) \
    ((type)read_entry(read_table(&r_modules_funcs_p), (offset)))
#define IP(offset, type) \
    ((type)read_entry(read_table(&r_ip_funcs_p), (offset)))
#define PLF(offset, type) \
    ((type)read_entry(read_table(&r_plf_funcs_p), (offset)))

typedef uintptr_t (*alloc_message_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uintptr_t (*pop_list_fn)(uintptr_t);
typedef uintptr_t (*exchange_base_fn)(uint32_t);
typedef void (*assert_fn)(const char *, const char *, uint32_t);
typedef void (*word_fn)(uint32_t);
typedef void (*address_fn)(uintptr_t);
typedef void (*two_words_fn)(uint32_t, uint32_t);
typedef void (*three_words_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*result_fn)(uint32_t);

static uint32_t cleanup_body(uint32_t, uint32_t, uint32_t)
    __asm__("r_lld_con_cleanup_body") __attribute__((__used__, __noinline__));

/* The notification path consumes the incoming a2 despite the two-argument
 * declaration. Forward it before any compiler-generated code can change it. */
__attribute__((__naked__))
uint32_t r_lld_con_cleanup(uint32_t link, uint32_t notify)
{
    __asm__("tail r_lld_con_cleanup_body");
}

static uint32_t cleanup_body(uint32_t link, uint32_t notify, uint32_t reason)
{
    const uintptr_t slot = (uintptr_t)lld_con_env + (link << 2);
    const uintptr_t env = read32(slot);

    if (env == 0)
        return link;

    if (notify != 0) {
        const uint32_t task = (link << 8) | 1u;
        const uintptr_t list = env + 40u;
        const uintptr_t message =
            MODULE(200, alloc_message_fn)(530u, task, 255u, 1u);
        write8(message, (uint8_t)reason);
        MODULE(224, address_fn)(message);

        uintptr_t node = MODULE(64, pop_list_fn)(list);

        while (read8(env + 146u) != 0) {
            const uint32_t group = read8(env + 142u);
            const uint32_t index = read8(env + 144u);
            const uint32_t offset = 14u * (uint8_t)(9u * group + index);
            uintptr_t base = PLF(188, exchange_base_fn)(0x1400u);
            const uint32_t state = read16(base + offset + 2u) & 3u;

            if (state == 3u) {
                base = PLF(188, exchange_base_fn)(0x1400u);
                IP(248, word_fn)(read16(base + offset + 4u));
                if (read32(env + 36u) != 0)
                    PLF(8, assert_fn)(0, "lld_con.c", 2203u);
            } else if (state == 0u) {
                PLF(8, assert_fn)(0, "lld_con.c", 2212u);
            }

            write8(env + 146u, (uint8_t)(read8(env + 146u) - 1u));
            write8(env + 144u, (uint8_t)((read8(env + 144u) + 1u) & 1u));
        }

        const uintptr_t pending = read32(env + 36u);
        if (pending != 0)
            IP(248, word_fn)(read16(pending + 4u));

        for (;;) {
            void **ip_table = read_table(&r_ip_funcs_p);
            if (node == 0)
                break;

            ((word_fn)read_entry(ip_table, 208))(read16(node + 4u));
            if (read8((uintptr_t)&sdk_cfg_priv_opts + 65u) != 0)
                MODULE(228, three_words_fn)(526u, task, 255u);
            node = MODULE(64, pop_list_fn)(list);
        }
    }

    IP(1840, two_words_fn)(4u, link);
    MODULE(272, address_fn)(read32(slot));
    write8((uintptr_t)g_event_empty + link, 0);

    void **module_table = read_table(&r_modules_funcs_p);
    write32(slot, 0);
    ((word_fn)read_entry(module_table, 512))(link);
    return MODULE(472, result_fn)(link);
}
