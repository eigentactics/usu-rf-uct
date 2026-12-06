/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern bool is_busy(void *cli, uint32_t proc);
extern void bt_mesh_ext_client_common_set_opcode(void *common, uint32_t opcode);
extern void bt_mesh_ext_client_common_set_model(void *common, void *model);
extern void bt_mesh_ext_client_common_set_cb(void *common, const void *cb);
extern void bt_mesh_ext_client_common_set_cb_data(void *common, void *data);
extern void bt_mesh_ext_client_common_set_send_ttl(void *common, uint32_t ttl);
extern void bt_mesh_ext_client_common_set_app_idx(void *common, uint32_t app_idx);
extern uint32_t bt_mesh_ext_client_common_get_app_idx(void *common);
extern void *bt_mesh_ext_app_key_get(uint32_t app_idx);
extern uint32_t bt_mesh_ext_app_key_get_net_idx(void *app_key);
extern void bt_mesh_ext_client_common_set_net_idx(void *common, uint32_t net_idx);
extern void bt_mesh_ext_client_common_set_addr(void *common, uint32_t addr);
extern uint16_t bt_mesh_ext_client_common_get_addr(void *common);
extern uint32_t bt_mesh_ext_client_common_get_send_ttl(void *common);
extern uint32_t bt_mesh_ext_client_common_get_net_idx(void *common);
extern int bt_mesh_ext_client_send_msg(void *common, void *buf, int a2, int a3);
extern void bt_mesh_ext_model_msg_init(void *buf, uint32_t opcode);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void *));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void determine_block_status_timeout(void *timer);

extern const uint8_t blob_block_get_send_cb[];

struct mbt_net_buf_simple {
    uint8_t *data;
    uint16_t len;
    uint16_t size;
    uint8_t *buf;
};

static int update_blob_client_msg_ctx(const uint8_t *cli, void *common, uint8_t send_ttl,
                                      uint16_t app_idx, uint16_t addr, uint8_t *flag)
{
    if (((uint32_t)send_ttl ^ 128u) < 127u || (uint32_t)send_ttl == 1u) {
        bt_mesh_lib_log_error("Invalid Transfer TTL 0x%02x", send_ttl);
        return -22;
    }
    if ((uint16_t)(app_idx - 0x1000u) <= 0xeffeu) {
        bt_mesh_lib_log_error("Invalid AppKeyIndex 0x%04x", app_idx);
        return -22;
    }
    if ((int16_t)addr > 0) {
        bt_mesh_lib_log_error("Invalid multicast address 0x%04x", addr);
        return -22;
    }

    if ((cli[74] & 0x01u) != 0u) {
        bt_mesh_ext_client_common_set_send_ttl(common, cli[52]);
    } else {
        bt_mesh_ext_client_common_set_send_ttl(common, send_ttl);
    }

    if ((cli[74] & 0x02u) != 0u) {
        bt_mesh_ext_client_common_set_app_idx(common, *(const uint16_t *)(cli + 70));
    } else {
        if (app_idx == 0xffffu) {
            bt_mesh_lib_log_error("Input unused AppKeyIndex 0x%04x", app_idx);
            return -22;
        }
        bt_mesh_ext_client_common_set_app_idx(common, app_idx);
    }

    void *app_key = bt_mesh_ext_app_key_get(bt_mesh_ext_client_common_get_app_idx(common));
    if (app_key == NULL) {
        bt_mesh_lib_log_error("AppKey 0x%04x not exists", bt_mesh_ext_client_common_get_app_idx(common));
        return -19;
    }

    bt_mesh_ext_client_common_set_net_idx(common, bt_mesh_ext_app_key_get_net_idx(app_key));

    if ((cli[74] & 0x04u) != 0u) {
        bt_mesh_ext_client_common_set_addr(common, *(const uint16_t *)(cli + 68));
    } else if (addr != 0u) {
        bt_mesh_ext_client_common_set_addr(common, addr);
    } else {
        *flag = 1u;
    }

    return 0;
}

int bt_mesh_determine_block_status(void *input_ptr)
{
    const uint8_t *in = (const uint8_t *)input_ptr;
    uint8_t storage[32];
    struct mbt_net_buf_simple msg_buf = {
        .data = storage,
        .len = 0u,
        .size = 6u,
        .buf = storage,
    };
    uint8_t flag = 0u;

    if (in == NULL || *(void * const *)in == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    void *model = *(void * const *)in;
    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    uint8_t *cli = (uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    if (is_busy(cli, 4u)) {
        return -16;
    }

    for (uint32_t i = 0u; ; i++) {
        if (i >= *(const uint16_t *)(bt_mesh_ext_config_get() + 36)) {
            bt_mesh_lib_log_warn("No Active BLOB Receivers for determining block status");
            return -19;
        }
        if ((*(void * const * const *)(cli + 60))[i] != NULL) {
            break;
        }
    }

    void *common = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[40]);
    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_client_common_set_opcode(common, 0x8305u);
    bt_mesh_ext_client_common_set_model(common, *(void * const *)in);
    bt_mesh_ext_client_common_set_cb(common, blob_block_get_send_cb);
    bt_mesh_ext_client_common_set_cb_data(common, cli);

    int err = update_blob_client_msg_ctx(cli, common, in[10], *(const uint16_t *)(in + 8),
                                         *(const uint16_t *)(in + 6), &flag);
    if (err != 0) {
        bt_mesh_ext_free(common);
        return err;
    }

    cli[78] = (uint8_t)bt_mesh_ext_client_common_get_send_ttl(common);
    uint32_t ttl = bt_mesh_ext_client_common_get_send_ttl(common);
    uint32_t net_idx = bt_mesh_ext_client_common_get_net_idx(common);
    uint32_t app_idx = bt_mesh_ext_client_common_get_app_idx(common);
    bt_mesh_lib_log_info("BLOB Block Get, ttl 0x%02x, net_idx 0x%04x, app_idx 0x%04x", ttl, net_idx, app_idx);

    err = bt_mesh_timer_alloc(cli + 108, determine_block_status_timeout);
    if (err != 0) {
        bt_mesh_ext_free(common);
        return err;
    }

    bt_mesh_ext_timer_set_user_data(*(void **)(cli + 108), cli);
    cli[79] |= 0x10u;

    bt_mesh_ext_model_msg_init(&msg_buf, 0x8305u);

    if (flag != 0u) {
        for (uint32_t j = 0u; j < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); j++) {
            const uint8_t *rx = (*(const uint8_t * const * const *)(cli + 60))[j];
            if (rx == NULL) {
                continue;
            }
            bt_mesh_ext_client_common_set_addr(common, *(const uint16_t *)rx);
            bt_mesh_lib_log_info("Send BLOB Block Get to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
            err = bt_mesh_ext_client_send_msg(common, &msg_buf, 0, 0);
            if (err != 0) {
                bt_mesh_timer_free(cli + 108);
                cli[79] &= (uint8_t)~0x10u;
                bt_mesh_ext_free(common);
                return err;
            }
        }
    } else {
        bt_mesh_lib_log_info("Send BLOB Block Get to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
        err = bt_mesh_ext_client_send_msg(common, &msg_buf, 0, 0);
        if (err != 0) {
            bt_mesh_timer_free(cli + 108);
            cli[79] &= (uint8_t)~0x10u;
            bt_mesh_ext_free(common);
            return err;
        }
    }

    bt_mesh_ext_free(common);
    return err;
}
