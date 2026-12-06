/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint32_t (*ble_log_gate_fn)(uint32_t, uint32_t, uint32_t,
                                    uint32_t, uint32_t);
typedef uint32_t (*ble_log_write_fn)(uint32_t, uint32_t *, uint32_t,
                                     uint32_t, uint32_t);
typedef uint32_t (*osi_slot_108_fn)(uint32_t);

struct ble_log_state {
    volatile uint8_t flags;
    uint8_t reserved_01[7];
    ble_log_write_fn write;
    uint8_t reserved_0c[4];
    ble_log_gate_fn gate;
};

struct osi_table {
    uint8_t reserved_00[108];
    osi_slot_108_fn slot_108;
};

_Static_assert(offsetof(struct ble_log_state, write) == 8, "write offset");
_Static_assert(offsetof(struct ble_log_state, gate) == 16, "gate offset");
_Static_assert(offsetof(struct osi_table, slot_108) == 108, "OSI slot offset");

/*
 * This label names the existing pointer slot, not the state it points to.
 * If linking this translation unit separately, expose the object-local
 * .LANCHOR2 from ble_log.o so the reference resolves to that same slot.
 */
extern struct ble_log_state *volatile ble_log_state_slot
    __asm__("w59_ble_log_LANCHOR2");
extern const struct osi_table *r_osi_funcs_p;
extern uint32_t lld_read_clock_us(void);

uint32_t r_ble_log_internal_x4(uint32_t header, uint32_t x1, uint32_t x2,
                              uint32_t x3, uint32_t x4)
{
    struct ble_log_state *state = ble_log_state_slot;
    if (state == NULL)
        return header;

    if (state->gate(header, x1, x2, x3, x4) == 0)
        return 0;

    uint32_t record[6];
    record[0] = lld_read_clock_us();
    record[1] = header & UINT32_C(0xe7ffffff);

    /* The clock's low word is still in a0 at the OSI call. */
    if (r_osi_funcs_p->slot_108(record[0]) != 0) {
        state = ble_log_state_slot;
        state->flags = (uint8_t)(state->flags | 2u);
        record[1] |= UINT32_C(0x08000000);
    }

    state = ble_log_state_slot;
    record[2] = x1;
    record[3] = x2;
    record[4] = x3;
    record[5] = x4;

    uint32_t result = state->write(24, record, 0, 0, 0);
    ble_log_state_slot->flags = 0;
    return result;
}
