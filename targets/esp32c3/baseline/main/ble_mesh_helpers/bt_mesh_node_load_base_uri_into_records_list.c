/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct base_uri_record {
    uint16_t id;
    uint16_t reserved;
    void *data;
    uint32_t length;
};

struct records_list_layout {
    uint32_t flags;
    struct base_uri_record *base_uri;
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(struct base_uri_record) == 12, "record size");
_Static_assert(offsetof(struct base_uri_record, data) == 4, "data offset");
_Static_assert(offsetof(struct base_uri_record, length) == 8, "length offset");
_Static_assert(offsetof(struct records_list_layout, base_uri) == 4, "record offset");

extern struct records_list_layout *records_list;
extern void *bt_mesh_ext_calloc(size_t size);
extern _Noreturn void __assert_func(const char *file, int line,
                                    const char *function, const char *condition);

#define CBP_ASSERT_FILE "./core/cbp.c"
#define CBP_ASSERT_CONDITION "records_list->entry[record_id]"

int bt_mesh_node_load_base_uri_into_records_list(const void *uri, size_t length)
{
    struct records_list_layout *before = records_list;
    struct base_uri_record *allocated = bt_mesh_ext_calloc(12);
    struct records_list_layout *after = records_list;

    before->base_uri = allocated;
    struct base_uri_record *record = after->base_uri;
    if (record == NULL)
        __assert_func(CBP_ASSERT_FILE, 196, __func__, CBP_ASSERT_CONDITION);

    void *data = bt_mesh_ext_calloc(length);
    after = records_list;
    record->data = data;

    record = after->base_uri;
    if (record == NULL)
        __assert_func(CBP_ASSERT_FILE, 199, __func__, CBP_ASSERT_CONDITION);

    void *destination = record->data;
    record->length = (uint32_t)length;
    record->id = 0;
    memcpy(destination, uri, length);

    uint32_t flags = after->flags;
    uint32_t count = ((flags >> 19) + 1u) & UINT32_C(0xff);
    after->flags = ((flags | UINT32_C(1)) & UINT32_C(0xf807ffff))
                 | (count << 19);
    return 0;
}
