/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef uintptr_t (*get_link_base_fn)(void);
typedef uint32_t (*get_link_limit_fn)(void);
typedef void (*close_link_fn)(void *link, uint32_t reason);

extern const void *bt_mesh_ext_funcs_get(void);
extern int bt_mesh_ext_prov_link_test_bit(void *link, uint32_t bit);
extern void bt_mesh_lib_log_error(const char *format, ...);

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(sizeof(get_link_base_fn) == 4 &&
               sizeof(get_link_limit_fn) == 4 &&
               sizeof(close_link_fn) == 4, "requires 32-bit function pointers");

/*
 * The listing identifies the out-of-range diagnostic as .LC28 but does
 * not include its bytes. Supply the original format here if exact
 * diagnostic text is needed for out-of-range arguments.
 */
#ifndef BT_MESH_LINK_CLOSE_LC28
#define BT_MESH_LINK_CLOSE_LC28 "Invalid provisioning link index: %u"
#endif

int bt_mesh_provisioner_send_link_close(uint32_t link_index)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    get_link_limit_fn get_link_limit;
    memcpy(&get_link_limit, table + 32, sizeof get_link_limit);

    if (link_index >= get_link_limit()) {
        bt_mesh_lib_log_error("Invalid provisioning link index %u", (unsigned)link_index);
        return -22;
    }

    table = bt_mesh_ext_funcs_get();
    get_link_base_fn get_link_base;
    memcpy(&get_link_base, table + 28, sizeof get_link_base);

    void *link = (void *)(get_link_base() + (uintptr_t)link_index);
    int bit_is_set = bt_mesh_ext_prov_link_test_bit(link, 3) != 0;

    table = bt_mesh_ext_funcs_get();
    close_link_fn close_link;
    memcpy(&close_link, table + 40, sizeof close_link);
    close_link(link, 2);

    return bit_is_set ? 0 : -22;
}
