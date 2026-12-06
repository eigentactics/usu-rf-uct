/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

uint32_t mesh_parse_option(uint32_t);

/*
 * The supplied prototype names the symbol, but the binary also consumes
 * a1 (signed option count) and a2 (output address). Use the same linker
 * symbol with a C definition that receives all three RV32 ABI arguments.
 */
uint32_t mesh_parse_option_abi(uint32_t, int32_t, uint32_t *)
    __asm__("mesh_parse_option");

static uint32_t mesh_parse_option_null(int line)
{
    typedef uint32_t (*timestamp_fn)(uint32_t);
    typedef void (*log_fn)(unsigned, const char *, const char *, ...);
    static const char tag[] = "mesh";
    static const char file[] = "mesh.c";
    static const char format[] = "I (%d) %s: %s %u null args\n";

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;

        if (osi != 0 && osi[83] != 0) {
            log_fn log = (log_fn)osi[83];
            timestamp_fn timestamp = (timestamp_fn)osi[85];
            uint32_t time = timestamp(0x4008u);

            log(3u, tag, format, (int32_t)time, tag, file, (unsigned)line);
        }
    }

    return 0x4008u;
}

uint32_t mesh_parse_option_abi(uint32_t address, int32_t count,
                               uint32_t *size_out)
{
    uint32_t total = 0;

    if (address == 0)
        return mesh_parse_option_null(566);
    if (size_out == 0)
        return mesh_parse_option_null(567);
    if (count == 0)
        return UINT32_MAX;

    for (int32_t i = 0; i < count; ++i, address += 7u) {
        const uint8_t *option = (const uint8_t *)(uintptr_t)address;
        unsigned type = option[0];

        if (type < 1u || type > 8u)
            return 0x4011u;

        unsigned length = (unsigned)option[1] | ((unsigned)option[2] << 8);

        switch (type) {
        case 1:
            if (length != 8u)
                return 0x4011u;
            break;
        case 2:
            if (length != 24u)
                return 0x4011u;
            break;
        case 3:
            if (length != 154u && length != 12u)
                return 0x4011u;
            break;
        case 6:
            if (length != 5u)
                return 0x4011u;
            break;
        default:
            break;
        }

        total += length + 3u;
    }

    *size_out = total;
    return 0;
}
