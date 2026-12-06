/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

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
extern void bt_mesh_ext_buf_simple_add_u8(void *buf, uint8_t val);
extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint16_t val);
extern void bt_mesh_ext_buf_simple_add_le32(void *buf, uint32_t val);
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *data, size_t len);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void *));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern uint32_t bt_mesh_ext_ceil(uint32_t f32);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void transfer_blob_start_timeout(void *timer);

extern uint32_t mbt_u32_to_f32(uint32_t v) __asm__("__floatunsisf");
extern uint32_t mbt_i32_to_f32(int32_t v) __asm__("__floatsisf");
extern uint32_t mbt_f32_div(uint32_t a, uint32_t b) __asm__("__divsf3");

extern const uint8_t blob_transfer_start_send_cb[];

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

int bt_mesh_transfer_blob(void *input_ptr)
{
    const uint8_t *in = (const uint8_t *)input_ptr;
    uint8_t storage[64];
    struct mbt_net_buf_simple msg_buf = {
        .data = storage,
        .len = 0u,
        .size = 22u,
        .buf = storage,
    };
    uint8_t flag = 0u;

    if (in == NULL || *(void * const *)in == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    uint8_t num_addrs = in[5];
    const uint16_t *addrs = *(const uint16_t * const *)(in + 8);
    if (num_addrs != 0u) {
        if (addrs == NULL) {
            bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
            return -22;
        }
        if (*(const uint16_t *)(bt_mesh_ext_config_get() + 36) < num_addrs) {
            bt_mesh_lib_log_error("Too large unicast address count %d", num_addrs);
            return -22;
        }
    } else {
        (void)bt_mesh_ext_config_get();
    }

    num_addrs = in[5];
    if (num_addrs != 0u) {
        addrs = *(const uint16_t * const *)(in + 8);
        for (uint32_t i = 0u; i < num_addrs; i++) {
            if ((int16_t)addrs[i] <= 0) {
                bt_mesh_lib_log_error("Invalid unicast address 0x%04x", addrs[i]);
                return -22;
            }
        }
        for (uint32_t i = 0u; i < num_addrs; i++) {
            for (uint32_t j = i + 1u; j < num_addrs; j++) {
                if (addrs[i] == addrs[j]) {
                    bt_mesh_lib_log_error("Same unicast address 0x%04x exist", addrs[i]);
                    return -22;
                }
            }
        }
    }

    if (*(const uint32_t *)(in + 28) == 0u || *(void * const *)(in + 32) == NULL) {
        bt_mesh_lib_log_error("Invalid blob data, size %lu, data %p", *(const uint32_t *)(in + 28), *(void * const *)(in + 32));
        return -22;
    }

    uint8_t mode = in[36];
    if ((uint8_t)(mode - 1u) > 1u) {
        bt_mesh_lib_log_error("Invalid transfer mode %d", mode);
        return -22;
    }

    void *model = *(void * const *)in;
    if (model == NULL || bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    uint8_t *cli = (uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    if (is_busy(cli, 1u)) {
        return -16;
    }

    void *common = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[40]);
    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    bt_mesh_ext_client_common_set_opcode(common, 0x8301u);
    bt_mesh_ext_client_common_set_model(common, *(void * const *)in);
    bt_mesh_ext_client_common_set_cb(common, blob_transfer_start_send_cb);
    bt_mesh_ext_client_common_set_cb_data(common, cli);

    int err = update_blob_client_msg_ctx(cli, common, in[16], *(const uint16_t *)(in + 14),
                                         *(const uint16_t *)(in + 12), &flag);
    if (err != 0) {
        bt_mesh_ext_free(common);
        return err;
    }

    cli[78] = (uint8_t)bt_mesh_ext_client_common_get_send_ttl(common);
    uint32_t ttl = bt_mesh_ext_client_common_get_send_ttl(common);
    uint32_t net_idx = bt_mesh_ext_client_common_get_net_idx(common);
    uint32_t app_idx = bt_mesh_ext_client_common_get_app_idx(common);
    bt_mesh_lib_log_info("BLOB Transfer Start, %s dst, ttl 0x%02x, net_idx 0x%04x, app_idx 0x%04x", flag != 0u ? "unicast" : "multicast", ttl, net_idx, app_idx);

    for (uint32_t i = 0u; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        uint8_t *rx = *(uint8_t **)(cli + 56) + i * 44u;
        if (rx != NULL) {
            bt_mesh_ext_free(*(void **)(rx + 8));
            bt_mesh_ext_free(*(void **)(rx + 16));
            memset(rx, 0, 44u);
        }
    }

    memset(*(void **)(cli + 60), 0, (size_t)*(const uint16_t *)(bt_mesh_ext_config_get() + 36) * 4u);

    num_addrs = in[5];
    if (num_addrs != 0u) {
        uint8_t *base = *(uint8_t **)(cli + 56);
        addrs = *(const uint16_t * const *)(in + 8);
        for (uint32_t i = 0u; i < num_addrs; i++) {
            uint8_t *rx = base + i * 44u;
            if (rx != NULL) {
                rx[2] = 6u;
                rx[3] &= 0xf0u;
                *(uint16_t *)rx = addrs[i];
                *(void **)(rx + 8) = NULL;
                *(uint16_t *)(rx + 4) = 0u;
                *(void **)(rx + 16) = NULL;
                *(uint16_t *)(rx + 12) = 0u;
            }
        }
        uint8_t **act = *(uint8_t ***)(cli + 60);
        for (uint32_t i = 0u; i < num_addrs; i++) {
            act[i] = *(uint8_t **)(cli + 56) + i * 44u;
        }
    }

    *(uint32_t *)(cli + 20) = *(const uint32_t *)(in + 32);
    *(uint32_t *)(cli + 68) = *(const uint32_t *)(in + 12);
    *(uint32_t *)(cli + 12) = *(const uint32_t *)(in + 28);
    cli[52] = in[16];
    for (uint32_t k = 0u; k < 8u; k++) {
        cli[4u + k] = in[17u + k];
    }
    cli[53] = (uint8_t)((cli[53] & 0xfcu) | (in[36] & 3u));
    *(uint16_t *)(cli + 72) = *(const uint16_t *)(in + 38);

    uint8_t blk_sz_log;
    uint16_t mtu;
    uint32_t blk_count;
    num_addrs = in[5];
    if (num_addrs == 0u) {
    fallback_caps:
        blk_sz_log = 6u;
        cli[16] = 6u;
        mtu = 20u;
        blk_count = bt_mesh_ext_ceil(mbt_f32_div(mbt_u32_to_f32(*(const uint32_t *)(cli + 12)), 0x42800000u));
    } else {
        uint8_t max_min_log = 6u;
        uint8_t min_max_log = 32u;
        uint8_t cnt_min = 0u;
        uint8_t cnt_max = 0u;
        uint16_t min_mtu = 0xffffu;
        const uint8_t *last_caps = NULL;

        for (uint32_t i = 0u; i < num_addrs; i++) {
            uint16_t target_addr = (*(const uint16_t * const *)(in + 8))[i];
            last_caps = NULL;
            if ((int16_t)target_addr > 0) {
                for (uint32_t m = 0u; m < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); m++) {
                    const uint8_t *caps = *(const uint8_t * const *)(cli + 64) + m * 20u;
                    if (*(const uint16_t *)caps == target_addr) {
                        last_caps = caps;
                        break;
                    }
                }
            }
            if (last_caps == NULL) {
                bt_mesh_lib_log_warn("Capabilities of 0x%04x not retrieved", target_addr);
            } else {
                if (last_caps[4] > max_min_log) {
                    max_min_log = last_caps[4];
                    cnt_min = (uint8_t)(cnt_min + 1u);
                }
                if (last_caps[5] < min_max_log) {
                    cnt_max = (uint8_t)(cnt_max + 1u);
                    min_max_log = last_caps[5];
                }
                if (*(const uint16_t *)(last_caps + 16) < min_mtu) {
                    min_mtu = *(const uint16_t *)(last_caps + 16);
                }
            }
        }

        if (last_caps == NULL) {
            goto fallback_caps;
        }
        if (cnt_min < cnt_max) {
            min_max_log = max_min_log;
        }
        blk_sz_log = min_max_log;
        cli[16] = blk_sz_log;
        mtu = min_mtu;
        if (blk_sz_log == 32u) {
            blk_count = 1u;
        } else {
            uint32_t f_div = mbt_i32_to_f32((int32_t)(1u << blk_sz_log));
            blk_count = bt_mesh_ext_ceil(mbt_f32_div(mbt_u32_to_f32(*(const uint32_t *)(cli + 12)), f_div));
        }
    }

    *(uint32_t *)(cli + 24) = blk_count;
    *(uint16_t *)(cli + 76) = mtu;
    bt_mesh_lib_log_info("BLOB size %lu, block size log %d, total blocks %lu, client mtu size %d", *(const uint32_t *)(cli + 12), blk_sz_log, blk_count, mtu);

    err = bt_mesh_timer_alloc(cli + 84, transfer_blob_start_timeout);
    if (err != 0) {
        bt_mesh_ext_free(common);
        return err;
    }

    bt_mesh_ext_timer_set_user_data(*(void **)(cli + 84), cli);
    cli[79] |= 0x02u;

    bt_mesh_ext_model_msg_init(&msg_buf, 0x8301u);
    bt_mesh_ext_buf_simple_add_u8(&msg_buf, (uint8_t)((*(const uint32_t *)(cli + 52) >> 2) & 0xc0u));
    bt_mesh_ext_buf_simple_add_mem(&msg_buf, cli + 4, 8u);
    bt_mesh_ext_buf_simple_add_le32(&msg_buf, *(const uint32_t *)(cli + 12));
    bt_mesh_ext_buf_simple_add_u8(&msg_buf, cli[16]);
    bt_mesh_ext_buf_simple_add_le16(&msg_buf, *(const uint16_t *)(cli + 76));

    if (flag != 0u) {
        for (uint32_t i = 0u; i < in[5]; i++) {
            addrs = *(const uint16_t * const *)(in + 8);
            bt_mesh_ext_client_common_set_addr(common, addrs[i]);
            bt_mesh_lib_log_info("Send BLOB Transfer Start to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
            err = bt_mesh_ext_client_send_msg(common, &msg_buf, 0, 0);
            if (err != 0) {
                bt_mesh_timer_free(cli + 84);
                cli[79] &= (uint8_t)~0x02u;
                bt_mesh_ext_free(common);
                return err;
            }
        }
    } else {
        bt_mesh_lib_log_info("Send BLOB Transfer Start to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
        err = bt_mesh_ext_client_send_msg(common, &msg_buf, 0, 0);
        if (err != 0) {
            bt_mesh_timer_free(cli + 84);
            cli[79] &= (uint8_t)~0x02u;
            bt_mesh_ext_free(common);
            return err;
        }
    }

    bt_mesh_ext_free(common);
    return err;
}
