/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct prov_link;
struct net_buf_simple;

/*
 * The disassembly shows references to .LC0 and .LC1 but not their bytes.
 * Supply these two arrays with the exact NUL-terminated strings from
 * cbp.c.o to preserve the logging arguments.
 */

/*
 * The two tail-call targets determine what is left in a0. Use an
 * RV32 register-sized return type to forward it; the disassembly does
 * not establish whether the original source declared a return value.
 */
typedef uintptr_t rv32_word;
typedef rv32_word (*link_failure_fn)(struct prov_link *, unsigned int);
typedef uint16_t (*record_field_fn)(struct prov_link *);

struct prov_ext_funcs {
    unsigned char reserved_0[40];
    link_failure_fn link_failure;
    unsigned char reserved_44[12];
    record_field_fn record_id;
    unsigned char reserved_60[4];
    record_field_fn fragment_offset;
    unsigned char reserved_68[4];
    record_field_fn fragment_max_size;
};

_Static_assert(sizeof(rv32_word) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct prov_ext_funcs, link_failure) == 40, "slot 40");
_Static_assert(offsetof(struct prov_ext_funcs, record_id) == 56, "slot 56");
_Static_assert(offsetof(struct prov_ext_funcs, fragment_offset) == 64, "slot 64");
_Static_assert(offsetof(struct prov_ext_funcs, fragment_max_size) == 72, "slot 72");

/* The original leaves the incoming link pointer in a0 for this call. */
extern rv32_word bt_mesh_ext_prov_buf_headroom(struct prov_link *);
extern struct net_buf_simple *bt_mesh_ext_alloc_buf(uint16_t);
extern void bt_mesh_ext_prov_buf_init(struct net_buf_simple *, uint8_t);
extern const struct prov_ext_funcs *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_buf_simple_add_be16(struct net_buf_simple *, uint16_t);
extern int bt_mesh_ext_prov_send(struct prov_link *, struct net_buf_simple *);
extern void bt_mesh_ext_prov_link_set_expect(struct prov_link *, uint8_t);
extern rv32_word bt_mesh_ext_free_buf(struct net_buf_simple *);
extern void bt_mesh_lib_log_error(const char *, ...);

rv32_word send_prov_record_req(struct prov_link *link)
{
    uint16_t capacity = (uint16_t)(bt_mesh_ext_prov_buf_headroom(link) + 7u);
    struct net_buf_simple *buf = bt_mesh_ext_alloc_buf(capacity);

    if (buf == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return bt_mesh_ext_funcs_get()->link_failure(link, 2u);
    }

    bt_mesh_ext_prov_buf_init(buf, 10u);

    uint16_t field = bt_mesh_ext_funcs_get()->record_id(link);
    bt_mesh_ext_buf_simple_add_be16(buf, field);

    field = bt_mesh_ext_funcs_get()->fragment_offset(link);
    bt_mesh_ext_buf_simple_add_be16(buf, field);

    field = bt_mesh_ext_funcs_get()->fragment_max_size(link);
    bt_mesh_ext_buf_simple_add_be16(buf, field);

    if (bt_mesh_ext_prov_send(link, buf) == 0) {
        bt_mesh_ext_prov_link_set_expect(link, 11u);
    } else {
        bt_mesh_lib_log_error("Failed to send Provisioning Record Request");
        (void)bt_mesh_ext_funcs_get()->link_failure(link, 2u);
    }

    return bt_mesh_ext_free_buf(buf);
}
