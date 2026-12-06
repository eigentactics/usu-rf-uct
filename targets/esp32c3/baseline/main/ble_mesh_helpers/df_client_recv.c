/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *df_client_lock;

struct df_recv_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

typedef void (*df_recv_callback_t)(uint32_t opcode, uint8_t status,
                                   void *model, void *ctx,
                                   void *data, size_t len);

struct __attribute__((__may_alias__)) df_recv_funcs_view {
    unsigned char prefix[692];
    df_recv_callback_t recv;
};

_Static_assert(sizeof(struct df_recv_buf) == 12, "buf layout");
_Static_assert(offsetof(struct df_recv_funcs_view, recv) == 692, "recv offset");

extern void bt_mesh_ext_mutex_lock(void *lock);
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);
extern void bt_mesh_ext_buf_simple_init_with_data(struct df_recv_buf *buf,
                                                 void *data, size_t len);
extern void *bt_mesh_ext_is_client_recv_publish_msg(void *model, void *ctx,
                                                    struct df_recv_buf *buf,
                                                    int flag);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_timer(void *node);
extern int bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_client_free_node(void *node);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const struct df_recv_funcs_view *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

uintptr_t df_client_recv(void *model, void *ctx, void *data, size_t len)
{
    struct df_recv_buf buf = {0};

    bt_mesh_ext_mutex_lock(df_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(&buf, data, len);

    void *node = bt_mesh_ext_is_client_recv_publish_msg(model, ctx, &buf, 1);
    if (node != NULL) {
        uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
        uint8_t status = UINT8_MAX;

        if (opcode <= UINT32_C(0x809a)) {
            if (opcode > UINT32_C(0x807a)) {
                uint32_t bit = UINT32_C(1) << (opcode - UINT32_C(0x807b));
                if ((UINT32_C(0x92403692) & bit) != 0u) {
                    status = bt_mesh_ext_config_get()[83];
                } else if ((UINT32_C(0x492a8049) & bit) != 0u) {
                    status = bt_mesh_ext_config_get()[82];
                }
            }
        } else {
            uint32_t idx = opcode - UINT32_C(0x809c);
            if (idx <= 19u) {
                uint32_t bit = UINT32_C(1) << idx;
                if ((UINT32_C(0x00048949) & bit) != 0u) {
                    status = bt_mesh_ext_config_get()[82];
                } else if ((UINT32_C(0x00091212) & bit) != 0u) {
                    status = bt_mesh_ext_config_get()[83];
                }
            }
        }

        bt_mesh_lib_log_info("DfRspRecv:%08lx", opcode);

        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0) {
            bt_mesh_ext_client_free_node(node);
            const struct df_recv_funcs_view *funcs = bt_mesh_ext_funcs_get();
            funcs->recv(opcode, status, model, ctx, data, len);
        }
    }

    return bt_mesh_ext_mutex_unlock(df_client_lock);
}
