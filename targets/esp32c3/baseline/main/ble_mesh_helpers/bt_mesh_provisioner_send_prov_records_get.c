/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly identifies the log strings by relocation, but does not
 * include their bytes. The defaults below are substitutes. For exact log
 * output, define these macros to the corresponding strings from cbp.c.o.
 */
#ifndef CBP_LOG_LC0
#define CBP_LOG_LC0 "%s: Failed to allocate provisioning buffer"
#endif
#ifndef CBP_LOG_LC28
#define CBP_LOG_LC28 "Invalid provisioning link index %u"
#endif
#ifndef CBP_LOG_LC29
#define CBP_LOG_LC29 "Failed to send Provisioning Records Get"
#endif

extern const void *bt_mesh_ext_funcs_get(void);
extern bool bt_mesh_ext_prov_link_test_bit(void *link, int bit);
extern uint16_t bt_mesh_ext_prov_buf_headroom(void);
extern void *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_prov_buf_init(void *buf, uint8_t pdu_type);
extern int bt_mesh_ext_prov_send(void *link, void *buf);
extern void bt_mesh_ext_prov_link_set_expect(void *link, uint8_t pdu_type);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_lib_log_error(const char *format, ...);

typedef uint32_t (*link_limit_fn)(void);
typedef uintptr_t (*link_base_fn)(void);
typedef void (*close_link_fn)(void *link, uint8_t reason);

_Static_assert(sizeof(uintptr_t) == 4, "Requires RV32 ILP32");
_Static_assert(sizeof(link_limit_fn) == 4 && sizeof(link_base_fn) == 4 &&
               sizeof(close_link_fn) == 4, "Requires 32-bit callback slots");

static void close_failed_link(void *link)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    close_link_fn close_link;

    memcpy(&close_link, table + 40, sizeof close_link);
    close_link(link, 2);
}

int bt_mesh_provisioner_send_prov_records_get(uint32_t link_index)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    link_limit_fn link_limit;
    link_base_fn link_base;
    void *link;
    void *buf;
    uint16_t size;

    memcpy(&link_limit, table + 32, sizeof link_limit);
    if (link_index >= link_limit()) {
        bt_mesh_lib_log_error("Invalid provisioning link index %u", (unsigned int)link_index);
        return -22;
    }

    table = bt_mesh_ext_funcs_get();
    memcpy(&link_base, table + 28, sizeof link_base);
    link = (void *)(link_base() + (uintptr_t)link_index);

    if (!bt_mesh_ext_prov_link_test_bit(link, 3)) {
        close_failed_link(link);
        return -22;
    }

    size = (uint16_t)(bt_mesh_ext_prov_buf_headroom() + 7u);
    buf = bt_mesh_ext_alloc_buf(size);
    if (buf == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_prov_records_get");
        close_failed_link(link);
        return 0;
    }

    bt_mesh_ext_prov_buf_init(buf, 12);
    if (bt_mesh_ext_prov_send(link, buf) == 0) {
        bt_mesh_ext_prov_link_set_expect(link, 13);
    } else {
        bt_mesh_lib_log_error("Failed to send Provisioning Record Get");
        close_failed_link(link);
    }

    bt_mesh_ext_free_buf(buf);
    return 0;
}
