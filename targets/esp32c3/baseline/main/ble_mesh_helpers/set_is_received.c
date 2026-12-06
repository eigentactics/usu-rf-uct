/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly names the format strings but does not include their
 * bytes. Supply the exact string literals as SET_IS_RECEIVED_LC0 and
 * SET_IS_RECEIVED_LC3 at build time, or export the original data under
 * the assembler names below. The original object-local labels alone
 * cannot satisfy references from a separate translation unit.
 */
#ifndef SET_IS_RECEIVED_LC0
static const char set_is_received_lc0[] = "%s, Invalid parameter";
#define SET_IS_RECEIVED_LC0 set_is_received_lc0
#endif

#ifndef SET_IS_RECEIVED_LC3
static const char set_is_received_lc3[] = "Set received, number 0x%08lx, byte %lu, bit %d, %d";
#define SET_IS_RECEIVED_LC3 set_is_received_lc3
#endif

extern void bt_mesh_lib_log_info(const char *format, ...);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

/* uintptr_t models the observed RV32 a0 value, not a recovered C prototype. */
uintptr_t set_is_received(uint8_t *bitmap, uint32_t index)
{
    if (bitmap == 0)
        return bt_mesh_lib_log_error("%s, Invalid parameter", "set_received");

    const uint32_t offset = index >> 3;
    const uint32_t bit = index & 7u;

    bt_mesh_lib_log_info("Set received, number 0x%08lx, byte %lu, bit %d, %d", index, offset, bit, 1);

    volatile uint8_t *const byte = bitmap + offset;
    const uint8_t old = *byte;
    *byte = (uint8_t)(old & ~(1u << bit));
    return (uintptr_t)byte;
}
