/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

uint32_t mesh_send_process_flag(uint32_t);

static inline uint32_t load_word(uintptr_t address)
{
    uint32_t value;
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r"(value) : "r"(address) : "memory");
    return value;
}

static inline void store_word(uintptr_t address, uint32_t value)
{
    __asm__ volatile ("sw %0, 0(%1)"
                      : : "r"(value), "r"(address) : "memory");
}

static inline void or_word(uintptr_t address, uint32_t mask)
{
    store_word(address, load_word(address) | mask);
}

static uint32_t mesh_send_process_flag_impl(uint32_t address, uint32_t flags)
    __attribute__((used, noinline));

static uint32_t mesh_send_process_flag_impl(uint32_t address, uint32_t flags)
{
    uintptr_t packet = address != 0 ? load_word(address) : 0;

    if (packet == 0) {
        const uint32_t error = 0x4008u;

        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;

            if (osi != 0) {
                typedef void (*log_fn)(unsigned, const char *,
                                       const char *, ...);
                typedef uint32_t (*timestamp_fn)(uint32_t);
                log_fn log_write = (log_fn)osi[332 / 4];

                if (log_write != 0) {
                    static const char tag[] = "mesh";
                    static const char file[] = "mesh.c";
                    static const char format[] =
                        "I (%d) %s: %s %u null args\n";
                    uint32_t timestamp = ((timestamp_fn)osi[340 / 4])(error);

                    log_write(3u, tag, format, timestamp, tag, file,
                              address == 0 ? 692u : 693u);
                }
            }
        }
        return error;
    }

    volatile uint8_t *header_flags = (volatile uint8_t *)(packet + 14u);
    uintptr_t packet_word = packet + 18u;
    uintptr_t state_word = (uintptr_t)address + 40u;

    if (flags & 0x04u) {
        *header_flags |= 0x10u;
        *(volatile uint8_t *)((uintptr_t)address + 18u) = 0;
    }
    if (flags & 0x08u)
        *header_flags |= 0x20u;
    if (flags & 0x01u)
        *header_flags |= 0x40u;
    if (flags & 0x02u)
        or_word(packet_word, 0x00400000u);
    if (flags & 0x20u)
        or_word(packet_word, 0x04000000u);
    if (flags & 0x1000u)
        or_word(packet_word, 0x00800000u);
    if (flags & 0x10u)
        or_word(state_word, 0x00000002u);
    if (flags & 0x40u) {
        or_word(packet_word, 0x08000000u);
        or_word(state_word, 0x00000002u);
        or_word(packet_word, 0x00400000u);
    }

    return 0;
}

/* The original entry reads flags from a1 despite the one-argument prototype. */
__asm__(
    ".pushsection .text.mesh_send_process_flag,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl mesh_send_process_flag\n"
    ".type mesh_send_process_flag, @function\n"
    "mesh_send_process_flag:\n"
    "tail mesh_send_process_flag_impl\n"
    ".size mesh_send_process_flag, .-mesh_send_process_flag\n"
    ".popsection\n"
);
