/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not contain the log strings. The final link must
 * expose the original prb_cli.c.o data symbols referenced below (including
 * prb_client_lock if it is local). Keep their original storage.
 */
extern void *prb_client_lock;

extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_ext_mutex_lock(void *lock);
extern int bt_mesh_ext_mutex_unlock(void *lock);

extern void *bt_mesh_ext_timer_get_with_work(void *work);
extern int bt_mesh_ext_timer_free(void *timer);
extern void *bt_mesh_ext_client_node_get_with_work(void *work);
extern const void *bt_mesh_ext_client_node_get_ctx(void *node);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_model(void *node);
extern void bt_mesh_ext_client_free_node(void *node);

extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void *copy_context(void *dst, const void *src, size_t size)
    __asm__("memcpy");

typedef void (*timeout_callback_t)(uint32_t opcode, uint8_t event,
                                   void *model, void *ctx,
                                   const void *data, size_t length);

struct mesh_funcs_view {
    unsigned char prefix[708];
    timeout_callback_t callback;
};

_Static_assert(offsetof(struct mesh_funcs_view, callback) == 708,
               "unexpected callback slot offset");

extern const struct mesh_funcs_view *bt_mesh_ext_funcs_get(void);

int w60_prb_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive Mesh Private Beacon status timeout");
    bt_mesh_ext_mutex_lock(prb_client_lock);

    void *timer = bt_mesh_ext_timer_get_with_work(work);
    if (timer == NULL || bt_mesh_ext_timer_free(timer) != 0)
        goto unlock;

    void *node = bt_mesh_ext_client_node_get_with_work(work);
    if (node == NULL)
        goto unlock;

    size_t alloc_size = bt_mesh_ext_config_get()[42];
    void *ctx_copy = bt_mesh_ext_calloc(alloc_size);
    if (ctx_copy == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", "timeout_handler");
        goto unlock;
    }

    const void *ctx = bt_mesh_ext_client_node_get_ctx(node);
    size_t copy_size = bt_mesh_ext_config_get()[42];
    copy_context(ctx_copy, ctx, copy_size);

    uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
    void *model = bt_mesh_ext_client_node_get_model(node);
    bt_mesh_ext_client_free_node(node);

    timeout_callback_t callback = bt_mesh_ext_funcs_get()->callback;
    uint8_t event = bt_mesh_ext_config_get()[123];
    callback(opcode, event, model, ctx_copy, NULL, 0);
    bt_mesh_ext_free(ctx_copy);

unlock:
    return bt_mesh_ext_mutex_unlock(prb_client_lock);
}
