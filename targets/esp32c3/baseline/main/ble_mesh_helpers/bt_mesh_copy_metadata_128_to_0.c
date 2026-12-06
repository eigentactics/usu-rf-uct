/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t metadata_128;
extern uint32_t metadata_0;
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies the log argument as .LC17 but does not show
 * its contents. The link must expose the original literal as .LC17:
 * a local symbol in cm_data.c.o cannot resolve this reference as-is.
 */

int bt_mesh_copy_metadata_128_to_0(void)
{
    uint32_t value = metadata_128;

    if (value == 0) {
        bt_mesh_lib_log_error("Metadata 128 not exists");
        return -22;
    }

    metadata_0 = value;
    return 0;
}
