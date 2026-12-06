/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *work);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void send_rpr_ext_scan_report(void *model, void *ctx, uint8_t status,
                                     const uint8_t *uuid, uint8_t rssi,
                                     uint16_t oob, void *ext_scan);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_debug(const char *fmt, ...);

void rpr_ext_scan_timeout(void *work)
{
    bt_mesh_lib_log_info("Remote Provisioning Extended Scan timeout");
    uint8_t *ext_scan = (uint8_t *)bt_mesh_ext_timer_get_user_data(work);
    if (!ext_scan) {
        bt_mesh_lib_log_error("No extended scan context provided");
        return;
    }

    uint8_t *srv = *(uint8_t **)ext_scan;
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    bt_mesh_ext_mutex_lock(*(void **)(srv + 8));
    if (ext_scan[5] == 0 || (ext_scan[4] & 1)) {
        bt_mesh_ext_mutex_unlock(*(void **)(srv + 8));
        bt_mesh_lib_log_debug("ExtScnFiltCnt:%d:Cmp:%d", ext_scan[5], ext_scan[4] & 1);
        return;
    }

    ext_scan[4] |= 1;
    uint8_t len = *((const uint8_t *)bt_mesh_ext_config_get() + 42);
    void *ctx = bt_mesh_ext_calloc(len);
    if (!ctx) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_mutex_unlock(*(void **)(srv + 8));
        return;
    }

    bt_mesh_ext_msg_ctx_set_net_idx(ctx, *(uint16_t *)(ext_scan + 170));
    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xfffe);
    bt_mesh_ext_msg_ctx_set_addr(ctx, *(uint16_t *)(ext_scan + 168));
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0xff);
    send_rpr_ext_scan_report(*(void **)srv, ctx, 0, ext_scan + 137, 0, 0, ext_scan);
    bt_mesh_ext_free(ctx);
    bt_mesh_ext_mutex_unlock(*(void **)(srv + 8));
}
