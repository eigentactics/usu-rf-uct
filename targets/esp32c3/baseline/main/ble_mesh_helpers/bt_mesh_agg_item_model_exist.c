/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The listing shows a relocation to .LC4 but does not include the string's
 * bytes. Define BT_MESH_AGG_LC4 as the exact string literal, or provide those
 * bytes (including the terminating NUL) in bt_mesh_agg_item_model_exist_lc4
 * at link time. A guessed format string would change the warning call.
 */
#ifndef BT_MESH_AGG_LC4
extern const char bt_mesh_agg_item_model_exist_lc4[];
#define BT_MESH_AGG_LC4 bt_mesh_agg_item_model_exist_lc4
#endif

struct bt_mesh_elem;
struct bt_mesh_model;

extern struct bt_mesh_elem *bt_mesh_ext_elem_find(uint16_t addr);
extern struct bt_mesh_model *bt_mesh_ext_elem_get_model(
    struct bt_mesh_elem *elem, uint32_t index);
extern struct bt_mesh_model *bt_mesh_ext_elem_get_vnd_model(
    struct bt_mesh_elem *elem, uint32_t index);

/* Use RV32 register-width types to pass the count and result unchanged. */
extern uint32_t bt_mesh_ext_elem_get_model_count(struct bt_mesh_elem *elem);
extern uint32_t bt_mesh_ext_elem_get_vnd_model_count(struct bt_mesh_elem *elem);
extern uint32_t bt_mesh_ext_model_is_opcode_belongs(
    struct bt_mesh_model *models, uint32_t count, uint32_t opcode);
extern void bt_mesh_lib_log_warn(const char *format, ...);

uint32_t bt_mesh_agg_item_model_exist(uint16_t addr, uint32_t opcode)
{
    struct bt_mesh_elem *elem = bt_mesh_ext_elem_find(addr);
    struct bt_mesh_model *models;
    uint32_t count;

    if (elem == 0) {
        bt_mesh_lib_log_warn("AggAddrNotFnd:%04x", (int)addr);
        return 0;
    }

    if (opcode < UINT32_C(0x10000)) {
        models = bt_mesh_ext_elem_get_model(elem, 0);
        count = bt_mesh_ext_elem_get_model_count(elem);
    } else {
        models = bt_mesh_ext_elem_get_vnd_model(elem, 0);
        count = bt_mesh_ext_elem_get_vnd_model_count(elem);
    }

    return bt_mesh_ext_model_is_opcode_belongs(models, count, opcode);
}
