/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

/*
 * The nominal prototype lists only a0, but the original implementation
 * also consumes the incoming a1 as the address of the output flags.
 */
uint32_t mesh_recv_process_flag_rv32(uint32_t, uint32_t)
    __asm__("mesh_recv_process_flag");

uint32_t mesh_recv_process_flag_rv32(uint32_t input_addr, uint32_t flags_addr)
{
    unsigned line;

    if (input_addr == 0) {
        line = 1274;
    } else {
        uint32_t header_addr = *(const mesh_word_t *)(uintptr_t)input_addr;

        if (header_addr == 0) {
            line = 1275;
        } else if (flags_addr == 0) {
            line = 1279;
        } else {
            uint8_t bits = ((const uint8_t *)(uintptr_t)header_addr)[14];
            volatile mesh_word_t *flags =
                (volatile mesh_word_t *)(uintptr_t)flags_addr;

            if (bits & 0x20u)
                *flags |= 0x08u;
            if (bits & 0x10u)
                *flags |= 0x04u;
            return 0;
        }
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;

        if (osi) {
            mesh_log_fn log = (mesh_log_fn)osi[83];

            if (log) {
                static const char tag[] = "mesh";
                mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
                int now = (int)timestamp();

                log(3u, tag, "I (%d) %s: %s %u null args\n",
                    now, tag, "mesh.c", line);
            }
        }
    }

    return 0x4008u;
}
