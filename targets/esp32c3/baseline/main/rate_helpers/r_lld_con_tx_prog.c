/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

typedef uint32_t (*plf_fn)(uint32_t);
typedef uint32_t (*ip_fn)(uint32_t, uint32_t);

static inline uint8_t read8(uint32_t addr)
{
    return *(const volatile uint8_t *)(uintptr_t)addr;
}

static inline uint16_t read16(uint32_t addr)
{
    return *(const volatile u16_alias *)(uintptr_t)addr;
}

static inline uint32_t read32(uint32_t addr)
{
    return *(const volatile u32_alias *)(uintptr_t)addr;
}

static inline void write16(uint32_t addr, uint16_t value)
{
    *(volatile u16_alias *)(uintptr_t)addr = value;
}

static inline void write32(uint32_t addr, uint32_t value)
{
    *(volatile u32_alias *)(uintptr_t)addr = value;
}

static inline void **load_table(void ***symbol)
{
    return *(void **volatile *)symbol;
}

static inline plf_fn load_plf_fn(void **table)
{
    return (plf_fn)((void *volatile *)table)[47];
}

uint32_t r_lld_con_tx_prog(uint32_t link)
{
    uint32_t env = read32((uint32_t)(uintptr_t)lld_con_env + 4u * link);
    uint32_t current = read32(env + 48u);

    if (current == 0u) {
        current = read32(env + 40u);
        write32(env + 48u, current);
        if (current != 0u)
            write16(env + 130u, (uint16_t)(read16(current + 6u) & 1023u));
    }

    uint16_t flags = read16(env + 132u);
    current = read32(env + 48u);

    unsigned pending = 0u;
    if ((flags & 16u) != 0u && current != 0u)
        pending = read16(env + 130u) != 0u || read32(current) != 0u;

    uint32_t control = read32(env + 36u);
    if (control == 0u && pending == 0u)
        return link;

    if (read8(env + 146u) == 2u) {
        uint32_t selector = read8(env + 145u);
        uint32_t group = read8(env + 142u);
        uint32_t offset = 14u * (uint8_t)(9u * group + ((selector + 1u) & 1u));

        uint32_t base = load_plf_fn(load_table(&r_plf_funcs_p))(0x1400u);
        uint32_t desc = base + offset;
        if ((read16(desc) & 0x8000u) != 0u)
            return desc;

        offset += 2u;
        base = load_plf_fn(load_table(&r_plf_funcs_p))(0x1400u);
        void **table = load_table(&r_plf_funcs_p);
        uint16_t word = read16(base + offset);
        base = load_plf_fn(table)(0x1400u);
        write16(base + offset, (uint16_t)(word | 16u));
        return base;
    }

    uint32_t opcode = 35u;
    if (control != 0u) {
        void **table = load_table(&r_plf_funcs_p);
        uint32_t address = read16(control + 4u);
        opcode = read8(load_plf_fn(table)(address));
    }

    void **table = load_table(&r_ip_funcs_p);
    ip_fn program = (ip_fn)((void *volatile *)table)[484];
    return program(link, opcode);
}
