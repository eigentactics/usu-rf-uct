/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * Bind these references to the original data objects. If they are local
 * to cbp.c.o, expose them when linking this replacement. The disassembly
 * supplies the format-string labels but not their contents.
 */
extern const unsigned char records_list_storage[] __asm__("records_list");
static const char log_function_name[] = "bt_mesh_offset_out_of_bound";

uint16_t bt_mesh_prov_record_fragment_size_get(uint32_t record_index,
                                             uint16_t offset,
                                             uint16_t fragment_size)
{
    const unsigned char *list;
    const unsigned char *record;
    uint32_t record_size;

    memcpy(&list, records_list_storage, sizeof list);
    if (list == NULL) {
        bt_mesh_lib_log_error("%s, Records List not exists!", "bt_mesh_offset_out_of_bound");
        goto bad_offset;
    }

    memcpy(&record, list + (4u + 4u * record_index), sizeof record);
    if (record == NULL) {
        bt_mesh_lib_log_error("%s, Records List entry not exists!", log_function_name);
        goto bad_offset;
    }

    memcpy(&record_size, record + 8, sizeof record_size);
    if (record_size < offset)
        goto bad_offset;

    if (record_size < (uint16_t)((uint32_t)offset + fragment_size))
        return (uint16_t)(record_size - offset);

    return fragment_size;

bad_offset:
    bt_mesh_lib_log_error("Fragment offset out of bounds");
    return 0;
}
