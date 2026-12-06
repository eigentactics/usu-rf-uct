/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly gives the relocations for .LC27, .LC4, and .LC26,
 * but not their contents. Supply these three arrays with the exact
 * NUL-terminated strings from cbp.c.o when linking this replacement.
 */
static const char bt_mesh_pvnr_records_list_lc4[] = "./core/cbp.c";  /* assertion file */
static const char bt_mesh_pvnr_records_list_lc26[] = "base"; /* assertion expression */

extern uint16_t bt_mesh_ext_buf_simple_pull_be16(void *buf);
extern const void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_warn(const char *format, ...);
extern _Noreturn void __assert_func(const char *file, int line,
                                    const char *function,
                                    const char *expression);

/* These are aligned scalar loads from objects whose C types are opaque here. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*slot28_fn)(void);
typedef uint32_t (*slot36_fn)(uint32_t);
typedef uint32_t (*slot48_fn)(uint16_t, void *);

static uint32_t load_slot(const void *table, unsigned offset)
{
    const unsigned char *bytes = table;
    return *(const alias_u32 *)(bytes + offset);
}

/* The return type carries the callback's RV32 a0 result unchanged. */
uint32_t bt_mesh_pvnr_records_list(uint32_t first, void *buf)
{
    (void)bt_mesh_ext_buf_simple_pull_be16(buf);

    uint16_t len = *(const alias_u16 *)((const unsigned char *)buf + 4);
    if ((uint8_t)(len >> 1) == 0) {
        bt_mesh_lib_log_warn("No provisioning records stored on device");
        const void *table = bt_mesh_ext_funcs_get();
        return ((slot36_fn)(uintptr_t)load_slot(table, 36))(first);
    }

    const void *table = bt_mesh_ext_funcs_get();
    uint32_t value = ((slot28_fn)(uintptr_t)load_slot(table, 28))();
    if (value == 0) {
        __assert_func(bt_mesh_pvnr_records_list_lc4, 499, __func__,
                      bt_mesh_pvnr_records_list_lc26);
    }

    table = bt_mesh_ext_funcs_get();
    return ((slot48_fn)(uintptr_t)load_slot(table, 48))(
        (uint16_t)(first - value), buf);
}
