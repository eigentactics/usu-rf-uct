/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 ILP32: the return type represents the a0 value left by the
 * final call, including on the invalid-length path.
 *
 * The listing does not include the contents of .LC6 or .LC7.
 * The link must make the original format strings available under
 * those names, exposing the local symbols if necessary.
 */

extern uint32_t bt_mesh_lib_log_error(const char *format, ...);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern const void *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_private_gatt_proxy_state_get(void);
extern uint32_t send_on_demand_private_proxy_status(void *model, void *ctx,
                                                   uint32_t value);
extern void *odp_srv;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t on_demand_private_proxy_set(void *model, void *ctx, void *buf)
{
    const uint16_t len =
        *(const alias_u16 *)((const unsigned char *)buf + 4);

    if (len != 1u)
        return bt_mesh_lib_log_error("Invalid On-Demand Private Proxy Set (len %d)", (unsigned int)len);

    const uint8_t value = bt_mesh_ext_buf_simple_pull_u8(buf);
    const unsigned char *config = bt_mesh_ext_config_get();
    const uint32_t flags = *(const alias_u32 *)(config + 4);

    if ((flags & 4u) == 0u || bt_mesh_private_gatt_proxy_state_get() == 2u)
        return send_on_demand_private_proxy_status(model, ctx, 0u);

    ((unsigned char *)odp_srv)[4] = value;
    bt_mesh_lib_log_info("On-Demand Private Proxy, duration %ds", (unsigned int)value);
    return send_on_demand_private_proxy_status(model, ctx, value);
}
