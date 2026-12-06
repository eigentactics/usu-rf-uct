/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef void (*df_timeout_callback_t)(uint32_t opcode, uint8_t event,
                                      void *model, void *ctx,
                                      uintptr_t arg4, uintptr_t arg5);

struct df_timeout_config_view {
    unsigned char reserved_0[42];
    uint8_t ctx_size;
    unsigned char reserved_43[38];
    uint8_t timeout_event;
};

struct __attribute__((__may_alias__)) df_timeout_funcs_view {
    unsigned char reserved_0[692];
    df_timeout_callback_t timeout_callback;
};

_Static_assert(offsetof(struct df_timeout_config_view, ctx_size) == 42, "ctx_size offset");
_Static_assert(offsetof(struct df_timeout_config_view, timeout_event) == 81, "timeout_event offset");
_Static_assert(offsetof(struct df_timeout_funcs_view, timeout_callback) == 692, "timeout_callback offset");

extern void *df_client_lock;

extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_ext_mutex_lock(void *lock);
extern int bt_mesh_ext_mutex_unlock(void *lock);
extern void *bt_mesh_ext_timer_get_with_work(void *work);
extern int bt_mesh_ext_timer_free(void *timer);
extern void *bt_mesh_ext_client_node_get_with_work(void *work);
extern const struct df_timeout_config_view *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern const void *bt_mesh_ext_client_node_get_ctx(void *node);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_model(void *node);
extern void bt_mesh_ext_client_free_node(void *node);
extern const struct df_timeout_funcs_view *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_free(void *ptr);

int w60_df_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive directed forwarding status timeout");
    bt_mesh_ext_mutex_lock(df_client_lock);

    void *timer = bt_mesh_ext_timer_get_with_work(work);
    if (timer == NULL || bt_mesh_ext_timer_free(timer) != 0) {
        goto unlock;
    }

    void *node = bt_mesh_ext_client_node_get_with_work(work);
    if (node == NULL) {
        goto unlock;
    }

    void *ctx = bt_mesh_ext_calloc(bt_mesh_ext_config_get()->ctx_size);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", "timeout_handler");
        goto unlock;
    }

    const void *node_ctx = bt_mesh_ext_client_node_get_ctx(node);
    size_t ctx_size = bt_mesh_ext_config_get()->ctx_size;
    memcpy(ctx, node_ctx, ctx_size);

    uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
    void *model = bt_mesh_ext_client_node_get_model(node);
    bt_mesh_ext_client_free_node(node);

    df_timeout_callback_t cb = bt_mesh_ext_funcs_get()->timeout_callback;
    uint8_t event = bt_mesh_ext_config_get()->timeout_event;
    cb(opcode, event, model, ctx, 0, 0);
    bt_mesh_ext_free(ctx);

unlock:
    return bt_mesh_ext_mutex_unlock(df_client_lock);
}
