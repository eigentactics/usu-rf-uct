/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies the two format strings but does not show
 * their bytes. The link must supply the original strings under these
 * names; local .LC symbols in the archive cannot resolve these references
 * unless they are exported or copied into a companion object.
 */

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

int is_received(const uint8_t *bitmap, uint32_t index)
{
    if (bitmap == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", "check_received");
        return 0;
    }

    uint32_t byte_index = index >> 3;
    uint32_t bit_index = index & 7u;

    bt_mesh_lib_log_info("Check received, number 0x%08lx, byte %lu, bit %d, %d", index, byte_index,
                         bit_index, 1);

    return (int)(((uint32_t)bitmap[byte_index] >> bit_index & 1u) ^ 1u);
}
