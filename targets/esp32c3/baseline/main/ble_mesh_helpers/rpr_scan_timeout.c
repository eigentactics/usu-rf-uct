/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern uint8_t __meshlib_internal_var_rpr_srv_continue_scan_enable;
extern const uint8_t rpr_scan_report_cb[];
extern void *bt_mesh_ext_timer_get_user_data(void *work);
extern uint32_t bt_mesh_ext_timer_get_32(void);
extern void bt_mesh_ext_mutex_lock(void *mutex);
extern void bt_mesh_ext_mutex_unlock(void *mutex);
extern void *bt_mesh_ext_config_get(void);
extern void notify_rpr_scan_stop_event(void *srv);
extern void reset_rpr_scan_state(void *srv);
extern void bt_mesh_ext_timer_submit(void *timer, uint32_t ms);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_mem(struct net_buf_simple *buf, const void *data, uint32_t len);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern void bt_mesh_ext_buf_simple_add_le32(struct net_buf_simple *buf, uint32_t val);
extern void *bt_mesh_ext_calloc(uint32_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_ext_msg_ctx_set_net_idx(void *ctx, uint16_t net_idx);
extern void bt_mesh_ext_msg_ctx_set_app_idx(void *ctx, uint16_t app_idx);
extern void bt_mesh_ext_msg_ctx_set_addr(void *ctx, uint16_t addr);
extern void bt_mesh_ext_msg_ctx_set_send_ttl(void *ctx, uint8_t ttl);
extern void bt_mesh_ext_msg_ctx_set_send_tag(void *ctx, uint8_t tag);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg, const void *cb, void *cb_data);
extern void __assert_func(const char *file, int line, const char *func, const char *expr) __attribute__((noreturn));
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void rpr_scan_timeout(void *work)
{
    uint8_t *srv = (uint8_t *)bt_mesh_ext_timer_get_user_data(work);
    if (!srv) {
        __assert_func("", 1374, "", "");
    }

    uint32_t elapsed = bt_mesh_ext_timer_get_32() - *(uint32_t *)(srv + 20);
    uint8_t state = srv[16];

    if (state == 2) {
        uint8_t *devs = *(uint8_t **)(srv + 48);
        if ((devs[0] & state) != 0) {
            goto stop_scan;
        }
        if ((uint32_t)srv[18] * 1000U < elapsed) {
            goto stop_scan;
        }
    } else if (state == 1) {
        uint8_t cnt = srv[32];
        if (cnt >= srv[17]) {
            if (cnt != 0) {
                uint8_t *devs = *(uint8_t **)(srv + 48);
                uint32_t i = 0;
                while ((devs[i * 24] & 2U) != 0) {
                    i++;
                    if (i == cnt) {
                        goto check_continue;
                    }
                }
                goto check_timeout;
            }
        check_continue:
            if (__meshlib_internal_var_rpr_srv_continue_scan_enable == 0) {
                goto stop_scan;
            }
            if ((uint32_t)srv[18] * 1000U < elapsed) {
                goto continue_scan;
            }
            return;
        }
    check_timeout:
        if ((uint32_t)srv[18] * 1000U < elapsed) {
            if (__meshlib_internal_var_rpr_srv_continue_scan_enable == 0) {
                goto stop_scan;
            }
        continue_scan:
            bt_mesh_ext_mutex_lock(*(void **)(srv + 4));
            srv[19] = ((uint8_t)(srv[64] - 1) < 2) ? 1 : 0;
            *(uint32_t *)(srv + 20) = bt_mesh_ext_timer_get_32();
            srv[32] = 0;
            uint8_t *devs = *(uint8_t **)(srv + 48);
            uint16_t max_items = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32);
            memset(devs, 0, (size_t)max_items * 24U);
            bt_mesh_ext_mutex_unlock(*(void **)(srv + 4));
            return;
        }
    } else {
    stop_scan:
        bt_mesh_lib_log_info("Remote Provisioning Scan complete, state 0x%02x", srv[16]);
        notify_rpr_scan_stop_event(srv);
        reset_rpr_scan_state(srv);
        return;
    }

    uint32_t zero_uuid[4];
    volatile uint32_t *zp = zero_uuid;
    zp[0] = 0;
    zp[1] = 0;
    zp[2] = 0;
    zp[3] = 0;

    for (uint32_t i = 0; ; i++) {
        uint16_t max_items = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32);
        if (i >= max_items) {
            break;
        }
        uint8_t *dev = *(uint8_t **)(srv + 48) + i * 24;
        if (memcmp(dev + 2, zero_uuid, 16) != 0 && (dev[0] & 1U) != 0) {
            bt_mesh_ext_timer_submit(*(void **)(srv + 24), 500);
            return;
        }
    }

    if (srv[19] != 0) {
        bt_mesh_ext_timer_submit(*(void **)(srv + 24), 500);
        return;
    }

    zp[0] = 0;
    zp[1] = 0;
    zp[2] = 0;
    zp[3] = 0;

    uint8_t *found_dev = NULL;
    for (uint32_t i = 0; ; i++) {
        uint16_t max_items = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32);
        if (i >= max_items) {
            bt_mesh_ext_timer_submit(*(void **)(srv + 24), 500);
            return;
        }
        uint8_t *dev = *(uint8_t **)(srv + 48) + i * 24;
        if (memcmp(dev + 2, zero_uuid, 16) != 0 && (dev[0] & 3U) == 0) {
            found_dev = dev;
            break;
        }
    }

    uint8_t msg_data[33];
    struct net_buf_simple msg = {
        .data = msg_data,
        .len = 0,
        .size = 33,
        .__buf = msg_data,
    };
    bt_mesh_ext_model_msg_init(&msg, 0x8055);
    bt_mesh_ext_buf_simple_add_u8(&msg, found_dev[1]);
    bt_mesh_ext_buf_simple_add_mem(&msg, found_dev + 2, 16);
    bt_mesh_ext_buf_simple_add_le16(&msg, *(uint16_t *)(found_dev + 18));
    uint32_t uri = *(uint32_t *)(found_dev + 20);
    if (uri != 0) {
        bt_mesh_ext_buf_simple_add_le32(&msg, uri);
    }

    uint8_t ctx_sz = *((const uint8_t *)bt_mesh_ext_config_get() + 42);
    void *ctx = bt_mesh_ext_calloc(ctx_sz);
    if (!ctx) {
        bt_mesh_lib_log_error("%s, Out of memory", "send_rpr_scan_report");
        bt_mesh_ext_timer_submit(*(void **)(srv + 24), 500);
        return;
    }

    bt_mesh_ext_msg_ctx_set_net_idx(ctx, *(uint16_t *)(srv + 30));
    bt_mesh_ext_msg_ctx_set_app_idx(ctx, 0xfffe);
    bt_mesh_ext_msg_ctx_set_addr(ctx, *(uint16_t *)(srv + 28));
    bt_mesh_ext_msg_ctx_set_send_ttl(ctx, 0xff);
    bt_mesh_ext_msg_ctx_set_send_tag(ctx, 1);

    int err = bt_mesh_ext_model_send(*(void **)srv, ctx, &msg, rpr_scan_report_cb, srv);
    bt_mesh_ext_free(ctx);
    if (err == 0) {
        found_dev[0] |= 1U;
    }
    bt_mesh_ext_timer_submit(*(void **)(srv + 24), 500);
}
