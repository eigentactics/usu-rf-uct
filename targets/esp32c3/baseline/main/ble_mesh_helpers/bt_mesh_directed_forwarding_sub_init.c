/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*sub_u32_fn)(void *, uint32_t);
typedef void (*sub_u8_fn)(void *, uint8_t);
typedef void *(*sub_ptr_fn)(void *);

extern const uint32_t *bt_mesh_ext_funcs_get(void);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void bt_mesh_ext_r_mutex_create(void *mutex);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

static inline void *slot_fn(uint32_t offset)
{
    return (void *)(uintptr_t)bt_mesh_ext_funcs_get()[offset / 4];
}

int bt_mesh_directed_forwarding_sub_init(void *sub)
{
    if (!sub) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    ((sub_u32_fn)slot_fn(364))(sub, 0);
    ((sub_u32_fn)slot_fn(372))(sub, 0);

    uint32_t flags = *(const uint32_t *)bt_mesh_ext_config_get();
    ((sub_u32_fn)slot_fn(380))(sub, (flags & (1U << 11)) ? 0U : 2U);
    ((sub_u32_fn)slot_fn(388))(sub, 2);

    flags = *(const uint32_t *)bt_mesh_ext_config_get();
    ((sub_u32_fn)slot_fn(396))(sub, (flags & (1U << 14)) ? 0U : 2U);
    ((sub_u32_fn)slot_fn(440))(sub, 0);
    ((sub_u32_fn)slot_fn(448))(sub, 2);
    ((sub_u32_fn)slot_fn(464))(sub, 255);

    sub_u8_fn fn472 = (sub_u8_fn)slot_fn(472);
    fn472(sub, bt_mesh_ext_config_get()[24]);

    ((sub_u32_fn)slot_fn(480))(sub, 2);
    ((sub_u32_fn)slot_fn(488))(sub, 0);

    bt_mesh_ext_r_mutex_create(((sub_ptr_fn)slot_fn(500))(sub));

    uint32_t *list1 = (uint32_t *)((sub_ptr_fn)slot_fn(504))(sub);
    list1[0] = 0;
    list1[1] = 0;

    ((sub_u32_fn)slot_fn(528))(sub, 0);

    sub_u8_fn fn512 = (sub_u8_fn)slot_fn(512);
    fn512(sub, bt_mesh_ext_config_get()[26]);

    sub_u8_fn fn520 = (sub_u8_fn)slot_fn(520);
    fn520(sub, bt_mesh_ext_config_get()[28]);

    bt_mesh_ext_r_mutex_create(((sub_ptr_fn)slot_fn(536))(sub));

    uint32_t *list2 = (uint32_t *)((sub_ptr_fn)slot_fn(540))(sub);
    list2[0] = 0;
    list2[1] = 0;

    ((sub_u32_fn)slot_fn(548))(sub, 1);
    ((sub_u32_fn)slot_fn(456))(sub, 1);
    ((sub_u32_fn)slot_fn(556))(sub, 0);
    ((sub_u32_fn)slot_fn(564))(sub, 0);

    return 0;
}
