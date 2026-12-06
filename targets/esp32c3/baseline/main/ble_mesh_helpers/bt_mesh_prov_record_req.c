/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes of its local string objects.
 * For exact logging and assertion behavior, export those objects from the
 * pinned member under the cbp_req_* names below, or supply exact copies.
 * records_list must refer to the original shared slot, not a new list.
 *
 * Return declarations on the two tail-call paths preserve the RV32 a0
 * result; they do not imply that the original API documented that result.
 */

static const char cbp_req_LC3[] = "link";
static const char cbp_req_LC4[] = "./core/cbp.c";
static const char cbp_req_func_5[] = "bt_mesh_offset_out_of_bound";
static const char cbp_req_func_13[] = "send_record_rsp";

struct cbp_record {
    uint8_t prefix[8];
    union {
        uint32_t word;
        uint16_t low_half;
    } length;
};

struct cbp_records {
    uint8_t present;
    uint8_t padding[3];
    const struct cbp_record *entry[19];
};

struct cbp_config {
    uint8_t prefix[12];
    uint16_t fragment_limit;
};

struct cbp_functions {
    uint32_t first_slot;
    void *(*get_link)(const struct cbp_functions *);
    int (*fail)(uint32_t);
};

_Static_assert(sizeof(void *) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct cbp_record, length) == 8, "record layout");
_Static_assert(offsetof(struct cbp_records, entry) == 4, "list layout");
_Static_assert(offsetof(struct cbp_config, fragment_limit) == 12,
               "config layout");
_Static_assert(offsetof(struct cbp_functions, get_link) == 4 &&
               offsetof(struct cbp_functions, fail) == 8, "callback layout");

extern const struct cbp_records *records_list;

extern uint16_t bt_mesh_ext_get_be16(const uint8_t *);
extern const struct cbp_config *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_prov_record_fragment_size_get(uint16_t, uint16_t,
                                                     uint16_t);
extern void bt_mesh_prov_record_fragment_get(uint16_t, uint16_t, uint32_t,
                                            void *);
extern uint32_t bt_mesh_ext_prov_buf_headroom(void);
extern void *bt_mesh_ext_alloc_buf(uint16_t);
extern void bt_mesh_ext_prov_buf_init(void *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_u8(void *, uint8_t);
extern void bt_mesh_ext_buf_simple_add_be16(void *, uint16_t);
extern void bt_mesh_ext_buf_simple_add_mem(void *, const void *, uint32_t);
extern void *bt_mesh_ext_calloc(size_t);
extern const struct cbp_functions *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_prov_send(void *, void *);
extern void bt_mesh_ext_prov_link_set_expect(void *, uint8_t);
extern int bt_mesh_ext_free_buf(void *);
extern void bt_mesh_lib_log_error(const char *, ...);
extern _Noreturn void __assert_func(const char *, int, const char *,
                                   const char *);

int bt_mesh_prov_record_req(const uint8_t *request)
{
    uint16_t id = bt_mesh_ext_get_be16(request);
    uint16_t offset = bt_mesh_ext_get_be16(request + 2);
    uint16_t maximum = bt_mesh_ext_get_be16(request + 4);
    uint16_t total = 0;
    uint32_t fragment_size = 0;
    uint8_t status = 1;
    const struct cbp_records *list;
    const struct cbp_record *record;
    const struct cbp_functions *funcs;
    void *buffer;
    void *link;

    if (maximum == 0) {
        bt_mesh_lib_log_error("Invalid fragment maximum size, 0x%04x", 0);
        return bt_mesh_ext_funcs_get()->fail(2);
    }

    if (id > 18) {
        bt_mesh_lib_log_error("Record id is RFU, 0x%04x", (int)id);
        goto respond;
    }

    list = records_list;
    if (list == NULL)
        bt_mesh_lib_log_error("%s, Records List not exists!", "bt_mesh_prov_record_exist");

    if (list == NULL || ((UINT32_C(1) << id) & list->present) == 0) {
        bt_mesh_lib_log_error("Requested record id is not present");
        goto respond;
    }

    record = list->entry[id];
    if (record != NULL) {
        total = record->length.low_half;
    } else {
        bt_mesh_lib_log_error("Provisioning record not exist");
        list = records_list;
        if (list == NULL) {
            bt_mesh_lib_log_error("%s, Records List not exists!", cbp_req_func_5);
            goto bad_offset;
        }
        record = list->entry[id];
        if (record == NULL) {
            bt_mesh_lib_log_error("%s, Records List entry not exists!", cbp_req_func_5);
            goto bad_offset;
        }
    }

    if ((uint32_t)offset > record->length.word)
        goto bad_offset;

    if (maximum >= bt_mesh_ext_config_get()->fragment_limit)
        maximum = bt_mesh_ext_config_get()->fragment_limit;

    fragment_size = bt_mesh_prov_record_fragment_size_get(id, offset, maximum);
    status = 0;
    goto respond;

bad_offset:
    bt_mesh_lib_log_error("Requested offset is out of bounds");
    status = 2;

respond:
    buffer = bt_mesh_ext_alloc_buf(
        (uint16_t)(bt_mesh_ext_prov_buf_headroom() + fragment_size + 8u));
    if (buffer == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_record_rsp");
        return bt_mesh_ext_funcs_get()->fail(5);
    }

    bt_mesh_ext_prov_buf_init(buffer, 11);
    bt_mesh_ext_buf_simple_add_u8(buffer, status);
    bt_mesh_ext_buf_simple_add_be16(buffer, id);
    bt_mesh_ext_buf_simple_add_be16(buffer, offset);
    bt_mesh_ext_buf_simple_add_be16(buffer, total);

    if (status == 0) {
        void *fragment = bt_mesh_ext_calloc(fragment_size);
        if (fragment == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", "send_record_rsp");
            bt_mesh_ext_funcs_get()->fail(5);
            return bt_mesh_ext_free_buf(buffer);
        }
        bt_mesh_prov_record_fragment_get(id, offset, fragment_size, fragment);
        bt_mesh_ext_buf_simple_add_mem(buffer, fragment, fragment_size);
        /* The original does not free the fragment here. */
    }

    funcs = bt_mesh_ext_funcs_get();
    /* The original indirect call leaves the table pointer in a0. */
    link = funcs->get_link(funcs);
    if (link == NULL)
        __assert_func(cbp_req_LC4, 66, cbp_req_func_13, cbp_req_LC3);

    if (bt_mesh_ext_prov_send(link, buffer) != 0) {
        bt_mesh_lib_log_error("Failed to send Provisioning Record Response");
        bt_mesh_ext_funcs_get()->fail(7);
    } else {
        bt_mesh_ext_prov_link_set_expect(link, 255);
    }

    return bt_mesh_ext_free_buf(buffer);
}
