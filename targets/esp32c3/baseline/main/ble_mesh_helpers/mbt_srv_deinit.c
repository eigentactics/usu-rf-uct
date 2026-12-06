/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(const void *model);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_lib_log_error(const char *format, ...);

typedef uint16_t mbt_u16_alias __attribute__((__may_alias__));
typedef void *mbt_ptr_alias __attribute__((__may_alias__));

int mbt_srv_deinit(const void *model)
{
    unsigned char *data = bt_mesh_ext_model_get_user_data(model);
    void *ptr;
    uint16_t flags;

    if (!data) {
        bt_mesh_lib_log_error("No BLOB Transfer Server context provided");
        return -22;
    }

    ptr = *(volatile mbt_ptr_alias *)(data + 64);
    bt_mesh_ext_free(ptr);

    ptr = *(volatile mbt_ptr_alias *)(data + 72);
    *(volatile mbt_u16_alias *)(data + 68) = 0;
    bt_mesh_ext_free(ptr);

    *(volatile mbt_u16_alias *)(data + 76) = 0;
    bt_mesh_timer_free(data + 104);

    flags = *(volatile mbt_u16_alias *)(data + 52);
    *(volatile unsigned char *)(data + 54) = 0;
    *(volatile mbt_u16_alias *)(data + 52) =
        (uint16_t)((flags & 0xfc00u) | 0x00ffu);
    *(volatile unsigned char *)(data + 100) = 0;
    *(volatile mbt_u16_alias *)(data + 28) = 0xffffu;
    *(volatile mbt_u16_alias *)(data + 36) = 0xffffu;

    return 0;
}
