/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The listing does not include the bytes at .LC5 or establish the
 * linkage of comp_128. Link these references to the original data
 * objects. If they are local to cm_data.c.o, expose them under these
 * names before linking this replacement as a separate object.
 */
extern const void *comp_128;

/* On the pinned RV32 ABI, the count is tested as a word in a0. */
extern uintptr_t bt_mesh_ext_comp_get_elem_count(const void *comp);
extern const void *bt_mesh_ext_comp_get_elem_s(const void *comp);
extern void bt_mesh_lib_log_error(const char *format, ...);

int bt_mesh_comp_128_register(const void *comp)
{
    if (comp == 0 ||
        bt_mesh_ext_comp_get_elem_count(comp) == 0 ||
        bt_mesh_ext_comp_get_elem_s(comp) == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    comp_128 = comp;
    return 0;
}
