/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint32_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_ext_model_msg_init(void *msg, uint32_t opcode);
extern void *bt_mesh_ext_subnet_get(uint32_t net_idx);
extern void bt_mesh_ext_buf_simple_add_u8(void *msg, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_le16(void *msg, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_mem(void *msg, const void *mem, uint32_t len);
extern void **bt_mesh_ext_funcs_get(void);
extern const uint32_t *bt_mesh_ext_config_get(void);
extern uint32_t bt_mesh_ext_gatt_proxy_get(void);
extern uint32_t bt_mesh_ext_friend_get(void);
extern void bt_mesh_directed_proxy_server_directed_proxy_caps_send(void *sub, uint32_t flag);
extern uint32_t bt_mesh_uar_range_start(const void *uar);
extern uint32_t bt_mesh_uar_range_end(const void *uar);
extern int bt_mesh_directed_proxy_server_update_dep_node(void *sub, uint32_t a1, uint32_t a2);
extern void bt_mesh_friend_update_dep_node(void *sub, uint32_t flag);
extern void bt_mesh_remove_forwarding_table_entry(void *sub, uint32_t addr);
extern void bt_mesh_remove_discovery_table_entry(void *sub);
extern int bt_mesh_ext_model_send(void *model, void *ctx, void *msg, void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

void directed_control_set(void *model, void *ctx, void *buf)
{
    uint8_t msg_data[14];
    struct net_buf_simple msg = { msg_data, 0, 14, msg_data };
    uint8_t tmp_uar[4];
    uint32_t net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    void *sub;
    uint32_t s7, s8, s3, s4, s9;
    uint32_t err_proxy;
    uint32_t old_df;

    if (net_idx >= 0x1000U) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return;
    }

    bt_mesh_ext_model_msg_init(&msg, 0x807d);
    sub = bt_mesh_ext_subnet_get(net_idx);
    if (sub == 0) {
        uint16_t len = *(const alias_u16 *)((const uint8_t *)buf + 4);
        uint16_t n = (len <= 5U) ? len : 5U;
        bt_mesh_ext_buf_simple_add_u8(&msg, 4);
        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
        bt_mesh_ext_buf_simple_add_mem(&msg, *(void * const *)buf, n);
        if (bt_mesh_ext_model_send(model, ctx, &msg, 0, 0) != 0) {
            bt_mesh_lib_log_error("Failed to send Directed Control Status");
        }
        return;
    }

    s7 = bt_mesh_ext_buf_simple_pull_u8(buf);
    s8 = bt_mesh_ext_buf_simple_pull_u8(buf);
    s3 = bt_mesh_ext_buf_simple_pull_u8(buf);
    s4 = bt_mesh_ext_buf_simple_pull_u8(buf);
    s9 = bt_mesh_ext_buf_simple_pull_u8(buf);

    if ((uint8_t)(s3 - 1U) <= 253U) {
        uint32_t is_one = (s3 == 1U);
        if (s4 != 0U && is_one) {
            if (s4 != 1U) {
                bt_mesh_lib_log_error("Invalid Directed Proxy Use Directed Default 0x%02x", s4);
                return;
            }
            if (s7 == 0U) {
                bt_mesh_lib_log_error("Invalid Directed Control state (0x%02x, 0x%02x, 0x%02x, 0x%02x)", 0, s8, s3, s9);
                return;
            }
            goto apply;
        }
        err_proxy = is_one;
    } else {
        if (s4 != 255U) {
            bt_mesh_lib_log_error("Invalid Directed Proxy Use Directed Default 0x%02x", s4);
            return;
        }
        err_proxy = 0U;
    }

    if (s7 == 0U && (err_proxy || s8 == 1U || s9 == 1U)) {
        bt_mesh_lib_log_error("Invalid Directed Control state (0x%02x, 0x%02x, 0x%02x, 0x%02x)", 0, s8, s3, s9);
        return;
    }

apply:
    old_df = ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[360 / 4])(sub);
    bt_mesh_lib_log_info("PreDFState:%d", old_df);
    ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[364 / 4])(sub, s7);
    ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[372 / 4])(sub, s8);

    if ((bt_mesh_ext_config_get()[0] & 128U) != 0U) {
        uint32_t cur_proxy = ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[376 / 4])(sub);
        if (cur_proxy != 2U && s3 != 255U) {
            uint32_t old_proxy = ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[376 / 4])(sub);
            uint32_t fn120 = ((uint32_t (*)(void))bt_mesh_ext_funcs_get()[120 / 4])();
            bt_mesh_lib_log_info("PreDPxyState:%d:CliType:%d", old_proxy, fn120);

            if (bt_mesh_ext_gatt_proxy_get() == 1U) {
                ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[380 / 4])(sub, s3);
                if (((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[376 / 4])(sub) == 1U) {
                    ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[388 / 4])(sub, s4);
                } else {
                    ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[388 / 4])(sub, 2U);
                }
            }

            if (s3 == 0U && old_proxy == 1U) {
                volatile uint8_t *uar;
                uint32_t uar_start, uar_end;
                if ((fn120 & 3U) != 0U) {
                    ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[404 / 4])(sub, 0U);
                }
                uar = (volatile uint8_t *)((void *(*)(void *))bt_mesh_ext_funcs_get()[408 / 4])(sub);
                tmp_uar[0] = uar[0];
                tmp_uar[1] = uar[1];
                tmp_uar[2] = uar[2];
                tmp_uar[3] = uar[3];
                bt_mesh_directed_proxy_server_directed_proxy_caps_send(sub, 1U);
                uar = (volatile uint8_t *)((void *(*)(void *))bt_mesh_ext_funcs_get()[408 / 4])(sub);
                uar[0] = tmp_uar[0];
                uar[1] = tmp_uar[1];
                uar[2] = tmp_uar[2];
                uar[3] = tmp_uar[3];
                uar_start = bt_mesh_uar_range_start(tmp_uar);
                uar_end = bt_mesh_uar_range_end(tmp_uar);
                bt_mesh_lib_log_info("RecvPxyCliUar:%04x:%04x", uar_start, uar_end);
                if (bt_mesh_directed_proxy_server_update_dep_node(sub, 0, 0) != 0) {
                    bt_mesh_lib_log_error("Directed proxy disabled, failed to update dependent node");
                }
                uar = (volatile uint8_t *)((void *(*)(void *))bt_mesh_ext_funcs_get()[408 / 4])(sub);
                uar[0] = 0;
                uar[1] = 0;
                uar[2] = 0;
                uar[3] = 0;
                bt_mesh_lib_log_info("ClrPxyCliUar");
            } else if (s3 == 1U && old_proxy == 0U) {
                bt_mesh_directed_proxy_server_directed_proxy_caps_send(sub, 0U);
            }
        }
    }

    if ((bt_mesh_ext_config_get()[0] & 0x4000U) != 0U) {
        uint32_t cur_friend = ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[392 / 4])(sub);
        bt_mesh_lib_log_info("CurDfFrndState:%d", cur_friend);
        if (cur_friend != 2U && s9 != 255U) {
            if (cur_friend == 1U && s9 != 1U) {
                bt_mesh_friend_update_dep_node(sub, 0U);
            }
            if (bt_mesh_ext_friend_get() == 1U) {
                ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[396 / 4])(sub, s9);
            }
        }
    }

    if (old_df == 1U) {
        if (((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[360 / 4])(sub) == 0U) {
            bt_mesh_remove_forwarding_table_entry(sub, 0U);
            bt_mesh_remove_discovery_table_entry(sub);
            ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[380 / 4])(sub, 0U);
            ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[396 / 4])(sub, 0U);
            ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[372 / 4])(sub, 0U);
            ((void (*)(void *, uint32_t))bt_mesh_ext_funcs_get()[388 / 4])(sub, 2U);
        }
    }

    bt_mesh_ext_buf_simple_add_u8(&msg, 0);
    bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
    bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[360 / 4])(sub));
    bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[368 / 4])(sub));
    bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[376 / 4])(sub));
    bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[384 / 4])(sub));
    bt_mesh_ext_buf_simple_add_u8(&msg, ((uint32_t (*)(void *))bt_mesh_ext_funcs_get()[392 / 4])(sub));

    if (bt_mesh_ext_model_send(model, ctx, &msg, 0, 0) != 0) {
        bt_mesh_lib_log_error("Failed to send Directed Control Status");
    }
}
