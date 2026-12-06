/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * The anchor must resolve to the original pointer slot, not a new copy.
 * If .LANCHOR2 is object-local, expose that slot under a link-visible
 * alias and define BLE_LOG_SLOT_SYMBOL to the alias's assembler name.
 */
#ifndef BLE_LOG_SLOT_SYMBOL
#define BLE_LOG_SLOT_SYMBOL "w59_ble_log_LANCHOR2"
#endif

extern unsigned char *volatile ble_log_slot __asm__(BLE_LOG_SLOT_SYMBOL);
extern const unsigned char *volatile r_osi_funcs_p;

_Static_assert(sizeof(uintptr_t) == 4, "RV32 ILP32 required");

static inline uintptr_t load_callback(const unsigned char *base,
                                      unsigned int offset)
{
    uintptr_t target;
    memcpy(&target, base + offset, sizeof target);
    return target;
}

/* Capture the raw a0 result without assuming a callback's C prototype. */
#define RV_CALL_CLOBBERS \
    "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6", "a6", "a7", "memory"

static inline uint32_t call_with_a0(uintptr_t target, uint32_t value)
{
    register uint32_t a0 __asm__("a0") = value;
    register uintptr_t a5 __asm__("a5") = target;

    __asm__ volatile ("jalr ra, 0(%1)"
                      : "+r"(a0), "+r"(a5)
                      :
                      : "a1", "a2", "a3", "a4", RV_CALL_CLOBBERS);
    return a0;
}

static inline uint32_t read_clock(uint32_t incoming_a0)
{
    register uint32_t a0 __asm__("a0") = incoming_a0;

    __asm__ volatile ("call lld_read_clock_us"
                      : "+r"(a0)
                      :
                      : "a1", "a2", "a3", "a4", "a5", RV_CALL_CLOBBERS);
    return a0;
}

static inline uint32_t emit_packet(uintptr_t target, uint32_t *packet)
{
    register uint32_t a0 __asm__("a0") = 8;
    register uint32_t *a1 __asm__("a1") = packet;
    register uint32_t a2 __asm__("a2") = 0;
    register uint32_t a3 __asm__("a3") = 0;
    register uint32_t a4 __asm__("a4") = 0;
    register uintptr_t a5 __asm__("a5") = target;

    __asm__ volatile ("jalr ra, 0(%5)"
                      : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3),
                        "+r"(a4), "+r"(a5)
                      :
                      : RV_CALL_CLOBBERS);
    return a0;
}

uint32_t r_ble_log_internal_x0(uint32_t value)
{
    unsigned char *state = ble_log_slot;
    if (state == 0)
        return value;

    uint32_t enabled = call_with_a0(load_callback(state, 16), value);
    if (enabled == 0)
        return 0;

    uint32_t timestamp = read_clock(enabled);
    const unsigned char *osi = r_osi_funcs_p;

    _Alignas(8) uint32_t packet[2];
    packet[0] = timestamp;
    packet[1] = value & UINT32_C(0xe7ffffff);

    /* Materialize the packet before calling the OSI hook. */
    __asm__ volatile ("" : : "m"(packet) : "memory");

    if (call_with_a0(load_callback(osi, 108), timestamp) != 0) {
        volatile unsigned char *flags = ble_log_slot;
        *flags = (unsigned char)(*flags | 2u);
        packet[1] |= UINT32_C(0x08000000);
    }

    state = ble_log_slot;
    uint32_t result = emit_packet(load_callback(state, 8), packet);
    *(volatile unsigned char *)ble_log_slot = 0;
    return result;
}
