/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct bt_mesh_comp;
struct bt_mesh_elem;

/* The count results are consumed as full a0 register values on RV32. */
extern uint32_t bt_mesh_ext_comp_get_elem_count(const struct bt_mesh_comp *comp);
extern struct bt_mesh_elem *bt_mesh_ext_comp_get_elem(
    const struct bt_mesh_comp *comp, uint8_t index);
extern uint32_t bt_mesh_ext_elem_get_model_count(const struct bt_mesh_elem *elem);
extern uint32_t bt_mesh_ext_elem_get_vnd_model_count(
    const struct bt_mesh_elem *elem);

uint16_t get_comp_data_size(const struct bt_mesh_comp *comp)
{
    uint16_t size = 10;

    for (uint32_t index = 0;
         index < bt_mesh_ext_comp_get_elem_count(comp);
         ++index) {
        struct bt_mesh_elem *elem =
            bt_mesh_ext_comp_get_elem(comp, (uint8_t)index);
        uint32_t models = bt_mesh_ext_elem_get_model_count(elem);
        uint32_t vendor_models = bt_mesh_ext_elem_get_vnd_model_count(elem);

        size = (uint16_t)(size + 4u + 2u * models + 4u * vendor_models);
    }

    return size;
}
