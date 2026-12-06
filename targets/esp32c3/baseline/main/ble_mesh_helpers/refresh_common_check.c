/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_subnet;

extern struct bt_mesh_subnet *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern bool bt_mesh_ext_sub_get_kr_flag(struct bt_mesh_subnet *subnet);
extern const uint8_t *bt_mesh_ext_sub_get_keys_net(
    struct bt_mesh_subnet *subnet, bool kr_flag);
extern uint32_t bt_mesh_ext_net_get_iv_index(void);
extern const char *bt_hex(const void *data, size_t len);
extern void bt_mesh_lib_log_warn(const char *format, ...);

/* Use a non-builtin C name to retain the external memcmp call. */
extern int refresh_common_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

/*
 * The disassembly does not contain the bytes of .LC0 or .LC1.
 * Supply those exact NUL-terminated strings under these names to preserve
 * the warning calls and their effects. The original .LC labels are local
 * to nppi.c.o and cannot be linked from this translation unit.
 */

bool refresh_common_check(const uint8_t *net_key, uint16_t net_idx,
                          uint32_t iv_index)
{
    struct bt_mesh_subnet *subnet = bt_mesh_ext_subnet_get(net_idx);
    if (subnet == NULL)
        return false;

    bool kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
    const uint8_t *current_key = bt_mesh_ext_sub_get_keys_net(subnet, kr_flag);

    if (refresh_common_memcmp(current_key, net_key, 16) != 0) {
        kr_flag = bt_mesh_ext_sub_get_kr_flag(subnet);
        current_key = bt_mesh_ext_sub_get_keys_net(subnet, kr_flag);
        bt_mesh_lib_log_warn("NpiKeyNotComp:%s:%s", bt_hex(current_key, 16), bt_hex(net_key, 16));
        return false;
    }

    if (bt_mesh_ext_net_get_iv_index() == iv_index)
        return true;

    uint32_t current_iv_index = bt_mesh_ext_net_get_iv_index();
    bt_mesh_lib_log_warn("NpiIviNotComp:%ld:%ld", iv_index, current_iv_index);
    return false;
}
