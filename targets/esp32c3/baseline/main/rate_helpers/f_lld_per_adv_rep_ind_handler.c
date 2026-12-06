/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t llm_sync_cancel_cc_act_id[];
extern uint8_t co_rate_to_phy[];

/* Keep the calls to memcpy, including those with a constant or zero size. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t u16_mem __attribute__((__may_alias__));
typedef uint32_t u32_mem __attribute__((__may_alias__));

typedef void (*call_ptr)(void *);
typedef void (*call_u32)(uint32_t);
typedef void (*call_u32_pair)(uint32_t, uint32_t);
typedef void (*coex_call)(uint32_t, uint32_t, uint32_t);
typedef void (*assert_call)(uint32_t, const char *, uint32_t);
typedef uint32_t (*lookup_call)(const void *, uint32_t);
typedef void (*update_call)(uint32_t, const void *, uint32_t, uint32_t);
typedef void (*map_call)(uint32_t, const void *, uint32_t);
typedef uint8_t *(*alloc_call)(uint32_t, uint32_t, uint32_t, uint32_t);

#define SLOT(type, table, offset) ((type)(uintptr_t)((table)[(offset) / 4u]))

static uint16_t read16(const uint8_t *p)
{
    return *(const u16_mem *)p;
}

static uint32_t read32(const uint8_t *p)
{
    return *(const u32_mem *)p;
}

static void write16(uint8_t *p, uint16_t value)
{
    *(u16_mem *)p = value;
}

static void write32(uint8_t *p, uint32_t value)
{
    *(u32_mem *)p = value;
}

static uint8_t *activity_at(uint32_t offset)
{
    return (uint8_t *)(uintptr_t)(read32((const uint8_t *)p_llm_env + 8)
                                 + offset);
}

static uint32_t rv32_remu(uint32_t numerator, uint32_t divisor)
{
    return divisor ? numerator % divisor : numerator;
}

static void check_period(uint32_t period)
{
    if (period == 0)
        SLOT(assert_call, r_plf_funcs_p, 8)(0, "llm_scan.c", 148);
}

uint32_t f_lld_per_adv_rep_ind_handler(uint32_t unused, uint32_t parameter)
{
    uint8_t *ind = (uint8_t *)(uintptr_t)parameter;
    uint32_t id = ind[0];
    uint32_t activity_offset = id * 68u;
    uint8_t *act = activity_at(activity_offset);

    (void)unused;

    if (act[64] == 14) {
        if (llm_sync_cancel_cc_act_id[0] == id)
            goto release;

        uint32_t pending = read32(act);
        uint8_t addr_type = act[65];
        const uint8_t *addr = act + 4;

        SLOT(call_ptr, r_modules_funcs_p, 216)(
            (void *)(uintptr_t)(pending - 12u));
        write32(activity_at(activity_offset), 0);
        SLOT(call_u32, r_ip_funcs_p, 992)(id);

        act = activity_at(activity_offset);
        act[64] = 15;
        write16(act + 42, 255);

        if (bt_rf_coex_hooks_p != NULL && bt_rf_coex_hooks_p[0] != NULL) {
            SLOT(coex_call, bt_rf_coex_hooks_p, 0)(id, 5, 1);
            SLOT(coex_call, bt_rf_coex_hooks_p, 0)(id, 6, 0);
        }

        act = activity_at(activity_offset);
        uint32_t period = 2u * read16(ind + 4);
        uint32_t counter = read16(ind + 6);
        write32(act + 20, counter);
        write32(act + 16, period);
        write32(act + 24, 2);
        write32(act + 28, 2);
        write16(act + 32, (uint16_t)id);
        write32(act + 36, 0);
        act[34] = 0;

        uint32_t previous = counter - 1u + period;
        check_period(period);
        previous = rv32_remu(previous, period);
        write32(act + 24, read32(act + 24) + 3u);
        write32(act + 28, read32(act + 28) + 3u);
        write32(act + 20, previous);
        SLOT(call_ptr, r_ip_funcs_p, 1788)(act + 12);

        uint32_t index = SLOT(lookup_call, r_ip_funcs_p, 1224)(addr, addr_type);
        if (index <= 11 &&
            (((const uint8_t *)p_llm_env)[45u + 10u * index] & 4u)) {
            uint16_t mask = (uint16_t)(UINT32_C(1) << (ind[2] & 31u));
            SLOT(update_call, r_ip_funcs_p, 604)(index, addr, addr_type, mask);
        }

        uint8_t *event = SLOT(alloc_call, r_modules_funcs_p, 200)(
            0x1104, 0, 62, 18);
        write16(event, 14);
        write16(event + 2, (uint16_t)id);
        uint8_t sid = ind[2];
        event[5] = addr_type;
        event[4] = sid;
        copy_bytes(event + 6, addr, 6);
        event[12] = co_rate_to_phy[ind[1]];
        write16(event + 14, read16(ind + 4));
        event[16] = ind[10];
        SLOT(call_ptr, r_ip_funcs_p, 140)(event);
    }

    if (activity_at(activity_offset)[64] != 15)
        goto release;

    uint8_t remaining = ind[14];
    uint8_t data_offset = ind[24];
    do {
        uint8_t chunk = remaining > 247u ? 247u : remaining;
        uint8_t *event = SLOT(alloc_call, r_modules_funcs_p, 200)(
            0x1104, 0, 62, 256);

        event[0] = 15;
        write16(event + 2, (uint16_t)id);
        event[4] = ind[11];
        int16_t adjustment = (int16_t)read16((const uint8_t *)p_llm_env + 200);
        event[5] = (uint8_t)(ind[12] + adjustment / 10);
        event[6] = 255;
        event[7] = remaining > 247u ? 1u : ind[13];
        event[8] = chunk;
        copy_bytes(event + 9,
                   (const void *)(uintptr_t)(read32(ind + 20) + data_offset),
                   chunk);
        SLOT(call_ptr, r_ip_funcs_p, 140)(event);

        remaining = (uint8_t)(remaining - chunk);
        data_offset = (uint8_t)(data_offset + chunk);
    } while (remaining != 0);

    act = activity_at(activity_offset);
    uint32_t period = read32(act + 16);
    uint32_t previous = read32(act + 20);
    check_period(period);

    uint32_t counter = read16(ind + 6);
    if (counter < read32(act + 16) &&
        counter != rv32_remu(previous + 1u, period)) {
        SLOT(call_ptr, r_ip_funcs_p, 1780)(act + 12);
        counter = read16(ind + 6);
        period = read32(act + 16);
        previous = counter - 1u + period;
        check_period(period);
        write32(act + 20, rv32_remu(previous, period));
        SLOT(call_ptr, r_ip_funcs_p, 1788)(act + 12);
    }

    uint8_t acad_offset = 0;
    int map_seen = 0;
    uint8_t acad_length;
    while (acad_offset < (acad_length = ind[25])) {
        uint32_t base = read32(ind + 20);
        uint32_t start = (uint32_t)ind[26] + acad_offset;
        const uint8_t *element = (const uint8_t *)(uintptr_t)(base + start);
        uint8_t length = element[0];
        uint8_t type = element[1];

        if (!map_seen && type == 40) {
            _Alignas(4) uint8_t map[5];
            copy_bytes(map, (const void *)(uintptr_t)(base + (uint8_t)(start + 2u)),
                       sizeof map);
            uint16_t instant = read16(
                (const uint8_t *)(uintptr_t)(base + (uint8_t)(start + 7u)));
            SLOT(map_call, r_ip_funcs_p, 312)(id, map, instant);
            map_seen = 1;
        } else {
            act = activity_at(activity_offset);
            if (read16(act + 42) != 255 && act[41] == type &&
                length < acad_length - acad_offset) {
                /* Retail passes the reporting destination it just tested
                   (`lhu a1,42(a4)` at +0x414) as the message's dest_id. */
                uint8_t *event = SLOT(alloc_call, r_modules_funcs_p, 200)(
                    1, read16(act + 42), 0, (uint32_t)length + 7u);
                event[2] = 0;
                event[3] = type;
                write16(event, (uint16_t)id);
                uint16_t event_counter = read16(ind + 8);
                size_t payload_length = (size_t)((int)length - 1);
                event[6] = (uint8_t)payload_length;
                write16(event + 4, event_counter);
                uint32_t payload = read32(ind + 20) + 2u + ind[26] + acad_offset;
                copy_bytes(event + 7, (const void *)(uintptr_t)payload,
                           payload_length);
                SLOT(call_ptr, r_modules_funcs_p, 224)(event);
            }
        }

        acad_offset = (uint8_t)(acad_offset + length + 1u);
    }

release:
    if (ind[14] != 0 || ind[25] != 0) {
        uint32_t data = read32(ind + 20);
        uint32_t handle = read16(ind + 16);
        SLOT(call_u32_pair, r_ip_funcs_p, 260)(handle, data);
    }
    return 0;
}
