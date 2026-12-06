/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

typedef void (*sar_status_fn)(uint32_t opcode, uint8_t sar,
                              void *model, void *ctx,
                              void *data, size_t len);

struct __attribute__((__may_alias__)) sar_funcs_view {
    unsigned char reserved[728];
    sar_status_fn status;
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4,
               "This implementation requires ILP32");
_Static_assert(sizeof(struct net_buf_simple) == 12,
               "Unexpected buffer descriptor layout");
_Static_assert(offsetof(struct sar_funcs_view, status) == 728,
               "Unexpected callback offset");

extern void *sar_client_lock;
extern void bt_mesh_ext_mutex_lock(void *lock);
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);
extern void bt_mesh_ext_buf_simple_init_with_data(struct net_buf_simple *buf,
                                                  void *data, size_t len);
extern void *bt_mesh_ext_is_client_recv_publish_msg(void *model, void *ctx,
                                                    struct net_buf_simple *buf,
                                                    int flag);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_timer(void *node);
extern int bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_client_free_node(void *node);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);

uintptr_t sar_client_recv(void *model, void *ctx, void *data, size_t len)
{
    struct net_buf_simple buf = {0};

    bt_mesh_ext_mutex_lock(sar_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(&buf, data, len);

    void *node = bt_mesh_ext_is_client_recv_publish_msg(model, ctx, &buf, 1);
    if (node != NULL) {
        uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
        uint8_t sar = UINT8_MAX;

        switch (opcode) {
        case 0x806c:
        case 0x806d:
        case 0x806f:
        case 0x8070:
            sar = ((const unsigned char *)bt_mesh_ext_config_get())[134];
            break;
        }

        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0) {
            opcode = bt_mesh_ext_client_node_get_opcode(node);
            bt_mesh_ext_client_free_node(node);

            const struct sar_funcs_view *funcs = bt_mesh_ext_funcs_get();
            funcs->status(opcode, sar, model, ctx, data, len);
        }
    }

    return bt_mesh_ext_mutex_unlock(sar_client_lock);
}
