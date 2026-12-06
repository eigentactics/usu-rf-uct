/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * ESP32-C3 RV32IMC, little-endian ILP32.
 *
 * The listing identifies the log and assertion objects by relocation, but
 * does not give their bytes. Bind the cbp_records_* data symbols below to
 * the indicated objects from cbp.c.o. If records_list is local, expose that
 * object as well. These bindings must refer to the original objects, not
 * copies of the mutable records_list pointer.
 *
 * uintptr_t models the RV32 a0 result of the original tail calls. The
 * listing does not establish whether that result is part of a non-void
 * source-level API.
 */

#include <stdint.h>
#include <string.h>

_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4,
               "This translation unit requires RV32 ILP32");

struct prov_buf;
struct prov_link;

extern const unsigned char *volatile records_list;

static const char cbp_records_lc3[] = "link";       /* .LC3 */
static const char cbp_records_lc4[] = "./core/cbp.c";       /* .LC4 */
static const char cbp_records_func_7[] = "bt_mesh_prov_record_exist";    /* __func__.7 */
static const char cbp_records_func_12[] = "bt_mesh_prov_records_get";   /* __func__.12 */

extern uint32_t bt_mesh_ext_prov_buf_headroom(void);
extern struct prov_buf *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_prov_buf_init(struct prov_buf *buf, uint8_t opcode);
extern void bt_mesh_ext_buf_simple_add_be16(struct prov_buf *buf,
                                           uint16_t value);
extern const void *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_prov_send(struct prov_link *link, struct prov_buf *buf);
extern void bt_mesh_ext_prov_link_set_expect(struct prov_link *link,
                                             uint8_t opcode);
extern uintptr_t bt_mesh_ext_free_buf(struct prov_buf *buf);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                   const char *function,
                                   const char *expression);

/* At the offset-4 indirect call, a0 still holds the table address. */
typedef struct prov_link *(*get_link_slot)(const void *);
typedef uintptr_t (*fail_slot)(uint32_t);

_Static_assert(sizeof(get_link_slot) == 4 && sizeof(fail_slot) == 4,
               "This translation unit requires RV32 function pointers");

static fail_slot load_fail_slot(const void *table)
{
    fail_slot fn;
    memcpy(&fn, (const unsigned char *)table + 8, sizeof fn);
    return fn;
}

uintptr_t bt_mesh_prov_records_get(void)
{
    const unsigned char *list = records_list;
    uint16_t remaining = 0;

    if (list != 0) {
        uint32_t word;
        memcpy(&word, list, sizeof word);
        remaining = (uint16_t)((word >> 19) & UINT32_C(0xff));
    } else {
        bt_mesh_lib_log_error("%s, Records List not exists!", "bt_mesh_prov_records_count_get");
    }

    uint32_t headroom = bt_mesh_ext_prov_buf_headroom();
    struct prov_buf *buf =
        bt_mesh_ext_alloc_buf((uint16_t)(headroom + 3u + 2u * remaining));

    if (buf == 0) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return load_fail_slot(bt_mesh_ext_funcs_get())(5);
    }

    bt_mesh_ext_prov_buf_init(buf, 13);
    bt_mesh_ext_buf_simple_add_be16(buf, 0);

    for (uint16_t id = 0; remaining != 0 && id <= 18; ++id) {
        list = records_list;
        if (list == 0) {
            bt_mesh_lib_log_error("%s, Records List not exists!", cbp_records_func_7);
        } else if (((uint32_t)list[0] & (UINT32_C(1) << id)) != 0) {
            bt_mesh_ext_buf_simple_add_be16(buf, id);
            --remaining;
        }
    }

    const void *table = bt_mesh_ext_funcs_get();
    get_link_slot get_link;
    memcpy(&get_link, (const unsigned char *)table + 4, sizeof get_link);
    struct prov_link *link = get_link(table);

    if (link == 0) {
        __assert_func(cbp_records_lc4, 171, cbp_records_func_12,
                      cbp_records_lc3);
    }

    if (bt_mesh_ext_prov_send(link, buf) != 0) {
        bt_mesh_lib_log_error("Failed to send Provisioning Records List");
        load_fail_slot(bt_mesh_ext_funcs_get())(7);
    } else {
        bt_mesh_ext_prov_link_set_expect(link, 255);
    }

    return bt_mesh_ext_free_buf(buf);
}
