/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

#define SLOT(table, offset) ((table)[(offset) / sizeof(void *)])

typedef uint32_t (*event_hook_fn)(uint32_t, void *);
typedef uintptr_t (*em_base_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*event_fn)(void *);
typedef void (*index_fn)(uint32_t, uint32_t);
typedef void (*flags_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;

struct program_request {
    void *callback;
    uint32_t word_04;
    uint32_t word_08;
    uint32_t word_12;
    uint32_t index;
    uint8_t byte_20;
    uint8_t byte_21;
    uint16_t half_22;
    uint8_t byte_24;
    uint8_t byte_25;
    uint8_t byte_26;
    uint8_t reserved_27;
    uint8_t byte_28;
};

_Static_assert(offsetof(struct program_request, half_22) == 22,
               "Unexpected program request layout");
_Static_assert(offsetof(struct program_request, byte_28) == 28,
               "Unexpected program request layout");

static uint16_t read16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static uint32_t read32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

static void write16(uintptr_t address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static uintptr_t em_base(void)
{
    return ((em_base_fn)SLOT(r_plf_funcs_p, 188))(1024);
}

uint32_t r_lld_per_adv_evt_start_cbk(void *arg)
{
    uint32_t result = ((event_hook_fn)SLOT(r_ip_funcs_p, 2116))(1, arg);
    if (result != 0)
        return result;

    if (arg == NULL) {
        ((assert_fn)SLOT(r_plf_funcs_p, 8))(0, "lld_per_adv.c", 965);
    } else {
        volatile uint8_t *event = arg;
        uintptr_t event_address = (uintptr_t)arg;
        uint32_t index = event[82];
        uintptr_t offset = 90u * index;
        uint16_t value = read16(event_address + 76);
        uintptr_t base = em_base();

        write16(base + offset + 80, value);
        ((event_fn)SLOT(r_ip_funcs_p, 1944))(arg);

        base = em_base();
        uint32_t selector = read16(base + offset) & 31u;
        ((index_fn)SLOT(r_ip_funcs_p, 772))(index, selector);
        ((event_fn)SLOT(r_ip_funcs_p, 732))(arg);

        struct program_request request;
        uint8_t flag7;
        uint8_t *flag6 = (uint8_t *)&request;
        ((flags_fn)SLOT(r_modules_funcs_p, 480))(selector, index, &flag7, flag6);

        uint32_t bits = (uint32_t)flag7 << 7;
        if ((bits & ~0x80u) != 0)
            ((assert_fn)SLOT(r_plf_funcs_p, 8))(0, "lld_per_adv.c", 130);

        base = em_base();
        value = read16(base + offset);
        value = (uint16_t)((value & ~0x80u) | bits);
        base = em_base();
        write16(base + offset, value);

        bits = (uint32_t)*flag6 << 6;
        if ((bits & ~0x40u) != 0)
            ((assert_fn)SLOT(r_plf_funcs_p, 8))(0, "lld_per_adv.c", 142);

        base = em_base();
        value = read16(base + offset);
        base = em_base();
        value = (uint16_t)((value & ~0x40u) | bits);
        void **ip = r_ip_funcs_p;
        void *callback = SLOT(ip, 748);
        write16(base + offset, value);

        request.callback = callback;
        request.word_04 = read32(event_address + 4);
        request.word_12 = read32(event_address + 16);
        request.byte_20 = event[22];
        request.word_08 = 0;
        request.index = index;
        request.byte_21 = 0;
        request.half_22 = 0x0f00;
        request.byte_24 = (uint8_t)index;
        request.byte_25 = 0;
        request.byte_26 = 1;
        request.byte_28 = 0;
        ((event_fn)SLOT(ip, 1736))(&request);
        event[83] = 1;
    }

    return ((event_hook_fn)SLOT(r_ip_funcs_p, 2116))(0, arg);
}
