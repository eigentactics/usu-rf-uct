/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *__buf;
};

extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void bt_mesh_ext_model_msg_init(struct net_buf_simple *msg, uint32_t opcode);
extern void *bt_mesh_ext_subnet_get(uint16_t net_idx);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_timer_cancel(void *timer);
extern void bt_mesh_ext_buf_simple_add_u8(struct net_buf_simple *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(struct net_buf_simple *buf, uint16_t val);
extern int bt_mesh_ext_model_send(void *model, void *ctx, struct net_buf_simple *msg,
                                  const void *cb, void *cb_data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

static void *load_ptr(const uint8_t *p)
{
    void *v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static int16_t load_s16(const uint8_t *p)
{
    int16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static void cancel_echo_timers(void *sub, bool cancel_unicast, bool cancel_mcast)
{
    uint8_t **(*fn540)(void *);
    uint8_t *entry;

    memcpy(&fn540, bt_mesh_ext_funcs_get() + 540, sizeof(fn540));
    entry = *fn540(sub);
    while (entry != NULL) {
        int16_t dst = load_s16(entry + 36);
        if ((cancel_unicast && dst > 0) || (cancel_mcast && dst <= 0)) {
            bt_mesh_timer_cancel(load_ptr(entry + 60));
            bt_mesh_lib_log_debug("CancelFwDstEchoTimr:%04x", load_u16(entry + 36));
        }
        entry = (uint8_t *)load_ptr(entry);
    }
}

void path_echo_interval_act(void *model, void *ctx, void *buf, uint32_t op)
{
    uint8_t msg_buf[11];
    struct net_buf_simple msg = {
        .data = msg_buf,
        .len = 0,
        .size = sizeof(msg_buf),
        .__buf = msg_buf,
    };
    uint16_t net_idx = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint8_t unicast_int = 0;
    uint8_t mcast_int = 0;
    void *sub;

    if (net_idx >= 0x1000U) {
        bt_mesh_lib_log_error("Invalid NetKeyIndex 0x%04x", net_idx);
        return;
    }

    if (op == 0x8097U) {
        unicast_int = bt_mesh_ext_buf_simple_pull_u8(buf);
        mcast_int = bt_mesh_ext_buf_simple_pull_u8(buf);

        if ((uint8_t)(unicast_int - 100U) <= 154U ||
            (uint8_t)(mcast_int - 100U) <= 154U) {
            bt_mesh_lib_log_error("Prohibited echo interval value");
            return;
        }
        if ((uint8_t)(unicast_int & mcast_int) == 0xffU) {
            bt_mesh_lib_log_error("No echo interval change");
            return;
        }

        sub = bt_mesh_ext_subnet_get(net_idx);
        if (sub == NULL) {
            bt_mesh_ext_model_msg_init(&msg, 0x8098U);
            bt_mesh_ext_buf_simple_add_u8(&msg, 4U);
            bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
            bt_mesh_ext_buf_simple_add_u8(&msg, unicast_int);
            bt_mesh_ext_buf_simple_add_u8(&msg, mcast_int);
            goto send_msg;
        }

        if (unicast_int == 0U || mcast_int == 0U) {
            cancel_echo_timers(sub, unicast_int == 0U, mcast_int == 0U);
        }

        bt_mesh_ext_model_msg_init(&msg, 0x8098U);
        if (unicast_int != 0xffU) {
            void (*fn556)(void *, uint8_t);
            memcpy(&fn556, bt_mesh_ext_funcs_get() + 556, sizeof(fn556));
            fn556(sub, unicast_int);
        }
        if (mcast_int != 0xffU) {
            void (*fn564)(void *, uint8_t);
            memcpy(&fn564, bt_mesh_ext_funcs_get() + 564, sizeof(fn564));
            fn564(sub, mcast_int);
        }
    } else {
        sub = bt_mesh_ext_subnet_get(net_idx);
        if (sub == NULL) {
            bt_mesh_ext_model_msg_init(&msg, 0x8098U);
            bt_mesh_ext_buf_simple_add_u8(&msg, 4U);
            bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);
            bt_mesh_ext_buf_simple_add_u8(&msg, 0U);
            bt_mesh_ext_buf_simple_add_u8(&msg, 0U);
            goto send_msg;
        }
        cancel_echo_timers(sub, true, true);
        bt_mesh_ext_model_msg_init(&msg, 0x8098U);
    }

    {
        uint8_t (*fn552)(void *);
        uint8_t (*fn560)(void *);

        bt_mesh_ext_buf_simple_add_u8(&msg, 0U);
        bt_mesh_ext_buf_simple_add_le16(&msg, net_idx);

        memcpy(&fn552, bt_mesh_ext_funcs_get() + 552, sizeof(fn552));
        bt_mesh_ext_buf_simple_add_u8(&msg, fn552(sub));

        memcpy(&fn560, bt_mesh_ext_funcs_get() + 560, sizeof(fn560));
        bt_mesh_ext_buf_simple_add_u8(&msg, fn560(sub));
    }

send_msg:
    if (bt_mesh_ext_model_send(model, ctx, &msg, NULL, NULL) != 0) {
        bt_mesh_lib_log_error("Failed to send Path Echo Interval Status");
    }
}
