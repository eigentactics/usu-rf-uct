/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly gives the relocation to .LC28 but not its contents.
 * Supply the original NUL-terminated string under this name when linking
 * to reproduce the out-of-range logging call exactly.
 */

extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_prov_link_test_bit(uint32_t link, uint32_t bit);
extern void bt_mesh_lib_log_error(const char *format, ...);

typedef uint32_t (*get_word_fn)(void);
typedef void (*send_invite_fn)(uint32_t link);
typedef void (*reject_link_fn)(uint32_t link, uint32_t reason);

_Static_assert(sizeof(get_word_fn) == 4, "RV32 function pointer required");
_Static_assert(sizeof(send_invite_fn) == 4, "RV32 function pointer required");
_Static_assert(sizeof(reject_link_fn) == 4, "RV32 function pointer required");

int bt_mesh_provisioner_send_prov_invite(uint32_t index)
{
    const unsigned char *table;
    get_word_fn get_limit;
    get_word_fn get_base;
    uint32_t link;

    table = bt_mesh_ext_funcs_get();
    memcpy(&get_limit, table + 32, sizeof get_limit);
    if (index >= get_limit()) {
        bt_mesh_lib_log_error("Invalid provisioning link index %u",
                              index);
        return -22;
    }

    table = bt_mesh_ext_funcs_get();
    memcpy(&get_base, table + 28, sizeof get_base);
    link = index + get_base();

    if (bt_mesh_ext_prov_link_test_bit(link, 3) != 0) {
        send_invite_fn send_invite;

        table = bt_mesh_ext_funcs_get();
        memcpy(&send_invite, table + 36, sizeof send_invite);
        send_invite(link);
        return 0;
    }

    {
        reject_link_fn reject_link;

        table = bt_mesh_ext_funcs_get();
        memcpy(&reject_link, table + 40, sizeof reject_link);
        reject_link(link, 2);
    }
    return -22;
}
