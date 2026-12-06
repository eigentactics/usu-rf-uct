/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes of .LC0 or .LC1.
 * The link must expose the original strings under these names (or these
 * declarations must be replaced with the exact strings from the object).
 */

extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

extern void *srpl_client_lock;
extern void bt_mesh_ext_mutex_lock(void *lock);
extern uintptr_t bt_mesh_ext_mutex_unlock(void *lock);

extern void *bt_mesh_ext_timer_get_with_work(void *work);
extern int bt_mesh_ext_timer_free(void *timer);
extern void *bt_mesh_ext_client_node_get_with_work(void *work);
extern const void *bt_mesh_ext_client_node_get_ctx(void *node);
extern uint32_t bt_mesh_ext_client_node_get_opcode(void *node);
extern void *bt_mesh_ext_client_node_get_model(void *node);
extern void bt_mesh_ext_client_free_node(void *node);

extern const unsigned char *bt_mesh_ext_config_get(void);
extern const unsigned char *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void *timeout_memcpy(void *dst, const void *src, size_t size)
    __asm__("memcpy");

typedef void (*timeout_event_fn)(uint32_t opcode, unsigned int event,
                                 void *model, void *ctx,
                                 uintptr_t arg4, uintptr_t arg5);

_Static_assert(sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(timeout_event_fn) == 4, "RV32 function pointer required");

/* The original tail call leaves the unlock routine's a0 as the return word. */
uintptr_t w60_srpl_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive Solicitation PDU RPL Config status timeout");
    bt_mesh_ext_mutex_lock(srpl_client_lock);

    void *timer = bt_mesh_ext_timer_get_with_work(work);
    if (timer != NULL && bt_mesh_ext_timer_free(timer) == 0) {
        void *node = bt_mesh_ext_client_node_get_with_work(work);
        if (node != NULL) {
            size_t alloc_size = bt_mesh_ext_config_get()[42];
            void *ctx_copy = bt_mesh_ext_calloc(alloc_size);

            if (ctx_copy == NULL) {
                bt_mesh_lib_log_error("%s, Out of memory", "timeout_handler");
            } else {
                const void *ctx = bt_mesh_ext_client_node_get_ctx(node);
                size_t copy_size = bt_mesh_ext_config_get()[42];
                timeout_memcpy(ctx_copy, ctx, copy_size);

                uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
                void *model = bt_mesh_ext_client_node_get_model(node);
                bt_mesh_ext_client_free_node(node);

                const unsigned char *funcs = bt_mesh_ext_funcs_get();
                timeout_event_fn event_fn;
                __builtin_memcpy(&event_fn, funcs + 732, sizeof event_fn);
                unsigned int event = bt_mesh_ext_config_get()[136];
                event_fn(opcode, event, model, ctx_copy, 0, 0);

                bt_mesh_ext_free(ctx_copy);
            }
        }
    }

    return bt_mesh_ext_mutex_unlock(srpl_client_lock);
}
