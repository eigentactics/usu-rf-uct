/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct mesh_buf_simple {
    uint8_t *data;
    uint16_t len;
};

struct models_metadata_status_params {
    uint8_t status;
    uint16_t first;
    uint16_t second;
    struct mesh_buf_simple *metadata;
};

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct mesh_buf_simple *);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(struct mesh_buf_simple *);
extern struct mesh_buf_simple *bt_mesh_ext_alloc_buf(size_t);
extern void bt_mesh_ext_buf_simple_add_mem(struct mesh_buf_simple *, const void *, size_t);
extern uint32_t bt_mesh_ext_free_buf(struct mesh_buf_simple *);
extern uint32_t bt_mesh_lib_log_error(const char *, ...);

extern void *lcd_client_lock;
extern void bt_mesh_ext_mutex_lock(void *lock);
extern void bt_mesh_ext_mutex_unlock(void *lock);
extern void bt_mesh_ext_buf_simple_init_with_data(void *buf, void *data, size_t len);
extern void *bt_mesh_ext_is_client_recv_publish_msg(void *model, void *ctx, void *buf, uint32_t val);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_client_node_get_timer(void *node);
extern uint32_t bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_client_free_node(void *node);
extern const uint8_t *bt_mesh_ext_funcs_get(void);

static void lcd_client_recv(void *model, void *ctx, struct models_metadata_status_params *params)
{
    uint32_t buf_storage[3] = {0, 0, 0};
    void *node;

    bt_mesh_ext_mutex_lock(lcd_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(buf_storage, params, 12u);
    node = bt_mesh_ext_is_client_recv_publish_msg(model, ctx, buf_storage, 1u);
    if (node != NULL) {
        uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
        uint32_t ttl = 255u;
        void *timer;

        if ((opcode & ~2u) == 0x8074u) {
            ttl = bt_mesh_ext_config_get()[88];
        }

        timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0u) {
            uint32_t node_op = bt_mesh_ext_client_node_get_opcode(node);
            void (*cb)(uint32_t, uint32_t, void *, void *, void *, uint32_t);
            bt_mesh_ext_client_free_node(node);
            cb = *(void (* const *)(uint32_t, uint32_t, void *, void *, void *, uint32_t))(bt_mesh_ext_funcs_get() + 700);
            cb(node_op, ttl, model, ctx, params, 12u);
        }
    }
    bt_mesh_ext_mutex_unlock(lcd_client_lock);
}

uint32_t models_metadata_status(void *model, void *ctx, struct mesh_buf_simple *buf)
{
    struct models_metadata_status_params params = {0};
    uint16_t len;

    params.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    params.first = bt_mesh_ext_buf_simple_pull_le16(buf);
    params.second = bt_mesh_ext_buf_simple_pull_le16(buf);

    len = buf->len;
    if (len != 0u) {
        params.metadata = bt_mesh_ext_alloc_buf(len);
        if (params.metadata == NULL) {
            return bt_mesh_lib_log_error("%s, Out of memory", __func__);
        }
        bt_mesh_ext_buf_simple_add_mem(params.metadata, buf->data, buf->len);
    }

    lcd_client_recv(model, ctx, &params);
    return bt_mesh_ext_free_buf(params.metadata);
}
