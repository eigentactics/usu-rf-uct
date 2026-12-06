/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

#define BB_REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

/* Use the RV32 calling convention directly: the table does not declare
 * callback types, and the ISR can return the raw value left in a0. */
static inline __attribute__((always_inline))
uintptr_t call_slot(void **table, unsigned byte_offset,
                    uintptr_t arg0, uintptr_t arg1,
                    uintptr_t arg2, uintptr_t arg3)
{
    void *target = table[byte_offset / 4u];
    register uintptr_t a0 __asm__("a0") = arg0;
    register uintptr_t a1 __asm__("a1") = arg1;
    register uintptr_t a2 __asm__("a2") = arg2;
    register uintptr_t a3 __asm__("a3") = arg3;

    __asm__ volatile (
        "jalr ra, 0(%[target])"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3)
        : [target] "r"(target)
        : "ra", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return a0;
}

static inline __attribute__((always_inline))
void ack_interrupt(uint32_t mask)
{
    BB_REG32(0x60011090u) |= mask;
}

uint32_t __attribute__((section(".iram1.3"))) r_bt_bb_isr_hack(void)
{
    register uintptr_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");
    uintptr_t result = entry_a0;

    const uint32_t status = BB_REG32(0x6001108cu);

    if (status & 0x00040000u) {
        ack_interrupt(0x00040000u);
        (void)call_slot(r_ip_funcs_p, 584, result, 0, 0, 0);
        result = call_slot(r_plf_funcs_p, 44, 5, 0, 0, 0);
    }

    if (status & 0x00080000u) {
        ack_interrupt(0x00080000u);

        while (!(BB_REG32(0x600110d4u) & 0x20000000u)) {
            const uint32_t event = BB_REG32(0x600110d8u);
            const uint32_t field = (event >> 15) & 0xffu;
            const uint32_t index = (event >> 24) & 0x3fu;
            const uint32_t kind = event >> 30;

            if (index > 39u) {
                /* The supplied disassembly does not include .LC0. */
                (void)call_slot(r_plf_funcs_p, 12,
                                index, 0, (uintptr_t)"intc.c", 173);
            }

            (void)call_slot(r_ip_funcs_p, 592, field, index, kind, 0);
        }

        result = call_slot(r_plf_funcs_p, 44, 5, 0, 0, 0);
    }

    if (status & 0x00000400u) {
        ack_interrupt(0x00000400u);
        result = call_slot(r_plf_funcs_p, 240, result, 0, 0, 0);
        if (*(const uint8_t *)(result + 17u) != 0) {
            result = call_slot(r_plf_funcs_p, 252, result, 0, 0, 0);
            if (result != 0)
                result = call_slot(r_plf_funcs_p, 256, result, 0, 0, 0);
        }
    }

    if (status & 0x00010000u) {
        ack_interrupt(0x00010000u);
        result = call_slot(r_plf_funcs_p, 240, result, 0, 0, 0);
        if (*(const uint8_t *)(result + 17u) != 0)
            result = call_slot(r_plf_funcs_p, 256, result, 0, 0, 0);
    }

    if (status & 0x00008000u)
        ack_interrupt(0x00008000u);

    if (status & 0x00000002u) {
        ack_interrupt(0x00000002u);
        result = call_slot(r_plf_funcs_p, 240, result, 0, 0, 0);
        if (*(const uint8_t *)(result + 25u) == 2u)
            return (uint32_t)call_slot(r_ip_funcs_p, 2496, result, 0, 0, 0);
    }

    return (uint32_t)result;
}
