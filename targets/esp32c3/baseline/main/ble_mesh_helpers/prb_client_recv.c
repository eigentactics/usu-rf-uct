/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes at .LC0 and .LC1.
 * Define PRB_RECV_LC0 and PRB_RECV_LC1 as the exact extracted string
 * literals, or link those bytes under the corresponding symbols below.
 * .LC1 is used even with non-null inputs when no client node is found.
 */
#ifndef PRB_RECV_LC0
extern const char prb_client_recv_lc0[];
#define PRB_RECV_LC0 prb_client_recv_lc0
#endif

#ifndef PRB_RECV_LC1
extern const char prb_client_recv_lc1[];
#define PRB_RECV_LC1 prb_client_recv_lc1
#endif

typedef struct {
    uint32_t words[3];
} prb_simple_buf;

typedef void (*prb_recv_callback)(uint32_t opcode, uint8_t selector,
                                  void *model, void *ctx,
                                  void *data, uint16_t len);

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4 &&
               sizeof(int) == 4 && sizeof(prb_recv_callback) == 4,
               "prb_client_recv requires RV32 ILP32");
_Static_assert(sizeof(prb_simple_buf) == 12, "unexpected buffer layout");

extern void *prb_client_lock;

extern void bt_mesh_ext_mutex_lock(void *lock);
extern void bt_mesh_ext_buf_simple_init_with_data(prb_simple_buf *buf,
                                                  void *data, size_t len);
extern void *bt_mesh_ext_is_client_recv_publish_msg(void *model, void *ctx,
                                                    prb_simple_buf *buf,
                                                    int flag);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_timer(void *node);
extern int bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_client_free_node(void *node);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_msg_ctx_get_recv_op(void *ctx);

/*
 * These declarations model the observed a0 register result. The listing
 * does not establish whether the original source prototypes were void.
 */
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

uintptr_t prb_client_recv(void *model, void *ctx, void *data, size_t len)
{
    prb_simple_buf buf = {{0, 0, 0}};

    if (model == NULL || ctx == NULL)
        return bt_mesh_lib_log_error("%s, Invalid parameter", __func__);

    bt_mesh_ext_mutex_lock(prb_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(&buf, data, len);

    void *node = bt_mesh_ext_is_client_recv_publish_msg(model, ctx, &buf, 1);
    if (node == NULL) {
        uint32_t recv_op = bt_mesh_ext_msg_ctx_get_recv_op(ctx);
        bt_mesh_lib_log_error("Unexpected Private Beacon status 0x%04lx", recv_op);
    } else {
        uint32_t index =
            bt_mesh_ext_client_node_get_opcode(node) - UINT32_C(0x8060);
        uint8_t selector = UINT8_MAX;

        if (index <= 7 && ((UINT32_C(0xdb) >> index) & 1u) != 0) {
            const unsigned char *config = bt_mesh_ext_config_get();
            selector = config[121];
        }

        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0) {
            uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
            bt_mesh_ext_client_free_node(node);

            const unsigned char *funcs = bt_mesh_ext_funcs_get();
            prb_recv_callback callback;
            __builtin_memcpy(&callback, funcs + 708, sizeof callback);
            callback(opcode, selector, model, ctx, data, (uint16_t)len);
        }
    }

    return bt_mesh_ext_mutex_unlock(prb_client_lock);
}
