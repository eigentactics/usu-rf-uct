/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t lld_sync_env[];
extern uint8_t rwip_rf[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint8_t *(*em_addr_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*check_hook_fn)(uint32_t, void *, uint32_t);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*aux_check_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*rssi_fn)(uint32_t);
typedef void (*sync_status_fn)(void *, uint32_t);
typedef void (*send_fn)(void *);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

static uint8_t load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static uint16_t load16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t load32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static void store8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static void store16(void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static void store32(void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static uint8_t *em_addr(uint32_t offset)
{
    return SLOT(r_plf_funcs_p, 188, em_addr_fn)(offset);
}

static void sync_assert(uint32_t line)
{
    SLOT(r_plf_funcs_p, 8, assert_fn)(0, "lld_sync.c", line);
}

static uint32_t checked_remainder(uint32_t dividend, uint32_t divisor)
{
    if (divisor == 0) {
        sync_assert(148);
        return dividend; /* RV32 REMU with a zero divisor. */
    }
    return dividend % divisor;
}

uint32_t r_lld_sync_process_pkt_rx_pkt_check(void *sync_id, uint32_t chained)
{
    uint32_t id = (uint32_t)(uintptr_t)sync_id;
    uint8_t *lld = p_lld_env;
    uint8_t *sync =
        (uint8_t *)(uintptr_t)load32(lld_sync_env + 4u * id);
    uint32_t rx_index = load8(lld + 216);
    uint32_t desc = 20u * rx_index;
    uint16_t rx_status = load16(em_addr(0x1000) + desc + 2);
    uint16_t rx_buf = load16(em_addr(0x1000) + desc + 18);
    uint32_t result =
        SLOT(r_ip_funcs_p, 2140, check_hook_fn)(1, sync_id, chained);

    if (result != 0)
        return result;

    if ((rx_status & 0x603du) != 0)
        goto finish;

    if ((load16(em_addr(0x1000) + desc + 4) & 0x0fu) != 7)
        sync_assert(469);

    store32(sync + 60, load32(sync + 68));
    store8(sync + 100, (uint8_t)(load8(sync + 100) + 1u));
    if (chained == 0)
        store8(sync + 84, (uint8_t)(load8(sync + 84) + 1u));

    uint32_t ext_len = load16(em_addr(0x1000) + desc + 16) & 0x3fu;
    uint32_t pdu_len = load16(em_addr(0x1000) + desc + 4) >> 8;
    if (ext_len >= pdu_len)
        sync_assert(484);

    uint8_t ext_data_len = ext_len ? (uint8_t)(ext_len - 1u) : 0;
    pdu_len = load16(em_addr(0x1000) + desc + 4) >> 8;
    uint8_t remaining = (uint8_t)(pdu_len - ext_len);
    uint8_t data_len = (uint8_t)(remaining - 1u);

    uint8_t *msg = SLOT(r_modules_funcs_p, 200, alloc_fn)(516, 0, 255, 28);
    store8(msg, (uint8_t)id);
    store16(msg + 8, load16(sync + 74));

    if (load8(sync + 87) == 0) {
        store8(sync + 87, 1);
        store8(msg + 1, load8(sync + 88));
        store8(msg + 2, load8(sync + 89));

        uint32_t interval = load32(sync + 64);
        store16(msg + 4, (uint16_t)(interval >> 2));
        uint32_t time = load32(sync + 68) >> 1;
        store16(msg + 6, (uint16_t)checked_remainder(time, interval >> 1));
        store8(msg + 10, load8(sync + 90));
    } else {
        uint32_t half_interval = load32(sync + 64) >> 1;
        uint32_t offset = half_interval;
        if (chained != 0) {
            uint32_t time = load32(sync + 68) >> 1;
            offset = checked_remainder(time, half_interval);
        }
        store16(msg + 6, (uint16_t)offset);
    }

    uint16_t flags = load16(em_addr(0x1000) + desc + 16);
    if (ext_len == 0) {
        store16(sync + 98, 0);
    } else {
        uint32_t offset = 0;
        if (flags & 0x0100u)
            offset += 6;
        if (flags & 0x0200u)
            offset += 6;
        if (flags & 0x0400u)
            offset += 1;
        if (flags & 0x0800u)
            offset += 2;

        if (flags & 0x1000u) {
            const uint8_t *src = em_addr((uint16_t)(rx_buf + offset));
            /* Only the low three bytes are defined by the packet. */
            uint32_t aux = 0;
            void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
            copy_bytes(&aux, src, 3);

            uint16_t status = load16(em_addr(0x1000) + desc + 2);
            uint8_t state;
            uint8_t detail;
            if (status & 0x0200u) {
                state = 1;
                detail = 2;
            } else if (load8(sync + 84) <= 6 &&
                       SLOT(r_ip_funcs_p, 548, aux_check_fn)(
                           sync + 36, rx_index, aux) != 0) {
                state = 1;
                detail = 1;
            } else {
                state = 2;
                detail = 0;
            }
            store8(sync + 99, detail);
            store8(sync + 98, state);
            offset += 3;
        } else {
            store16(sync + 98, 0);
        }

        if (flags & 0x2000u)
            offset += 18;
        if (flags & 0x4000u) {
            const uint8_t *src = em_addr((uint16_t)(rx_buf + offset));
            ++offset;
            store8(msg + 11, load8(src));
        }

        if (chained == 0) {
            store8(msg + 25, 0);
            store8(msg + 26, 0);
        } else {
            store8(msg + 25, (uint8_t)(ext_len - 1u - offset));
            store8(msg + 26, (uint8_t)offset);
        }
    }

    rssi_fn convert_rssi = (rssi_fn)(uintptr_t)load32(rwip_rf + 32);
    uint8_t raw_rssi = (uint8_t)load16(em_addr(0x1000) + desc + 6);
    store8(msg + 12, (uint8_t)convert_rssi(raw_rssi));

    uint16_t total = (uint16_t)(load16(sync + 82) + data_len);
    store16(sync + 82, total);
    if (total > 1650u) {
        data_len = (uint8_t)(remaining + 113u - total);
        store16(sync + 98, 2);
    }

    store8(msg + 14, data_len);
    store8(msg + 13, load8(sync + 98));
    if (data_len != 0 || load8(msg + 25) != 0) {
        store16(msg + 16, rx_buf);
        uint8_t *buf = em_addr(rx_buf);
        lld = p_lld_env;
        store32(msg + 20, (uint32_t)(uintptr_t)buf);
        store8(msg + 24, ext_data_len);
        uint32_t current_index = load8(lld + 216);
        store16(em_addr(0x1000) + 20u * current_index + 18, 0);
    }

    uint8_t state = load8(msg + 13);
    if (state == 0 || state == 2)
        SLOT(r_ip_funcs_p, 360, sync_status_fn)(sync, state == 0 ? 3u : 2u);

    SLOT(r_modules_funcs_p, 224, send_fn)(msg);

finish:
    return SLOT(r_ip_funcs_p, 2140, check_hook_fn)(0, sync_id, chained);
}
