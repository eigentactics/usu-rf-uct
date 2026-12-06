/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly does not include the bytes of .LC2 or .LC9.
 * Bind these two declarations to the original NUL-terminated strings
 * when linking. The error paths cannot be reproduced exactly without them.
 */

extern const void *records_list;
extern void bt_mesh_lib_log_error(const char *format, ...);

size_t bt_mesh_prov_record_size(uint32_t index)
{
    const void *list = records_list;
    uintptr_t slot;
    uint32_t record;
    uint32_t size;

    if (list == NULL) {
        bt_mesh_lib_log_error("%s, Records List not exists!", __func__);
        return 0;
    }

    slot = (uintptr_t)list + (index << 2) + 4u;
    memcpy(&record, (const void *)slot, sizeof record);

    if (record == 0) {
        bt_mesh_lib_log_error("Provisioning record not exist");
        return 0;
    }

    memcpy(&size, (const void *)((uintptr_t)record + 8u), sizeof size);
    return size;
}
