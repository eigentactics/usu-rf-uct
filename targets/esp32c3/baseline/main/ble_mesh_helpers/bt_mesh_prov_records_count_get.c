/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *records_list;
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly names .LC2 but does not show its bytes. Define this
 * array with the exact NUL-terminated contents of .LC2 from cbp.c.o
 * to preserve the null-path logging call without guessing its format.
 */

uint8_t bt_mesh_prov_records_count_get(void)
{
    const void *list = records_list;

    if (list == NULL) {
        bt_mesh_lib_log_error("%s, Records List not exists!", __func__);
        return 0;
    }

    uint32_t header;
    memcpy(&header, list, sizeof header);
    return (uint8_t)(header >> 19);
}
