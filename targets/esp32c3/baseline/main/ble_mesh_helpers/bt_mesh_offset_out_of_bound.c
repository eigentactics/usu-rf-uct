/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

/*
 * The disassembly does not include the contents of .LC2 and .LC10.
 * To preserve the logging calls, provide the original NUL-terminated
 * strings under the two external names below. If records_list is local
 * in the original object, expose that same storage to this translation
 * unit under the name records_list.
 */
extern void bt_mesh_lib_log_error(const char *format, ...);

/* Access the original objects as RV32 words without assuming their C types. */
typedef uint32_t mesh_word_t __attribute__((__may_alias__));
extern mesh_word_t records_list;

bool bt_mesh_offset_out_of_bound(uint32_t index, uint32_t offset)
{
    uint32_t list = records_list;
    if (list == 0) {
        bt_mesh_lib_log_error("%s, Records List not exists!", __func__);
        return true;
    }

    uint32_t slot = list + (index << 2) + UINT32_C(4);
    uint32_t record = *(const mesh_word_t *)(uintptr_t)slot;
    if (record == 0) {
        bt_mesh_lib_log_error("%s, Records List entry not exists!", __func__);
        return true;
    }

    uint32_t limit_address = record + UINT32_C(8);
    uint32_t limit = *(const mesh_word_t *)(uintptr_t)limit_address;
    return limit < offset;
}
