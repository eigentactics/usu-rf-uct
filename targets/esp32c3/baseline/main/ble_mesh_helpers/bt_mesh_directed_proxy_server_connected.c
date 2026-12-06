/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* Model the callback table using the pinned RV32 ILP32 ABI. */
typedef struct __attribute__((__may_alias__)) {
    uint8_t reserved_000[180];
    uint32_t (*conn_get_type)(void *conn);
    uint8_t reserved_184[4];
    uintptr_t (*conn_get_status_arg)(void *conn);
    void (*conn_set_flag_192)(void *conn, uint32_t value);
    void (*conn_set_flag_196)(void *conn, uint32_t value);
    uint8_t reserved_200[176];
    uint32_t (*sub_get_state_376)(void *sub);
    uint8_t reserved_380[4];
    uint32_t (*sub_get_state_384)(void *sub);
    uint8_t reserved_388[16];
    void (*sub_set_flag_404)(void *sub, uint32_t value);
    uint8_t *(*sub_get_bytes_408)(void *sub);
} mesh_ext_table_t;

_Static_assert(offsetof(mesh_ext_table_t, conn_get_type) == 180, "ABI");
_Static_assert(offsetof(mesh_ext_table_t, conn_get_status_arg) == 188, "ABI");
_Static_assert(offsetof(mesh_ext_table_t, conn_set_flag_192) == 192, "ABI");
_Static_assert(offsetof(mesh_ext_table_t, conn_set_flag_196) == 196, "ABI");
_Static_assert(offsetof(mesh_ext_table_t, sub_get_state_376) == 376, "ABI");
_Static_assert(offsetof(mesh_ext_table_t, sub_get_state_384) == 384, "ABI");
_Static_assert(offsetof(mesh_ext_table_t, sub_set_flag_404) == 404, "ABI");
_Static_assert(offsetof(mesh_ext_table_t, sub_get_bytes_408) == 408, "ABI");

extern const mesh_ext_table_t *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_net_get_sub_count(void);
extern void *bt_mesh_ext_net_get_sub(uint8_t index);
extern uint32_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void bt_mesh_directed_proxy_server_directed_proxy_caps_status_send(
    uintptr_t status_arg, void *sub);

uint32_t bt_mesh_directed_proxy_server_connected(void *conn)
{
    uint32_t type = bt_mesh_ext_funcs_get()->conn_get_type(conn);
    uintptr_t status_arg = bt_mesh_ext_funcs_get()->conn_get_status_arg(conn);

    if (type != 4u) {
        bt_mesh_ext_funcs_get()->conn_set_flag_192(conn, 1u);
    }
    bt_mesh_ext_funcs_get()->conn_set_flag_196(conn, 0u);

    uint32_t count = bt_mesh_ext_net_get_sub_count();
    uint32_t index = 0;

    while (index < count) {
        void *sub = bt_mesh_ext_net_get_sub((uint8_t)index);

        if (bt_mesh_ext_sub_get_net_idx(sub) != UINT16_MAX) {
            uint32_t state = bt_mesh_ext_funcs_get()->sub_get_state_384(sub);
            bt_mesh_ext_funcs_get()->sub_set_flag_404(sub, state == 1u);

            volatile uint8_t *bytes =
                bt_mesh_ext_funcs_get()->sub_get_bytes_408(sub);
            bytes[0] = 0;
            bytes[1] = 0;
            bytes[2] = 0;
            bytes[3] = 0;

            if (bt_mesh_ext_funcs_get()->sub_get_state_376(sub) != 2u) {
                bt_mesh_directed_proxy_server_directed_proxy_caps_status_send(
                    status_arg, sub);
            }
        }

        count = bt_mesh_ext_net_get_sub_count();
        ++index;
    }

    /* The original leaves the zero-extended low byte of index in a0. */
    return (uint8_t)index;
}
