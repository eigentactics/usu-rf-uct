/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef void * __attribute__((__may_alias__)) alias_ptr;
typedef uint32_t (*block_get_slot_fn)(uint32_t, void *, void *);
typedef block_get_slot_fn __attribute__((__may_alias__)) alias_slot;

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_timer_submit(void *timer, uint32_t delay);
extern uint32_t bt_mesh_lib_log_error(const char *fmt, ...);
extern int is_received(void *chunks, uint16_t block_num);
extern int is_all_not_received(void *missing, uint16_t total_chunks);
extern void *bt_mesh_ext_alloc_buf(uint16_t size);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_model_msg_init(void *buf, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint16_t val);
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *mem, uint16_t len);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *buf, uint32_t cb, uint32_t cb_data);
extern uint32_t bt_mesh_ext_free_buf(void *buf);

static uint32_t send_blob_block_status(uint8_t *srv, void *ctx, uint32_t status)
{
    uint32_t word52 = *(const alias_u32 *)(srv + 52);
    uint32_t fmt = (word52 >> 8) & 3u;
    void *buf;
    int err;

    if (fmt == 1u) {
        void *chunks = *(const alias_ptr *)(srv + 64);
        if (chunks != NULL && is_received(chunks, *(const alias_u16 *)(srv + 28))) {
            /* keep fmt == 1u */
        } else {
            void *missing = *(const alias_ptr *)(srv + 72);
            if (missing == NULL) {
                fmt = 0u;
            } else {
                fmt = (uint8_t)((is_all_not_received(missing, *(const alias_u16 *)(srv + 40)) ^ 1u) << 1);
            }
        }
    } else if ((fmt & 1u) != 0u) {
        return bt_mesh_lib_log_error("Unknown Transfer Mode 0x%02x for sending BLOB Block Status", 3);
    } else {
        fmt = 0u;
    }

    buf = bt_mesh_ext_alloc_buf((uint16_t)(*(const alias_u16 *)(srv + 76) + 10u));
    if (buf == NULL) {
        return bt_mesh_lib_log_error("%s, Out of memory", __func__);
    }

    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, srv[52]);
    bt_mesh_ext_model_msg_init(buf, 103u);
    bt_mesh_ext_buf_simple_add_u8(buf, (uint8_t)(status | (fmt << 6)));
    bt_mesh_ext_buf_simple_add_le16(buf, *(const alias_u16 *)(srv + 28));
    bt_mesh_ext_buf_simple_add_le16(buf, *(const alias_u16 *)(srv + 36));
    if (fmt == 2u) {
        bt_mesh_ext_buf_simple_add_mem(buf, *(const alias_ptr *)(srv + 72), *(const alias_u16 *)(srv + 76));
    }

    err = bt_mesh_ext_model_send(*(const alias_ptr *)(srv + 0), ctx, buf, 0u, 0u);
    if (err != 0) {
        bt_mesh_lib_log_error("Failed to send BLOB Block Status (err %d)", err);
    }

    return bt_mesh_ext_free_buf(buf);
}

uint32_t blob_block_get(void *model, void *ctx)
{
    uint8_t *srv;
    uint32_t state;

    if (model == NULL) {
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");
    }

    srv = bt_mesh_ext_model_get_user_data(model);
    if (srv == NULL) {
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");
    }

    if (srv[100] != 0u) {
        uint32_t delay = ((uint32_t)*(const alias_u16 *)(srv + 80) + 1u) * 10000u;
        void *timer = *(const alias_ptr *)(srv + 104);
        bt_mesh_timer_submit(timer, delay);
    }

    state = srv[54];
    if (state >= 2u && state <= 4u) {
        return send_blob_block_status(srv, ctx, 0u);
    }
    if (state == 5u) {
        return send_blob_block_status(srv, ctx, 10u);
    }
    if (state <= 1u) {
        return send_blob_block_status(srv, ctx, 4u);
    }

    {
        uint32_t sel = bt_mesh_ext_config_get()[111];
        const uint8_t *funcs = bt_mesh_ext_funcs_get();
        block_get_slot_fn slot = *(const alias_slot *)(funcs + 740);
        return slot(sel, model, ctx);
    }
}
