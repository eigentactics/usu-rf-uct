/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes of .LC0 and .LC1.
 * Supply their original NUL-terminated contents under these two link-visible
 * names, or export aliases for the original constants.
 */

extern void *volatile lcd_client_lock;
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
extern const unsigned char *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_ext_free(void *ptr);

/* Use a distinct C identifier to retain the external memcpy call. */
extern void *timeout_handler_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef void (*timeout_callback_t)(uint32_t opcode, unsigned int event,
                                   void *model, void *ctx,
                                   const void *data, size_t data_len);
typedef timeout_callback_t __attribute__((__may_alias__)) callback_slot_t;

_Static_assert(sizeof(void *) == 4 && sizeof(callback_slot_t) == 4,
               "w60_lcd_cli_timeout_handler requires the RV32 ILP32 ABI");

/* Forward the word in a0 from the original tail call to unlock. */
uintptr_t w60_lcd_cli_timeout_handler(void *work)
{
    bt_mesh_lib_log_warn("Receive large composition data status timeout");
    bt_mesh_ext_mutex_lock(lcd_client_lock);

    void *timer = bt_mesh_ext_timer_get_with_work(work);
    if (timer != NULL && bt_mesh_ext_timer_free(timer) == 0) {
        void *node = bt_mesh_ext_client_node_get_with_work(work);
        if (node != NULL) {
            size_t alloc_size = bt_mesh_ext_config_get()[42];
            void *ctx = bt_mesh_ext_calloc(alloc_size);
            if (ctx == NULL) {
                bt_mesh_lib_log_error("%s, Out of memory", "timeout_handler");
            } else {
                const void *src = bt_mesh_ext_client_node_get_ctx(node);
                size_t copy_size = bt_mesh_ext_config_get()[42];
                timeout_handler_memcpy(ctx, src, copy_size);

                uint32_t opcode = bt_mesh_ext_client_node_get_opcode(node);
                void *model = bt_mesh_ext_client_node_get_model(node);
                bt_mesh_ext_client_free_node(node);

                const unsigned char *funcs = bt_mesh_ext_funcs_get();
                timeout_callback_t callback =
                    *(const volatile callback_slot_t *)(funcs + 700);
                unsigned int event = bt_mesh_ext_config_get()[87];
                callback(opcode, event, model, ctx, NULL, 0);
                bt_mesh_ext_free(ctx);
            }
        }
    }

    return bt_mesh_ext_mutex_unlock(lcd_client_lock);
}
