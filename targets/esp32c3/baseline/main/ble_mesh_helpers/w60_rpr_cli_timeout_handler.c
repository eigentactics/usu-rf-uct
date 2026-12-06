/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly gives relocation names, not the log string bytes.
 * The replacement must be linked with the original data symbols below.
 * If those symbols are local, expose them as linkable aliases when
 * replacing the original text section.
 */

extern void *volatile rpr_client_lock;

extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_ext_mutex_lock(void *);
extern uintptr_t bt_mesh_ext_mutex_unlock(void *);

extern void *bt_mesh_ext_timer_get_with_work(void *);
extern int bt_mesh_ext_timer_free(void *);
extern void *bt_mesh_ext_client_node_get_with_work(void *);
extern const void *bt_mesh_ext_client_node_get_ctx(void *);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *);
extern void *bt_mesh_ext_client_node_get_model(void *);
extern void bt_mesh_ext_client_free_node(void *);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(const void *);
extern void bt_mesh_rpr_cli_handle_link_timeout(void *, uint16_t, uint32_t);

extern const unsigned char *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_ext_free(void *);

/* Retain the external memcpy call rather than using a compiler builtin. */
extern void *copy_context(void *, const void *, size_t) __asm__("memcpy");

typedef void (*timeout_callback_t)(uint32_t, uint8_t, void *, void *,
                                   uintptr_t, uintptr_t);

struct __attribute__((__may_alias__)) timeout_funcs_view {
    unsigned char prefix[720];
    timeout_callback_t callback;
};

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct timeout_funcs_view, callback) == 720,
               "unexpected callback offset");

/* Forward the unlock call's a0 value, as the original tail call does. */
uintptr_t w60_rpr_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive remote provisioning status timeout");
    bt_mesh_ext_mutex_lock(rpr_client_lock);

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

    const void *ctx = bt_mesh_ext_client_node_get_ctx(node);
    uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
    void *model = bt_mesh_ext_client_node_get_model(node);
    bt_mesh_ext_client_free_node(node);

    bt_mesh_lib_log_warn("Opc:%08lx:TmO", opcode);
    uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    bt_mesh_rpr_cli_handle_link_timeout(model, addr, opcode);

    void *ctx_copy = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[42]);
    if (ctx_copy == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", "timeout_handler");
        goto unlock;
    }

    /* The original fetches the context again after the node-free call. */
    const void *copy_src = bt_mesh_ext_client_node_get_ctx(node);
    size_t copy_size = bt_mesh_ext_config_get()[42];
    copy_context(ctx_copy, copy_src, copy_size);

    const struct timeout_funcs_view *funcs = bt_mesh_ext_funcs_get();
    timeout_callback_t callback = funcs->callback;
    uint8_t event = bt_mesh_ext_config_get()[124];
    callback(opcode, event, model, ctx_copy, 0, 0);
    bt_mesh_ext_free(ctx_copy);

unlock:
    return bt_mesh_ext_mutex_unlock(rpr_client_lock);
}
