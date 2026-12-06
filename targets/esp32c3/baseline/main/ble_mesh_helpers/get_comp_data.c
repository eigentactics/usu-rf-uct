/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* ABI declarations for the pinned RV32 build. */
extern const void *bt_mesh_ext_config_get(void);
extern uint16_t bt_mesh_ext_comp_get_cid(const void *comp);
extern uint16_t bt_mesh_ext_comp_get_pid(const void *comp);
extern uint16_t bt_mesh_ext_comp_get_vid(const void *comp);
extern uint32_t bt_mesh_ext_comp_get_elem_count(const void *comp);
extern const void *bt_mesh_ext_comp_get_elem(const void *comp, uint8_t index);

extern uint16_t bt_mesh_ext_elem_get_loc(const void *elem);
extern uint32_t bt_mesh_ext_elem_get_model_count(const void *elem);
extern uint32_t bt_mesh_ext_elem_get_vnd_model_count(const void *elem);
extern const void *bt_mesh_ext_elem_get_model(const void *elem, uint8_t index);
extern const void *bt_mesh_ext_elem_get_vnd_model(const void *elem, uint8_t index);

extern uint16_t bt_mesh_ext_model_get_id(const void *model);
extern uint16_t bt_mesh_ext_model_get_vnd_cid(const void *model);
extern uint16_t bt_mesh_ext_model_get_vnd_id(const void *model);

extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint16_t value);
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t value);
extern uint32_t bt_mesh_ext_buf_simple_tailroom(const void *buf);

typedef uint32_t config_word_t __attribute__((__may_alias__));
typedef uint16_t config_halfword_t __attribute__((__may_alias__));

static uint32_t config_flags(void)
{
    const void *config = bt_mesh_ext_config_get();
    return *(const volatile config_word_t *)config;
}

void get_comp_data(void *buf, const void *comp, uint32_t check_tailroom)
{
    uint16_t features = (uint16_t)((config_flags() >> 12) & 1u);
    features |= (uint16_t)(((config_flags() >> 7) & 1u) << 1);
    features |= (uint16_t)(((config_flags() >> 14) & 1u) << 2);
    features |= (uint16_t)(((config_flags() >> 15) & 1u) << 3);

    bt_mesh_ext_buf_simple_add_le16(buf, bt_mesh_ext_comp_get_cid(comp));
    bt_mesh_ext_buf_simple_add_le16(buf, bt_mesh_ext_comp_get_pid(comp));
    bt_mesh_ext_buf_simple_add_le16(buf, bt_mesh_ext_comp_get_vid(comp));

    const unsigned char *config = bt_mesh_ext_config_get();
    uint16_t crpl = *(const volatile config_halfword_t *)(config + 14);
    bt_mesh_ext_buf_simple_add_le16(buf, crpl);
    bt_mesh_ext_buf_simple_add_le16(buf, features);

    for (uint32_t i = 0;; ++i) {
        uint32_t elem_count = bt_mesh_ext_comp_get_elem_count(comp);
        if (i >= elem_count)
            return;

        const void *elem = bt_mesh_ext_comp_get_elem(comp, (uint8_t)i);
        if (check_tailroom != 0) {
            uint32_t room = bt_mesh_ext_buf_simple_tailroom(buf);
            uint32_t model_count = bt_mesh_ext_elem_get_model_count(elem);
            uint32_t vendor_count = bt_mesh_ext_elem_get_vnd_model_count(elem);
            uint16_t needed = (uint16_t)(4u + 2u * model_count + 4u * vendor_count);
            if (room < needed)
                return;
        }

        bt_mesh_ext_buf_simple_add_le16(buf, bt_mesh_ext_elem_get_loc(elem));
        bt_mesh_ext_buf_simple_add_u8(buf, (uint8_t)bt_mesh_ext_elem_get_model_count(elem));
        bt_mesh_ext_buf_simple_add_u8(buf, (uint8_t)bt_mesh_ext_elem_get_vnd_model_count(elem));

        for (uint32_t j = 0; j < bt_mesh_ext_elem_get_model_count(elem); ++j) {
            const void *model = bt_mesh_ext_elem_get_model(elem, (uint8_t)j);
            bt_mesh_ext_buf_simple_add_le16(buf, bt_mesh_ext_model_get_id(model));
        }

        for (uint32_t j = 0; j < bt_mesh_ext_elem_get_vnd_model_count(elem); ++j) {
            const void *model = bt_mesh_ext_elem_get_vnd_model(elem, (uint8_t)j);
            bt_mesh_ext_buf_simple_add_le16(buf, bt_mesh_ext_model_get_vnd_cid(model));
            bt_mesh_ext_buf_simple_add_le16(buf, bt_mesh_ext_model_get_vnd_id(model));
        }
    }
}
