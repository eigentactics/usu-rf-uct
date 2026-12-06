/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint32_t (*ble_log_gate_fn)(uint32_t, uint32_t, const void *);
typedef uint32_t (*ble_log_write_fn)(uint32_t, const void *, uint32_t,
                                     const void *, uint32_t);

struct ble_log_control {
    volatile uint8_t flags;
    uint8_t reserved_01[7];
    ble_log_write_fn write;
    uint8_t reserved_0c[4];
    ble_log_gate_fn gate;
};

struct ble_log_osi {
    uint8_t reserved_00[108];
    uint32_t (*in_isr)(void);
};

_Static_assert(offsetof(struct ble_log_control, write) == 8, "RV32 ABI");
_Static_assert(offsetof(struct ble_log_control, gate) == 16, "RV32 ABI");
_Static_assert(offsetof(struct ble_log_osi, in_isr) == 108, "RV32 ABI");

/* The replacement must bind to the original ble_log.o slot. If linked
 * separately, expose that local anchor under this name at link time. */
extern struct ble_log_control *volatile ble_log_control_slot
    __asm__("w59_ble_log_LANCHOR2");
extern struct ble_log_osi *volatile r_osi_funcs_p;
extern uint32_t lld_read_clock_us(void);

uint32_t r_ble_log_internal_hex(uint32_t tag, uint32_t length,
                                const void *data)
{
    struct ble_log_control *control = ble_log_control_slot;
    if (control == NULL)
        return tag;

    /* The gate call has the three incoming argument registers intact. */
    if (control->gate(tag, length, data) == 0)
        return 0;

    _Alignas(8) uint32_t header[2];
    header[0] = lld_read_clock_us();
    header[1] = tag & UINT32_C(0xe7ffffff);

    if (r_osi_funcs_p->in_isr() != 0) {
        control = ble_log_control_slot;
        control->flags = (uint8_t)(control->flags | 2u);
        header[1] |= UINT32_C(0x08000000);
    }

    control = ble_log_control_slot;
    uint32_t result = control->write(8u, header, (uint16_t)length, data, 0u);
    ble_log_control_slot->flags = 0;
    return result;
}
