/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;
struct bt_mesh_msg_ctx;

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern void *odp_client_lock;

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(struct net_buf_simple *buf);
extern void bt_mesh_ext_buf_simple_init_with_data(struct net_buf_simple *buf,
                                                 void *data, size_t len);
extern void bt_mesh_ext_mutex_lock(void *lock);
extern int bt_mesh_ext_mutex_unlock(void *lock);
extern void *bt_mesh_ext_is_client_recv_publish_msg(
    struct bt_mesh_model *model, struct bt_mesh_msg_ctx *ctx,
    struct net_buf_simple *buf, uint8_t status_message);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_timer(void *node);
extern int bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_client_free_node(void *node);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);

typedef void (*status_callback_t)(uint32_t opcode, uint8_t event,
                                  struct bt_mesh_model *model,
                                  struct bt_mesh_msg_ctx *ctx,
                                  uint8_t *status, size_t len);

int on_demand_private_proxy_status(struct bt_mesh_model *model,
                                   struct bt_mesh_msg_ctx *ctx,
                                   struct net_buf_simple *buf)
{
    struct {
        uint8_t padding[3];
        uint8_t status;
        struct net_buf_simple view;
    } local;

    local.status = bt_mesh_ext_buf_simple_pull_u8(buf);
    void *lock = odp_client_lock;
    local.view = (struct net_buf_simple){0};

    bt_mesh_ext_mutex_lock(lock);
    bt_mesh_ext_buf_simple_init_with_data(&local.view, &local.status, 1);

    void *node = bt_mesh_ext_is_client_recv_publish_msg(model, ctx,
                                                       &local.view, 1);
    if (node != NULL) {
        uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
        uint8_t event = UINT8_MAX;

        if (opcode - UINT32_C(0x8069) <= UINT32_C(1)) {
            const unsigned char *config = bt_mesh_ext_config_get();
            event = config[119];
        }

        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0) {
            opcode = bt_mesh_ext_client_node_get_opcode(node);
            bt_mesh_ext_client_free_node(node);

            const unsigned char *funcs = bt_mesh_ext_funcs_get();
            status_callback_t callback =
                *(const status_callback_t *)(funcs + 704);
            callback(opcode, event, model, ctx, &local.status, 1);
        }
    }

    /* The RV32 epilogue leaves the unlock call's a0 unchanged. */
    return bt_mesh_ext_mutex_unlock(odp_client_lock);
}
