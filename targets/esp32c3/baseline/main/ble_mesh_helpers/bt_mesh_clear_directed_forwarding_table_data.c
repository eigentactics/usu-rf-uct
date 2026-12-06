/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef void *(*df_lookup_fn)(const char *);
typedef int (*df_contains_fn)(void *, uint16_t);
typedef int (*df_remove_fn)(const char *, uint16_t);
typedef void (*df_erase_fn)(const char *);

struct __attribute__((__may_alias__)) mesh_ext_funcs {
    unsigned char reserved_0[316];
    df_lookup_fn lookup;
    df_contains_fn contains;
    unsigned char reserved_324[4];
    df_remove_fn remove;
    unsigned char reserved_332[4];
    df_erase_fn erase;
};

_Static_assert(offsetof(struct mesh_ext_funcs, lookup) == 316, "lookup offset");
_Static_assert(offsetof(struct mesh_ext_funcs, contains) == 320, "contains offset");
_Static_assert(offsetof(struct mesh_ext_funcs, remove) == 328, "remove offset");
_Static_assert(offsetof(struct mesh_ext_funcs, erase) == 336, "erase offset");

extern const struct mesh_ext_funcs *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);
extern int sprintf(char *, const char *, ...);

/* Restored from settings.c.o (.LC0 in .rodata.bt_mesh_recovery_directed_forwarding_table.str1.4,
 * .LC5 in .rodata.bt_mesh_clear_directed_forwarding_table_data.str1.4). */
static const char key_format[] = "mesh/dft/%04x"; /* .LC0 */
static const char table_selector[] = "mesh/dft";  /* .LC5 */

int bt_mesh_clear_directed_forwarding_table_data(uint16_t net_idx)
{
    _Alignas(4) char key[16] = {0};
    void *table;

    bt_mesh_lib_log_debug("Directed forwarding table clear 0x%04x", net_idx); /* .LC4 */

    table = bt_mesh_ext_funcs_get()->lookup(table_selector);
    if (table == NULL)
        return 0;

    if (bt_mesh_ext_funcs_get()->contains(table, net_idx) == 0) {
        bt_mesh_lib_log_warn("No df table of sub 0x%04x exists", net_idx); /* .LC6 */
        return 0;
    }

    (void)sprintf(key, key_format, net_idx);
    bt_mesh_ext_funcs_get()->erase(key);

    if (bt_mesh_ext_funcs_get()->remove(table_selector, net_idx) != 0) {
        bt_mesh_lib_log_error("Failed to remove 0x%03x from mesh/dft", net_idx); /* .LC7 */
        return -1;
    }

    bt_mesh_lib_log_info("Clear %s Success", key); /* .LC8 */
    return 0;
}
