/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *records_list;
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies .LC2 but does not include its bytes.
 * For an exact replacement, supply the original NUL-terminated string
 * as a link-visible symbol named .LC2.
 */

uint32_t bt_mesh_prov_record_exist(uint32_t record_id)
{
    const uint8_t *list = records_list;

    if (list == 0) {
        bt_mesh_lib_log_error("%s, Records List not exists!", __func__);
        return 0;
    }

    /* RV32 SLL uses only the low five bits of the shift count. */
    return (uint32_t)list[0] & (UINT32_C(1) << (record_id & UINT32_C(31)));
}
