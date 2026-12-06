/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_net_get_sub_count(void);
extern void *bt_mesh_ext_net_get_sub(uint8_t index);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern int bt_mesh_directed_proxy_server_update_dep_node(
    unsigned int operation, void *client, unsigned int value);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The listing shows a relocation to .LC13 but does not include its bytes.
 * At link time, provide this symbol as an alias for the original .LC13
 * string, or as an array containing its exact bytes, including the NUL.
 */

typedef uint32_t (*get_client_mode_fn)(void *);
typedef void (*set_client_mode_fn)(void *, unsigned int);
typedef void (*set_sub_state_fn)(void *, unsigned int);

typedef get_client_mode_fn get_client_mode_slot __attribute__((__may_alias__));
typedef set_client_mode_fn set_client_mode_slot __attribute__((__may_alias__));
typedef set_sub_state_fn set_sub_state_slot __attribute__((__may_alias__));

uint32_t bt_mesh_directed_proxy_server_set_blacklist(void *client)
{
    const unsigned char *table = bt_mesh_ext_funcs_get();
    get_client_mode_fn get_mode =
        *(const get_client_mode_slot *)(table + 160);

    if (get_mode(client) == 1 &&
        bt_mesh_directed_proxy_server_update_dep_node(0, client, 0) != 0) {
        bt_mesh_lib_log_error("Set blacklist, failed to update dependent node");
    }

    table = bt_mesh_ext_funcs_get();
    set_client_mode_fn set_mode =
        *(const set_client_mode_slot *)(table + 192);
    set_mode(client, 4);

    uint32_t index = 0;
    uint32_t count = bt_mesh_ext_net_get_sub_count();

    while (index < count) {
        void *sub = bt_mesh_ext_net_get_sub((uint8_t)index);

        if (bt_mesh_ext_sub_get_net_idx(sub) != UINT16_MAX) {
            table = bt_mesh_ext_funcs_get();
            set_sub_state_fn set_state =
                *(const set_sub_state_slot *)(table + 404);
            set_state(sub, 0);
        }

        count = bt_mesh_ext_net_get_sub_count();
        ++index;
    }

    /* The exit path leaves the zero-extended low byte of index in a0. */
    return (uint8_t)index;
}
