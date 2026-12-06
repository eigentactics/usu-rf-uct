/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct bt_mesh_directed_pub_policy_set {
    uint8_t direct_pub_policy;
    uint16_t element_addr;
    uint16_t company_id;
    uint16_t model_id;
};

_Static_assert(offsetof(struct bt_mesh_directed_pub_policy_set, direct_pub_policy) == 0 &&
               offsetof(struct bt_mesh_directed_pub_policy_set, element_addr) == 2 &&
               offsetof(struct bt_mesh_directed_pub_policy_set, company_id) == 4 &&
               offsetof(struct bt_mesh_directed_pub_policy_set, model_id) == 6,
               "RV32 bt_mesh_directed_pub_policy_set layout");

struct k_work;

extern uint32_t bt_mesh_ext_client_common_get_opcode(const void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_directed_pub_policy_set(void *common, const struct bt_mesh_directed_pub_policy_set *set)
{
    if (common == NULL || set == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (set->direct_pub_policy > 1u) {
        bt_mesh_lib_log_error("Invalid directed pub policy 0x%02x", set->direct_pub_policy);
        return -22;
    }

    if ((int16_t)set->element_addr <= 0) {
        bt_mesh_lib_log_error("Invalid element address 0x%04x", set->element_addr);
        return -22;
    }

    _Alignas(4) uint8_t storage[13];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_u8(&msg, set->direct_pub_policy);
    bt_mesh_ext_buf_simple_add_le16(&msg, set->element_addr);
    if (set->company_id != 0xffffu) {
        bt_mesh_ext_buf_simple_add_le16(&msg, set->company_id);
    }
    bt_mesh_ext_buf_simple_add_le16(&msg, set->model_id);

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
