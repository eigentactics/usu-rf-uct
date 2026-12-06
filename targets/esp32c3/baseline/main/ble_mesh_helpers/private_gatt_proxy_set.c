/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * This listing does not contain the format-string bytes. The link must
 * provide the original .LC6 through .LC9 objects under these assembler
 * names. If those labels were stripped or are local to the archive member,
 * recover the objects from that member and expose them before linking.
 * prb_srv and send_private_gatt_proxy_status must also be link-visible.
 */


extern unsigned char *prb_srv;

extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint32_t bt_mesh_ext_gatt_proxy_get(void);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);

extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern int send_private_gatt_proxy_status(void *model, void *ctx);

/* Model the RV32 call site: a0 still holds the table address at jalr. */
typedef void (*proxy_hook_t)(const void *table);

_Static_assert(sizeof(proxy_hook_t) == 4, "Requires RV32 function pointers");

int private_gatt_proxy_set(void *model, void *ctx, void *buf)
{
    unsigned int requested = bt_mesh_ext_buf_simple_pull_u8(buf);

    if (requested > 1)
        return bt_mesh_lib_log_error("Invalid private_gatt_proxy 0x%02x", requested);

    if (prb_srv[6] == 2) {
        bt_mesh_lib_log_warn("Private GATT Proxy is not support, the value can't be set");
        return send_private_gatt_proxy_status(model, ctx);
    }

    uint32_t gatt_proxy = bt_mesh_ext_gatt_proxy_get();
    if (gatt_proxy == 1 && requested == 1) {
        bt_mesh_lib_log_warn("Can not change, binding with the GATT Proxy state");
        return send_private_gatt_proxy_status(model, ctx);
    }

    unsigned int previous = prb_srv[6];
    if (previous != requested) {
        bt_mesh_lib_log_info("Private GATT Proxy 0x%02x -> 0x%02x", previous, requested, requested & 1u);
        prb_srv[6] = (unsigned char)requested;

        uint32_t config;
        memcpy(&config, bt_mesh_ext_config_get(), sizeof config);
        if ((config & UINT32_C(0x80)) != 0) {
            const unsigned char *table = bt_mesh_ext_funcs_get();
            proxy_hook_t hook;
            memcpy(&hook, table + (requested ? 144 : 132), sizeof hook);
            hook(table);
        }
    }

    return send_private_gatt_proxy_status(model, ctx);
}
