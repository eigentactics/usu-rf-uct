/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

struct bt_mesh_path_discovery_timing_ctl_set {
    uint16_t path_monitor_interval;
    uint16_t path_disc_retry_interval;
    uint8_t path_disc_interval:1,
            lane_disc_guard_interval:1;
};

_Static_assert(offsetof(struct bt_mesh_path_discovery_timing_ctl_set, path_monitor_interval) == 0 &&
               offsetof(struct bt_mesh_path_discovery_timing_ctl_set, path_disc_retry_interval) == 2,
               "RV32 bt_mesh_path_discovery_timing_ctl_set layout");

struct k_work;

extern uint32_t bt_mesh_ext_client_common_get_opcode(const void *common);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern uint8_t *bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern int bt_mesh_ext_client_send_msg(void *common, struct net_buf_simple *msg,
                                       bool need_ack, void (*cb)(struct k_work *));
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void w60_df_cli_timeout_handler(struct k_work *work);

int bt_mesh_path_discovery_timing_ctl_set(void *common, const struct bt_mesh_path_discovery_timing_ctl_set *set)
{
    if (common == NULL || set == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    _Alignas(4) uint8_t storage[11];
    struct net_buf_simple msg = {
        .data = storage,
        .len = 0,
        .size = sizeof(storage),
        .__buf = storage,
    };

    uint32_t opcode = bt_mesh_ext_client_common_get_opcode(common);
    bt_mesh_ext_model_msg_init(&msg, opcode);
    bt_mesh_ext_buf_simple_add_le16(&msg, set->path_monitor_interval);
    bt_mesh_ext_buf_simple_add_le16(&msg, set->path_disc_retry_interval);
    uint8_t val = (uint8_t)(((uint8_t)set->lane_disc_guard_interval << 1) |
                            set->path_disc_interval);
    bt_mesh_ext_buf_simple_add_u8(&msg, val);

    return bt_mesh_ext_client_send_msg(common, &msg, true, w60_df_cli_timeout_handler);
}
