/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * The disassembly does not contain the bytes of .LC8 or .LC6.
 * When linking this replacement, supply those exact strings under the
 * assembler names below. If they are local symbols in the original
 * object, export aliases for them or copy the strings into the replacement.
 */

extern void *brc_client_lock;
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_ext_mutex_lock(void *);

/* Forward the unlock call's a0 result, as the original tail call does. */
extern uintptr_t bt_mesh_ext_mutex_unlock(void *);

extern void *bt_mesh_ext_timer_get_with_work(void *);
extern int bt_mesh_ext_timer_free(void *);
extern void *bt_mesh_ext_client_node_get_with_work(void *);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern const void *bt_mesh_ext_client_node_get_ctx(void *);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *);
extern void *bt_mesh_ext_client_node_get_model(void *);
extern void bt_mesh_ext_client_free_node(void *);
extern void bt_mesh_ext_free(void *);

typedef void (*timeout_event_fn)(uint32_t, uint8_t, void *, void *,
                                 const void *, size_t);

struct __attribute__((__may_alias__)) mesh_ext_funcs {
    unsigned char reserved[684];
    timeout_event_fn timeout_event;
};

extern const struct mesh_ext_funcs *bt_mesh_ext_funcs_get(void);

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct mesh_ext_funcs, timeout_event) == 684,
               "unexpected callback offset");

uintptr_t w60_brc_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive Bridge Configuration status timeout");
    bt_mesh_ext_mutex_lock(brc_client_lock);

    void *timer = bt_mesh_ext_timer_get_with_work(work);
    if (timer == NULL || bt_mesh_ext_timer_free(timer) != 0)
        goto unlock;

    void *node = bt_mesh_ext_client_node_get_with_work(work);
    if (node == NULL)
        goto unlock;

    size_t allocation_size = bt_mesh_ext_config_get()[42];
    void *ctx_copy = bt_mesh_ext_calloc(allocation_size);
    if (ctx_copy == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", "timeout_handler");
        goto unlock;
    }

    const void *ctx = bt_mesh_ext_client_node_get_ctx(node);
    size_t copy_size = bt_mesh_ext_config_get()[42];
    memcpy(ctx_copy, ctx, copy_size);

    uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
    void *model = bt_mesh_ext_client_node_get_model(node);
    bt_mesh_ext_client_free_node(node);

    timeout_event_fn callback = bt_mesh_ext_funcs_get()->timeout_event;
    uint8_t event = bt_mesh_ext_config_get()[79];
    callback(opcode, event, model, ctx_copy, NULL, 0);
    bt_mesh_ext_free(ctx_copy);

unlock:
    return bt_mesh_ext_mutex_unlock(brc_client_lock);
}
