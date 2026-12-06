/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Bind these names to the original read-only objects when linking.
 * They may need to be exported from the archive member: the disassembly
 * identifies the objects by relocation but does not contain their bytes.
 */

extern void *volatile sar_client_lock;

extern void bt_mesh_lib_log_warn(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_ext_mutex_lock(void *lock);

/* Model the exit at the RV32 ABI level: the tail call forwards a0. */
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);

extern void *bt_mesh_ext_timer_get_with_work(void *work);
extern int bt_mesh_ext_timer_free(void *timer);
extern void *bt_mesh_ext_client_node_get_with_work(void *work);
extern const void *bt_mesh_ext_client_node_get_ctx(void *node);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_model(void *node);
extern void bt_mesh_ext_client_free_node(void *node);

extern const unsigned char *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);

/* Keep the copy as an external call rather than a compiler builtin. */
extern void *timeout_copy(void *dst, const void *src, size_t size)
    __asm__("memcpy");

typedef void (*timeout_callback_t)(uint32_t opcode, uint8_t event,
                                   void *model, void *ctx,
                                   uintptr_t arg4, uintptr_t arg5);

struct __attribute__((__may_alias__)) timeout_funcs_view {
    unsigned char prefix[728];
    timeout_callback_t callback;
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4 &&
               sizeof(uintptr_t) == 4 && sizeof(timeout_callback_t) == 4,
               "w60_sar_cli_timeout_handler requires the RV32 ILP32 ABI");
_Static_assert(offsetof(struct timeout_funcs_view, callback) == 728,
               "incorrect function-table layout");

uintptr_t w60_sar_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive sar configuration status timeout");
    bt_mesh_ext_mutex_lock(sar_client_lock);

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
    timeout_copy(ctx_copy, ctx, copy_size);

    uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
    void *model = bt_mesh_ext_client_node_get_model(node);
    bt_mesh_ext_client_free_node(node);

    const struct timeout_funcs_view *funcs = bt_mesh_ext_funcs_get();
    timeout_callback_t callback = funcs->callback;
    uint8_t event = bt_mesh_ext_config_get()[133];
    callback(opcode, event, model, ctx_copy, 0, 0);

    bt_mesh_ext_free(ctx_copy);

unlock:
    return bt_mesh_ext_mutex_unlock(sar_client_lock);
}
