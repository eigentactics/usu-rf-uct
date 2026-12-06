/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly identifies the log string as .LC10 but does not show
 * its bytes. To link this reconstruction, provide the original string
 * under that symbol. A local .LC10 in another object cannot resolve
 * this reference unless it is exported.
 */

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void *bt_mesh_ext_net_get_dev_key_ca(void);
extern const void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);

/* Use a separate C name so the compiler does not treat this as a builtin. */
extern void *mesh_external_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t config_word_t __attribute__((__may_alias__));

/* Model the registers at the indirect jump: a0 holds the table pointer. */
typedef uintptr_t (*reset_hook_t)(void *);
typedef reset_hook_t reset_hook_slot_t __attribute__((__may_alias__));

uintptr_t bt_mesh_reset_dev_key_ca(void)
{
    bt_mesh_lib_log_info("RstDevKeyCa");
    mesh_external_memset(bt_mesh_ext_net_get_dev_key_ca(), 0, 16);

    const void *config = bt_mesh_ext_config_get();
    if ((*(const config_word_t *)config & (UINT32_C(1) << 13)) == 0)
        return (uintptr_t)config;

    void *funcs = bt_mesh_ext_funcs_get();
    reset_hook_t hook =
        *(const reset_hook_slot_t *)((const unsigned char *)funcs + 300);
    return hook(funcs);
}
