/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct mesh_cert_record {
    uint16_t id;
    uint16_t padding;
    void *data;
    uint32_t length;
};

struct mesh_cert_records {
    uint32_t header;
    struct mesh_cert_record *slots[];
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4,
               "This translation unit requires ILP32");
_Static_assert(sizeof(struct mesh_cert_record) == 12, "Record size mismatch");
_Static_assert(offsetof(struct mesh_cert_record, data) == 4, "Data offset mismatch");
_Static_assert(offsetof(struct mesh_cert_record, length) == 8, "Length offset mismatch");
_Static_assert(offsetof(struct mesh_cert_records, slots) == 4, "Slot offset mismatch");

extern struct mesh_cert_records *volatile records_list;
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                   const char *function, const char *expression);

/*
 * The listing supplies relocations, not the bytes of .LC4, .LC6, or .LC7.
 * Override these defaults with the archive's literals if exact failure-path
 * diagnostics are required.
 */
#ifndef MESH_CERT_LC4
#define MESH_CERT_LC4 "cbp.c"
#endif
#ifndef MESH_CERT_LC6
#define MESH_CERT_LC6 "record != NULL"
#endif
#ifndef MESH_CERT_LC7
#define MESH_CERT_LC7 "Invalid certificate or certificate length"
#endif

int bt_mesh_node_load_cert_into_records_list(const void *cert, uint32_t length,
                                             uint32_t index)
{
    if (cert == NULL || length == 0) {
        bt_mesh_lib_log_error("Invalid parameter");
        return -22;
    }

    volatile struct mesh_cert_records *before = records_list;
    struct mesh_cert_record *allocated = bt_mesh_ext_calloc(12);
    volatile struct mesh_cert_records *after = records_list;

    before->slots[index] = allocated;
    volatile struct mesh_cert_record *record = after->slots[index];
    if (record == NULL)
        __assert_func(MESH_CERT_LC4, 221, __func__, MESH_CERT_LC6);

    void *data = bt_mesh_ext_calloc(length);
    volatile struct mesh_cert_records *list = records_list;

    record->data = data;
    record = list->slots[index];
    if (record == NULL)
        __assert_func(MESH_CERT_LC4, 224, __func__, MESH_CERT_LC6);

    void *destination = record->data;
    record->id = (uint16_t)index;
    record->length = length;
    memcpy(destination, cert, length);

    uint32_t old_header = list->header;
    uint32_t bit = (UINT32_C(0x2000) << (index & 31u)) >> 13;
    uint32_t count = ((old_header >> 19) + 1u) & UINT32_C(0xff);

    list->header = (old_header & UINT32_C(0xf807ffff)) | (count << 19) | bit;
    return 0;
}
