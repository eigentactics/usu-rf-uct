/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef void * __attribute__((__may_alias__)) alias_ptr;
typedef uint32_t (*transfer_get_slot_fn)(uint32_t, void *, void *);
typedef transfer_get_slot_fn __attribute__((__may_alias__)) alias_slot;

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_timer_submit(void *timer, uint32_t delay);
extern void *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_model_msg_init(void *buf, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint16_t val);
extern void bt_mesh_ext_buf_simple_add_le32(void *buf, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *mem, uint16_t len);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *buf, uint32_t cb, uint32_t cb_data);
extern uint32_t bt_mesh_ext_free_buf(void *buf);

static uint32_t send_blob_transfer_status(uint8_t *srv, void *ctx, uint32_t status)
{
    void *buf = bt_mesh_ext_alloc_buf((uint16_t)(*(const alias_u16 *)(srv + 68) + 23u));
    uint32_t word52;
    uint8_t state;
    int err;

    if (buf == NULL) {
        return bt_mesh_lib_log_error("", __func__);
    }

    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, srv[52]);
    bt_mesh_ext_model_msg_init(buf, 0x8303u);

    word52 = *(const alias_u32 *)(srv + 52);
    bt_mesh_ext_buf_simple_add_u8(buf, status | ((word52 >> 2) & 0xc0u));

    state = srv[54];
    bt_mesh_ext_buf_simple_add_u8(buf, state);

    state = srv[54];
    if (state != 0u) {
        if (state == 1u) {
            bt_mesh_ext_buf_simple_add_mem(buf, srv + 55, 8u);
        } else {
            bt_mesh_ext_buf_simple_add_le32(buf, *(const alias_u32 *)(srv + 12));
            bt_mesh_ext_buf_simple_add_u8(buf, srv[16]);
            bt_mesh_ext_buf_simple_add_le16(buf, *(const alias_u16 *)(srv + 108));
            bt_mesh_ext_buf_simple_add_mem(buf, *(const alias_ptr *)(srv + 64), *(const alias_u16 *)(srv + 68));
        }
    }

    err = bt_mesh_ext_model_send(*(const alias_ptr *)(srv + 0), ctx, buf, 0u, 0u);
    if (err != 0) {
        bt_mesh_lib_log_error("Failed to send BLOB Transfer Status (err %d)", err);
    }

    return bt_mesh_ext_free_buf(buf);
}

uint32_t blob_transfer_get(void *model, void *ctx, const uint8_t *buf)
{
    uint16_t len = *(const alias_u16 *)(buf + 4);
    uint8_t *srv;

    if (len != 0u) {
        return bt_mesh_lib_log_error("Invalid BLOB Transfer Get (len %d)", (uint32_t)len);
    }

    if (model == NULL) {
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");
    }

    srv = bt_mesh_ext_model_get_user_data(model);
    if (srv == NULL) {
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");
    }

    send_blob_transfer_status(srv, ctx, 0u);

    if (srv[100] != 0u) {
        uint32_t delay = ((uint32_t)*(const alias_u16 *)(srv + 80) + 1u) * 10000u;
        void *timer = *(const alias_ptr *)(srv + 104);
        bt_mesh_timer_submit(timer, delay);
    }

    {
        uint32_t sel = bt_mesh_ext_config_get()[108];
        const uint8_t *funcs = bt_mesh_ext_funcs_get();
        transfer_get_slot_fn slot = *(const alias_slot *)(funcs + 740);
        return slot(sel, model, ctx);
    }
}
