/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t comp_128;
extern uint32_t comp_0;
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies the log argument as .LC6 but does not
 * show its contents. To link this translation unit separately, expose
 * that constant under this name or replace this declaration with an
 * array initialized to the exact bytes from cm_data.c.o.
 */

int bt_mesh_copy_comp_128_to_0(void)
{
    uint32_t value = comp_128;

    if (value == 0) {
        bt_mesh_lib_log_error("Comp Data 128 not exists");
        return -22;
    }

    comp_0 = value;
    return 0;
}
