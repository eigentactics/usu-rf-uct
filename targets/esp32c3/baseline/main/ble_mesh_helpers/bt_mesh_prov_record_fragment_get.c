/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * RV32 ILP32 replacement. The disassembly does not contain the log strings
 * or the definition of records_list. The link must supply records_list and
 * expose the original objects named by the assembler labels below. If those
 * symbols are local to cbp.c.o, they must be made link-visible first.
 *
 * The source-level return type is not recoverable from these tail calls.
 * uintptr_t preserves the return register a0 from either callee.
 */

struct prov_record {
    uint32_t unused_at_0;
    const unsigned char *data;
    uint32_t length;
};

struct prov_record_list {
    uint32_t unused_at_0;
    const struct prov_record *entries[];
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4,
               "This replacement requires ILP32");
_Static_assert(offsetof(struct prov_record_list, entries) == 4,
               "Unexpected record list layout");
_Static_assert(offsetof(struct prov_record, data) == 4 &&
               offsetof(struct prov_record, length) == 8,
               "Unexpected record layout");

extern struct prov_record_list *records_list;
static const char log_no_list[] = "%s, Records List not exists!";
static const char log_no_record[] = "%s, Records List entry not exists!";
static const char log_bad_offset[] = "Fragment offset out of bounds";
static const char log_no_data[] = "%s, Provisioning record data not exists!";
static const char log_bad_end[] = "Retrieval message out of bounds";
static const char original_func_name[] = "bt_mesh_prov_record_fragment_get";

extern uintptr_t log_error_a0(const char *format, ...)
    __asm__("bt_mesh_lib_log_error");

/* Use a distinct C identifier to retain the external memcpy call. */
extern void *copy_fragment(void *dst, const void *src, size_t count)
    __asm__("memcpy");

uintptr_t bt_mesh_prov_record_fragment_get(uint32_t record_id,
                                           uint32_t offset,
                                           uint32_t count,
                                           void *dst)
{
    const struct prov_record_list *list = records_list;
    if (list == NULL)
        return log_error_a0(log_no_list, original_func_name);

    const struct prov_record *record = list->entries[record_id];
    if (record == NULL)
        return log_error_a0(log_no_record, original_func_name);

    const unsigned char *data = record->data;
    if (data == NULL)
        return log_error_a0(log_no_data, original_func_name);

    uint32_t length = record->length;
    if (length < offset)
        return log_error_a0(log_bad_offset);

    /* The bounds check uses a 16-bit sum; memcpy receives the full count. */
    if (length < (uint16_t)(offset + count))
        return log_error_a0(log_bad_end);

    return (uintptr_t)copy_fragment(dst, data + offset, count);
}
