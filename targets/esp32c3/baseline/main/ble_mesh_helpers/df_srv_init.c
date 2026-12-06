/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *df_srv;

extern int bt_mesh_ext_model_in_primary(void *model);
extern void *bt_mesh_ext_model_get_user_data(void *model);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern void bt_mesh_directed_forwarding_init(void);
extern void bt_mesh_ext_model_set_key(void *model, uint16_t index, uint16_t key);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef void *alias_ptr __attribute__((__may_alias__));

int df_srv_init(void *model)
{
    uint8_t *srv;
    const uint32_t *cfg;
    uint16_t min_retry;
    int8_t rssi;

    if (model == 0) {
        bt_mesh_lib_log_error("Invalid Directed Forwarding Server model");
        return -22;
    }
    if (!bt_mesh_ext_model_in_primary(model)) {
        bt_mesh_lib_log_error("Directed Forwarding Server only allowed in primary element");
        return -22;
    }
    srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (srv == 0) {
        bt_mesh_lib_log_error("No Directed Forwarding Server context provided");
        return -22;
    }

    if (srv[4] == 0) {
        srv[4] = 73;
    } else {
        bt_mesh_lib_log_info("InitDirectedNetTransmit:%d", srv[4]);
    }

    if (srv[5] == 0) {
        srv[5] = 74;
    } else {
        bt_mesh_lib_log_info("InitDirectedRelayTransmit:%d", srv[5]);
    }

    if (*(int8_t *)(srv + 6) == 0) {
        *(int8_t *)(srv + 6) = -80;
    } else {
        bt_mesh_lib_log_info("InitDefaultRssiThreshold:%d", *(int8_t *)(srv + 6));
    }

    if (srv[7] == 0) {
        srv[7] = 20;
    } else {
        bt_mesh_lib_log_info("InitRssiMargin:%d", srv[7]);
    }

    if (*(alias_u16 *)(srv + 8) == 0) {
        *(alias_u16 *)(srv + 8) = 20;
    } else {
        bt_mesh_lib_log_info("InitDirectedNodePaths:%d", *(alias_u16 *)(srv + 8));
    }

    if (*(alias_u16 *)(srv + 10) == 0) {
        *(alias_u16 *)(srv + 10) = 20;
    } else {
        bt_mesh_lib_log_info("InitDirectedRelyPaths:%d", *(alias_u16 *)(srv + 10));
    }

    cfg = bt_mesh_ext_config_get();
    if ((cfg[0] & 128U) != 0 && *(alias_u16 *)(srv + 12) == 0) {
        *(alias_u16 *)(srv + 12) = 20;
    } else {
        bt_mesh_lib_log_info("InitDirectedPxyPaths:%d", *(alias_u16 *)(srv + 12));
    }

    cfg = bt_mesh_ext_config_get();
    if ((cfg[0] & 0x4000U) != 0 && *(alias_u16 *)(srv + 12) == 0) {
        *(alias_u16 *)(srv + 14) = 20;
    } else {
        bt_mesh_lib_log_info("InitDirectedFrndPaths:%d", *(alias_u16 *)(srv + 14));
    }

    if (*(alias_u16 *)(srv + 16) == 0) {
        *(alias_u16 *)(srv + 16) = 120;
    } else {
        bt_mesh_lib_log_info("InitDirectedPathMonitorIntv:%d", *(alias_u16 *)(srv + 16));
    }

    if (*(alias_u16 *)(srv + 18) == 0) {
        *(alias_u16 *)(srv + 18) = 300;
    } else {
        bt_mesh_lib_log_info("InitDirectedDiscRetIntv:%d", *(alias_u16 *)(srv + 18));
    }

    srv[20] |= 3U;

    if (srv[21] == 0) {
        srv[21] = 73;
    } else {
        bt_mesh_lib_log_info("InitDirectedCtlNetTmit:%d", srv[21]);
    }

    if (srv[22] == 0) {
        srv[22] = 74;
    } else {
        bt_mesh_lib_log_info("InitDirectedCtlRlyNetTmit:%d", srv[22]);
    }

    rssi = *(int8_t *)(srv + 6);
    if ((uint8_t)(rssi + 90) > 30U) {
        bt_mesh_lib_log_warn("Default rssi threshold should be 10 dB above rx sensitivity (%d dB)", rssi);
    } else {
        bt_mesh_lib_log_info("InitDirectedDefRsiThr:%d", rssi);
    }

    if (srv[7] > 50U) {
        bt_mesh_lib_log_error("Invalid rssi margin 0x%02x", srv[7]);
        return -22;
    }

    if (*(alias_u16 *)(srv + 8) <= 19U || *(alias_u16 *)(srv + 10) <= 19U) {
        bt_mesh_lib_log_error("Invalid directed paths (node %d, relay %d, proxy %d, friend %d)", *(alias_u16 *)(srv + 8), *(alias_u16 *)(srv + 10),
                              *(alias_u16 *)(srv + 12), *(alias_u16 *)(srv + 14));
        return -22;
    }

    cfg = bt_mesh_ext_config_get();
    if ((cfg[0] & 128U) != 0 && *(alias_u16 *)(srv + 12) <= 19U) {
        bt_mesh_lib_log_error("Invalid directed paths (node %d, relay %d, proxy %d, friend %d)", *(alias_u16 *)(srv + 8), *(alias_u16 *)(srv + 10),
                              *(alias_u16 *)(srv + 12), *(alias_u16 *)(srv + 14));
        return -22;
    }

    cfg = bt_mesh_ext_config_get();
    if ((cfg[0] & 0x4000U) != 0 && *(alias_u16 *)(srv + 14) <= 19U) {
        bt_mesh_lib_log_error("Invalid directed paths (node %d, relay %d, proxy %d, friend %d)", *(alias_u16 *)(srv + 8), *(alias_u16 *)(srv + 10),
                              *(alias_u16 *)(srv + 12), *(alias_u16 *)(srv + 14));
        return -22;
    }

    min_retry = (srv[20] & 2U) ? 10U : 2U;
    if (*(alias_u16 *)(srv + 18) < min_retry) {
        bt_mesh_lib_log_warn("Larger Path Discovery Retry Interval required (%ds, %ds)", *(alias_u16 *)(srv + 18), min_retry);
        return -22;
    }

    bt_mesh_directed_forwarding_init();
    bt_mesh_ext_model_set_key(model, 0, 0xFFFEU);
    *(alias_ptr *)srv = model;
    df_srv = srv;
    return 0;
}
