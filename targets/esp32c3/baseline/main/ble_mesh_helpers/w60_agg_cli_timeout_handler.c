/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes of the four log formats.
 * These declarations refer to the original data. If linking this translation
 * unit separately, expose those object-local labels as link-visible symbols
 * (or rename both the exports and the assembler names below to unique names).
 */

extern void *agg_client_lock;

extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_ext_mutex_lock(void *lock);
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);
extern void *bt_mesh_ext_timer_get_with_work(void *work);
extern int bt_mesh_ext_timer_free(void *timer);
extern void *bt_mesh_ext_client_node_get_with_work(void *work);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern const void *bt_mesh_ext_client_node_get_ctx(void *node);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_model(void *node);
extern void bt_mesh_ext_client_free_node(void *node);
extern const void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_free(void *ptr);

/* Keep the external memcpy call, rather than using the compiler builtin. */
extern void *timeout_copy(void *dst, const void *src, size_t size)
    __asm__("memcpy");

typedef void (*timeout_callback_t)(uint32_t opcode, uint8_t event,
                                   void *model, void *ctx,
                                   const void *data, size_t length);

struct __attribute__((__may_alias__)) timeout_funcs {
    unsigned char prefix[676];
    timeout_callback_t callback;
};

_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(timeout_callback_t) == 4, "RV32 function pointer required");
_Static_assert(offsetof(struct timeout_funcs, callback) == 676,
               "unexpected callback offset");

/* Every exit forwards the a0 value from mutex_unlock. */
uintptr_t w60_agg_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive opcodes aggregator status timeout");
    bt_mesh_ext_mutex_lock(agg_client_lock);

    void *timer = bt_mesh_ext_timer_get_with_work(work);
    if (timer == NULL) {
        bt_mesh_lib_log_warn("InvTmrWork:%p", work);
        goto unlock;
    }

    if (bt_mesh_ext_timer_free(timer) != 0) {
        bt_mesh_lib_log_warn("TmrArdyRels:%p", timer);
        goto unlock;
    }

    void *node = bt_mesh_ext_client_node_get_with_work(work);
    if (node == NULL)
        goto unlock;

    size_t alloc_size = bt_mesh_ext_config_get()[42];
    void *ctx = bt_mesh_ext_calloc(alloc_size);
    if (ctx == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", "timeout_handler");
        goto unlock;
    }

    const void *src = bt_mesh_ext_client_node_get_ctx(node);
    size_t copy_size = bt_mesh_ext_config_get()[42];
    timeout_copy(ctx, src, copy_size);

    uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
    void *model = bt_mesh_ext_client_node_get_model(node);
    bt_mesh_ext_client_free_node(node);

    const struct timeout_funcs *funcs = bt_mesh_ext_funcs_get();
    timeout_callback_t callback = funcs->callback;
    uint8_t event = bt_mesh_ext_config_get()[73];
    callback(opcode, event, model, ctx, NULL, 0);
    bt_mesh_ext_free(ctx);

unlock:
    return bt_mesh_ext_mutex_unlock(agg_client_lock);
}
