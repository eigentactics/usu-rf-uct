/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly gives the relocation targets but not their contents.
 * To link this replacement, expose the original objects at .LC5, .LC0,
 * and __func__.2 under the corresponding names below.
 */

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

uint32_t is_not_received(const uint8_t *bitmap, uint32_t index)
{
    if (bitmap == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter",
                              "check_received");
        return 1u;
    }

    const uint32_t byte_index = index >> 3;
    const uint32_t bit_index = index & 7u;

    bt_mesh_lib_log_info("Check received, number 0x%08lx, byte %lu, bit %d, %d", index,
                         byte_index, bit_index, 0u);

    return ((uint32_t)bitmap[byte_index] >> bit_index) & 1u;
}
