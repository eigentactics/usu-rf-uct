/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*em_address_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static uint32_t em_address(uint32_t offset)
{
    return ((em_address_fn)r_plf_funcs_p[47])(offset);
}

static void report_assertion(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[2])(0, "lld_per_adv.c", line);
}

static uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static uint16_t load16(uintptr_t addr)
{
    return *(const volatile uint16_t *)addr;
}

static void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static void store16(uintptr_t addr, uint16_t value)
{
    *(volatile uint16_t *)addr = value;
}

static void set_ext_header_length(uint32_t desc, uint8_t length)
{
    uint16_t old = load16(em_address(0x1400) + desc + 6u);
    uint32_t addr = em_address(0x1400) + desc + 6u;
    store16(addr, (uint16_t)((old & 0xffc0u) | length));
}

static uint32_t set_payload_length(uint32_t desc, uint8_t length)
{
    uint16_t old = load16(em_address(0x1400) + desc + 2u);
    uint32_t addr = em_address(0x1400) + desc + 2u;
    store16(addr, (uint16_t)((old & 0xffu) | ((uint32_t)length << 8)));
    return addr;
}

uint32_t r_lld_per_adv_evt_start_chm_upd(void *arg)
{
    const uintptr_t env = (uintptr_t)arg;
    const uint8_t index = load8(env + 82u);
    const uint32_t desc = 14u * (uint8_t)(9u * index);
    uint8_t length;
    uint32_t addr;

    if (load8(env + 60u) != 0) {
        uint16_t packet = load16(em_address(0x1400) + desc + 12u);
        uint16_t instant;
        uint8_t offset;

        if (packet == 0)
            report_assertion(796);

        instant = (uint16_t)(load16(env + 76u) + 10u);
        offset = load8(env + 89u);
        store16(env + 58u, instant);

        addr = em_address((uint16_t)(packet + offset + 7u));
        store8(addr, (uint8_t)instant);

        offset = load8(env + 89u);
        addr = em_address((uint16_t)(packet + offset + 8u));
        store8(addr, (uint8_t)(instant >> 8));

        offset = load8(env + 89u);
        addr = em_address((uint16_t)(packet + offset + 2u));
        copy_bytes((void *)(uintptr_t)addr, (const void *)(env + 52u), 5);

        length = load8(env + 90u);
        length = (uint8_t)((length ? length : 1u) + 9u);
        if ((length & 0xc0u) != 0)
            report_assertion(637);

        set_ext_header_length(desc, length);
        length = (uint8_t)(length + load8(env + 91u) + 1u);
        addr = set_payload_length(desc, length);
        store16(env + 60u, 0x0100);
        return addr;
    }

    if (load8(env + 61u) != 0) {
        uint16_t instant = load16(env + 58u);
        uint16_t counter = load16(env + 76u);

        if ((uint16_t)(counter - instant) <= 0x7ffeu) {
            uint32_t control = 90u * index;
            uint16_t map_word = load16(env + 52u);
            uint8_t extra_length;

            addr = em_address(0x400) + control + 34u;
            store16(addr, map_word);

            map_word = load16(env + 54u);
            addr = em_address(0x400) + control + 36u;
            store16(addr, map_word);

            map_word = load8(env + 56u);
            addr = em_address(0x400) + control + 38u;
            store16(addr, map_word);

            copy_bytes((void *)(env + 47u), (const void *)(env + 52u), 5);
            length = load8(env + 90u);
            store8(env + 61u, 0);

            if ((length & 0xc0u) != 0)
                report_assertion(637);

            set_ext_header_length(desc, length);
            extra_length = load8(env + 91u);
            length = load8(env + 90u);
            return set_payload_length(desc, (uint8_t)(length + extra_length + 1u));
        }
    }

    return (uint32_t)env;
}
