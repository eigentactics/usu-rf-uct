/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

_Static_assert(sizeof(uintptr_t) == 4, "This implementation requires RV32 ILP32");

typedef uint32_t word_t __attribute__((__may_alias__));

/* If the archive's anchor is local, expose that same storage at link time. */
extern volatile word_t ble_log_anchor __asm__("w59_ble_log_LANCHOR2");
extern volatile word_t r_osi_funcs_p;
extern uint32_t lld_read_clock_us(void);

typedef uint32_t (*log_enabled_fn)(uint32_t, uint32_t);
typedef uint32_t (*context_query_fn)(uint32_t);
typedef uint32_t (*log_write_fn)(uint32_t, const uint32_t *,
                                 uint32_t, uint32_t, uint32_t);

static inline uint32_t load_slot(uintptr_t base, uintptr_t offset)
{
    return *(const volatile word_t *)(base + offset);
}

uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value)
{
    uintptr_t table = ble_log_anchor;
    if (table == 0)
        return event;

    log_enabled_fn enabled = (log_enabled_fn)(uintptr_t)load_slot(table, 16);
    if (enabled(event, value) == 0)
        return 0;

    uint32_t record[3];
    record[0] = lld_read_clock_us();
    record[1] = event & UINT32_C(0xe7ffffff);

    uintptr_t osi = r_osi_funcs_p;
    context_query_fn query = (context_query_fn)(uintptr_t)load_slot(osi, 108);

    /* The clock result is still in a0 at the original indirect call. */
    if (query(record[0]) != 0) {
        volatile unsigned char *flags =
            (volatile unsigned char *)(uintptr_t)ble_log_anchor;
        *flags = (unsigned char)(*flags | 2u);
        record[1] |= UINT32_C(0x08000000);
    }

    table = ble_log_anchor;
    record[2] = value;
    log_write_fn write_log = (log_write_fn)(uintptr_t)load_slot(table, 8);
    uint32_t result = write_log(12, record, 0, 0, 0);

    *(volatile unsigned char *)(uintptr_t)ble_log_anchor = 0;
    return result;
}
