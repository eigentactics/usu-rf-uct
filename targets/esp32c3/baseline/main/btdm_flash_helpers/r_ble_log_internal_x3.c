/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this name to the original pointer slot, not to a new variable.
 * If .LANCHOR2 is local in the original object, export an alias for that
 * slot and define BLE_LOG_SLOT_SYMBOL to the alias's assembler name.
 */
#ifndef BLE_LOG_SLOT_SYMBOL
#define BLE_LOG_SLOT_SYMBOL "w59_ble_log_LANCHOR2"
#endif

extern unsigned char *volatile ble_log_slot __asm__(BLE_LOG_SLOT_SYMBOL);
extern unsigned char *r_osi_funcs_p;
extern uint32_t lld_read_clock_us(void);

/* RV32 register-level signatures for the binary callback tables. */
typedef uint32_t (*gate_fn)(uint32_t, uint32_t, uint32_t, uint32_t)
    __attribute__((__may_alias__));
typedef uint32_t (*osi_fn)(uint32_t)
    __attribute__((__may_alias__));
typedef uint32_t (*emit_fn)(uint32_t, void *, uint32_t, uint32_t, uint32_t)
    __attribute__((__may_alias__));

uint32_t r_ble_log_internal_x3(uint32_t header, uint32_t x1,
                             uint32_t x2, uint32_t x3)
{
    unsigned char *table = ble_log_slot;
    if (table == 0)
        return header;

    gate_fn gate = *(const gate_fn *)(table + 16);
    if (gate(header, x1, x2, x3) == 0)
        return 0;

    uint32_t timestamp = lld_read_clock_us();
    uint32_t record[5];
    record[0] = timestamp;
    record[1] = header & UINT32_C(0xe7ffffff);

    osi_fn check = *(const osi_fn *)(r_osi_funcs_p + 108);
    if (check(timestamp) != 0) {
        volatile unsigned char *flags = ble_log_slot;
        *flags = (unsigned char)(*flags | 2u);
        record[1] |= UINT32_C(0x08000000);
    }

    table = ble_log_slot;
    emit_fn emit = *(const emit_fn *)(table + 8);
    record[2] = x1;
    record[3] = x2;
    record[4] = x3;

    uint32_t result = emit(20, record, 0, 0, 0);
    *(volatile unsigned char *)ble_log_slot = 0;
    return result;
}
