/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly gives the relocations for .LC0 and .LC1, but not their
 * contents. The link must provide the exact NUL-terminated strings from
 * brc_cli.c.o under the aliases below. If brc_client_lock is local in that
 * object, the link must also expose it under the name used here.
 *
 * The original C return type is not recoverable from this listing.
 * uintptr_t preserves the RV32 a0 value left by the final call on each path.
 */
extern void *brc_client_lock;

struct brc_recv_buf {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *storage;
};

typedef void (*brc_recv_callback)(uint32_t opcode, uint8_t status,
                                  void *model, void *ctx,
                                  void *data, size_t len);

struct __attribute__((__may_alias__)) brc_recv_funcs_view {
    unsigned char prefix[684];
    brc_recv_callback recv;
};

_Static_assert(sizeof(uintptr_t) == 4 && sizeof(size_t) == 4,
               "requires the RV32 ILP32 ABI");
_Static_assert(sizeof(struct brc_recv_buf) == 12,
               "unexpected buffer layout");
_Static_assert(offsetof(struct brc_recv_funcs_view, recv) == 684,
               "unexpected callback offset");

extern void bt_mesh_ext_mutex_lock(void *lock);
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);
extern void bt_mesh_ext_buf_simple_init_with_data(struct brc_recv_buf *buf,
                                                 void *data, size_t len);
extern void *bt_mesh_ext_is_client_recv_publish_msg(void *model, void *ctx,
                                                    struct brc_recv_buf *buf,
                                                    int flag);
extern uint32_t bt_mesh_ext_msg_ctx_get_recv_op(void *ctx);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_timer(void *node);
extern int bt_mesh_ext_timer_free(void *timer);
extern void bt_mesh_ext_client_free_node(void *node);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_debug(const char *format, ...);

uintptr_t brc_client_recv(void *model, void *ctx, void *data, size_t len)
{
    struct brc_recv_buf buf = {0};

    if (model == NULL || ctx == NULL)
        return bt_mesh_lib_log_error("%s, Invalid parameter", __func__);

    bt_mesh_ext_mutex_lock(brc_client_lock);
    bt_mesh_ext_buf_simple_init_with_data(&buf, data, len);

    void *node = bt_mesh_ext_is_client_recv_publish_msg(model, ctx, &buf, 1);
    if (node == NULL) {
        uint32_t opcode = bt_mesh_ext_msg_ctx_get_recv_op(ctx);
        bt_mesh_lib_log_debug("Unexpected Bridge Configuration status 0x%04lx", opcode);
    } else {
        uint32_t index = bt_mesh_ext_client_node_get_opcode(node)
                       - UINT32_C(0x80b1);
        uint8_t status = UINT8_MAX;

        if (index <= 10 && ((UINT32_C(0x55b) >> index) & 1u) != 0)
            status = bt_mesh_ext_config_get()[77];

        void *timer = bt_mesh_ext_client_node_get_timer(node);
        if (bt_mesh_ext_timer_free(timer) == 0) {
            uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
            bt_mesh_ext_client_free_node(node);

            const struct brc_recv_funcs_view *funcs = bt_mesh_ext_funcs_get();
            funcs->recv(opcode, status, model, ctx, data, len);
        }
    }

    return bt_mesh_ext_mutex_unlock(brc_client_lock);
}
