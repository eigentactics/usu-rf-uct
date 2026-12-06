/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct bt_mesh_model;

extern void *bt_mesh_ext_model_get_user_data(struct bt_mesh_model *model);
extern void bt_mesh_lib_log_error(const char *fmt, ...);

/*
 * The disassembly identifies the log string only as .LC0 and does not
 * include its bytes. Supply those exact NUL-terminated bytes under this
 * symbol when linking to reproduce the null-user-data path.
 */

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

int mbt_srv_init(struct bt_mesh_model *model)
{
    unsigned char *data = bt_mesh_ext_model_get_user_data(model);

    if (data == 0) {
        bt_mesh_lib_log_error("No BLOB Transfer Server context provided");
        return -22;
    }

    uint16_t flags = *(volatile alias_u16 *)(data + 52);
    *(volatile alias_u32 *)(data + 0) = (uint32_t)(uintptr_t)model;
    flags = (uint16_t)((flags & 0xfc00u) | 0x00ffu);
    *(volatile unsigned char *)(data + 54) = 0;
    *(volatile alias_u16 *)(data + 52) = flags;
    *(volatile alias_u16 *)(data + 28) = UINT16_MAX;
    *(volatile alias_u16 *)(data + 36) = UINT16_MAX;

    return 0;
}
