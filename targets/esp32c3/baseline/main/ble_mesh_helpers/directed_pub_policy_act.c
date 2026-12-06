/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint32_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void *bt_mesh_ext_elem_find(uint32_t addr);
extern void *bt_mesh_ext_model_find(void *elem, uint32_t id);
extern void *bt_mesh_ext_model_find_vnd(void *elem, uint32_t cid, uint32_t id);
extern void *bt_mesh_ext_model_get_pub(void *model);
extern void **bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_model_msg_init(void *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *msg, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_le16(void *msg, uint32_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *msg, void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

void directed_pub_policy_act(void *model, void *ctx, void *buf, uint32_t op)
{
    uint8_t msg_data[14];
    struct net_buf_simple msg = { msg_data, 0, 14, msg_data };
    uint32_t policy = 0;
    uint32_t elem_addr;
    uint32_t cid;
    uint32_t mod_id;
    uint32_t status;
    void *elem;
    void *target_model;

    if (op == 0x80a5) {
        policy = bt_mesh_ext_buf_simple_pull_u8(buf);
        if (policy > 1U) {
            bt_mesh_lib_log_error("Invalid directed pub policy 0x%02x", policy);
            return;
        }
    }

    elem_addr = bt_mesh_ext_buf_simple_pull_le16(buf);
    if ((int16_t)elem_addr <= 0) {
        bt_mesh_lib_log_error("Prohibited element address 0x%04x", elem_addr);
        return;
    }

    if (*(const alias_u16 *)((const uint8_t *)buf + 4) == 4U) {
        cid = bt_mesh_ext_buf_simple_pull_le16(buf);
        if (cid == 0xffffU) {
            bt_mesh_lib_log_error("Invalid company identifiers");
            return;
        }
        mod_id = bt_mesh_ext_buf_simple_pull_le16(buf);
        elem = bt_mesh_ext_elem_find(elem_addr);
        if (elem == 0) {
            bt_mesh_lib_log_warn("Invalid address field");
            status = 1U;
            goto send_status;
        }
        target_model = bt_mesh_ext_model_find_vnd(elem, cid, mod_id);
    } else {
        mod_id = bt_mesh_ext_buf_simple_pull_le16(buf);
        elem = bt_mesh_ext_elem_find(elem_addr);
        cid = 0xffffU;
        if (elem == 0) {
            bt_mesh_lib_log_warn("Invalid address field");
            status = 1U;
            goto send_status;
        }
        target_model = bt_mesh_ext_model_find(elem, mod_id);
    }

    if (target_model == 0) {
        bt_mesh_lib_log_warn("Invalid model field");
        status = 2U;
        goto send_status;
    }

    if (bt_mesh_ext_model_get_pub(target_model) == 0) {
        bt_mesh_lib_log_warn("Invalid publish parameters");
        status = 7U;
        goto send_status;
    }

    if (op == 0x80a5) {
        ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[344 / 4])(target_model, policy);
        status = 0U;
    } else {
        policy = ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[340 / 4])(target_model);
        status = 0U;
    }

send_status:
    bt_mesh_ext_model_msg_init(&msg, 0x80a6);
    bt_mesh_ext_buf_simple_add_u8(&msg, status);
    bt_mesh_ext_buf_simple_add_u8(&msg, policy);
    bt_mesh_ext_buf_simple_add_le16(&msg, elem_addr);
    if (cid != 0xffffU) {
        bt_mesh_ext_buf_simple_add_le16(&msg, cid);
    }
    bt_mesh_ext_buf_simple_add_le16(&msg, mod_id);

    if (bt_mesh_ext_model_send(model, ctx, &msg, 0, 0) != 0) {
        bt_mesh_lib_log_error("Failed to send Directed Publish Policy Status");
    }
}
