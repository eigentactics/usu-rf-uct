/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t lld_scan_sync_env[];
extern uint8_t rwip_priority[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uintptr_t (*exchange_base_fn)(uint32_t);
typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);
typedef void (*scan_flags_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef void (*scan_setup_fn)(uint32_t, uint32_t);
typedef uint32_t (*program_commit_fn)(uint32_t);

struct program_request {
    void *callback;
    uint32_t word04;
    uint32_t word08;
    uint32_t word12;
    uint32_t word16;
    uint8_t byte20;
    uint8_t byte21;
    uint8_t byte22;
    uint8_t byte23;
    uint8_t byte24;
    uint8_t byte25;
    uint8_t byte26;
    uint8_t reserved27;
    uint8_t byte28;
};

typedef void (*program_push_fn)(struct program_request *);

static uintptr_t exchange_base(void)
{
    return ((exchange_base_fn)r_plf_funcs_p[188 / 4])(1024);
}

static void update_exchange_halfword(uint32_t offset, uint32_t mask,
                                     uint32_t bits)
{
    uintptr_t addr = exchange_base() + offset;
    uint16_t old = *(volatile alias_u16 *)addr;
    uint16_t value = (uint16_t)(((uint32_t)old & ~mask) | bits);

    addr = exchange_base() + offset;
    *(volatile alias_u16 *)addr = value;
}

uint32_t r_lld_scan_evt_start_cbk(uint32_t event)
{
    void **plf = r_plf_funcs_p;
    volatile uint8_t *evt = (volatile uint8_t *)(uintptr_t)event;
    struct {
        uint8_t padding[3];
        uint8_t first_flag;
        struct program_request request;
    } local;
    uint8_t *second_flag = (uint8_t *)&local.request;
    uint32_t index, offset, control, bits, result;
    uintptr_t addr;
    void **ip;

    if (event == 0)
        return ((report_fn)plf[8 / 4])(0, "lld_scan.c", 2758);

    index = evt[56];
    offset = index * 90u;
    addr = ((exchange_base_fn)plf[188 / 4])(1024) + offset;
    control = *(volatile alias_u16 *)addr & 31u;

    if (evt[62] != 1) {
        uintptr_t sync = *(volatile alias_u32 *)lld_scan_sync_env;
        uint32_t active = sync != 0 &&
                          *(volatile uint8_t *)(sync + 1) != 0;

        evt[68] = (uint8_t)active;
        update_exchange_halfword(offset + 20, 8u, active << 3);
    }

    ((scan_flags_fn)r_modules_funcs_p[480 / 4])(
        control, index, &local.first_flag, second_flag);

    bits = (uint32_t)local.first_flag << 7;
    if ((bits & ~128u) != 0)
        ((report_fn)r_plf_funcs_p[8 / 4])(0, "lld_scan.c", 130);
    update_exchange_halfword(offset, 128u, bits);

    bits = (uint32_t)*second_flag << 6;
    if ((bits & ~64u) != 0)
        ((report_fn)r_plf_funcs_p[8 / 4])(0, "lld_scan.c", 142);
    update_exchange_halfword(offset, 64u, bits);

    ((scan_setup_fn)r_ip_funcs_p[1076 / 4])(index, control);

    ip = r_ip_funcs_p;
    local.request.callback = ip[1008 / 4];
    local.request.byte24 = (uint8_t)index;
    local.request.byte21 = 0;
    local.request.word04 = *(volatile alias_u32 *)(evt + 4);
    local.request.byte25 = 0;
    local.request.byte28 = 0;
    local.request.word08 = *(volatile alias_u32 *)(evt + 8);
    local.request.word16 = evt[64];
    local.request.word12 = *(volatile alias_u32 *)(evt + 16);
    local.request.byte20 = evt[22];
    local.request.byte22 = *(volatile uint8_t *)(rwip_priority + 2);
    local.request.byte23 = 15;
    local.request.byte26 = (uint8_t)(evt[62] == 1);
    ((program_push_fn)ip[1736 / 4])(&local.request);

    result = ((program_commit_fn)r_ip_funcs_p[1812 / 4])(0);
    evt[60] = 1;
    return result;
}
