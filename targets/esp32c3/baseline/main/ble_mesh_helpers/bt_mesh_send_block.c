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
extern void bt_mesh_ext_buf_simple_add_le16(void *buf, uint16_t val);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void *));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern uint32_t bt_mesh_ext_ceil(uint32_t f32);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void send_block_start_timeout(void *timer);

extern uint32_t mbt_u32_to_f32(uint32_t v) __asm__("__floatunsisf");
extern uint32_t mbt_i32_to_f32(int32_t v) __asm__("__floatsisf");
extern uint32_t mbt_f32_mul(uint32_t a, uint32_t b) __asm__("__mulsf3");
extern uint32_t mbt_f32_div(uint32_t a, uint32_t b) __asm__("__divsf3");

extern const uint8_t blob_block_start_send_cb[];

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

int bt_mesh_send_block(void *input_ptr)
{
    const uint8_t *in = (const uint8_t *)input_ptr;
    uint8_t storage[64];
    struct mbt_net_buf_simple msg_buf = {
        .data = storage,
        .len = 0u,
        .size = 10u,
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

    uint16_t block_num = *(const uint16_t *)(in + 12);
    if ((uint32_t)block_num >= *(const uint32_t *)(cli + 24)) {
        bt_mesh_lib_log_error("Invalid block number 0x%04x", block_num);
        return -22;
    }

    uint16_t chunk_sz = *(const uint16_t *)(in + 14);
    if (chunk_sz == 0u) {
        bt_mesh_lib_log_error("Invalid chunk size 0x%04x", 0);
        return -22;
    }

    if (is_busy(cli, 2u)) {
        return -16;
    }

    for (uint32_t i = 0u; ; i++) {
        if (i >= *(const uint16_t *)(bt_mesh_ext_config_get() + 36)) {
            bt_mesh_lib_log_warn("No Active BLOB Receivers for sending block");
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

    bt_mesh_ext_client_common_set_opcode(common, 0x8304u);
    bt_mesh_ext_client_common_set_model(common, *(void * const *)in);
    bt_mesh_ext_client_common_set_cb(common, blob_block_start_send_cb);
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
    bt_mesh_lib_log_info("BLOB Block Start, ttl 0x%02x, net_idx 0x%04x, app_idx 0x%04x", ttl, net_idx, app_idx);

    block_num = *(const uint16_t *)(in + 12);
    *(uint16_t *)(cli + 28) = block_num;
    uint8_t blk_sz_log = cli[16];
    uint32_t blk_sz;
    if (blk_sz_log == 32u) {
        blk_sz = *(const uint32_t *)(cli + 12);
    } else {
        blk_sz = 1u << blk_sz_log;
        if ((uint32_t)block_num == *(const uint32_t *)(cli + 24) - 1u) {
            uint32_t rem = *(const uint32_t *)(cli + 12) & (blk_sz - 1u);
            if (rem != 0u) {
                blk_sz = rem;
            }
        }
    }
    *(uint32_t *)(cli + 32) = blk_sz;
    *(uint32_t *)(cli + 44) = *(const uint32_t *)(cli + 20) + ((uint32_t)block_num << (blk_sz_log & 31u));

    uint16_t min_max_chunk_sz = 0xffffu;
    uint16_t max_max_chunk_sz = 8u;
    uint16_t min_max_chunks = 0xffffu;
    uint16_t max_max_chunks = 1u;
    const uint8_t *last_caps = NULL;

    for (uint32_t k = 0u; k < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); k++) {
        const uint8_t *rx = (*(const uint8_t * const * const *)(cli + 60))[k];
        if (rx == NULL) {
            continue;
        }
        uint16_t rx_addr = *(const uint16_t *)rx;
        last_caps = NULL;
        if ((int16_t)rx_addr > 0) {
            for (uint32_t m = 0u; m < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); m++) {
                const uint8_t *caps = *(const uint8_t * const *)(cli + 64) + m * 20u;
                if (*(const uint16_t *)caps == rx_addr) {
                    last_caps = caps;
                    break;
                }
            }
        }
        if (last_caps == NULL) {
            bt_mesh_lib_log_warn("Capabilities of Active BLOB Receiver 0x%04x not retrieved", rx_addr);
        } else {
            uint16_t cap_csz = *(const uint16_t *)(last_caps + 8);
            if (cap_csz < min_max_chunk_sz) {
                min_max_chunk_sz = cap_csz;
            }
            if (cap_csz > max_max_chunk_sz) {
                max_max_chunk_sz = cap_csz;
            }
            uint16_t cap_chunks = *(const uint16_t *)(last_caps + 6);
            if (cap_chunks < min_max_chunks) {
                min_max_chunks = cap_chunks;
            }
            if (cap_chunks > max_max_chunks) {
                max_max_chunks = cap_chunks;
            }
        }
    }

    chunk_sz = *(const uint16_t *)(in + 14);
    if (chunk_sz == 0xffffu) {
        chunk_sz = min_max_chunk_sz;
        if (last_caps == NULL) {
            *(uint16_t *)(cli + 36) = 8u;
            *(uint32_t *)(cli + 40) = bt_mesh_ext_ceil(mbt_f32_mul(mbt_u32_to_f32(*(const uint32_t *)(cli + 32)), 0x3e000000u));
            goto start_block_send;
        }
    } else if (last_caps != NULL && max_max_chunk_sz < chunk_sz) {
        bt_mesh_lib_log_error("Chunk size %d larger than the largest max chunk size is %d", chunk_sz, max_max_chunk_sz);
        bt_mesh_ext_free(common);
        return -22;
    }

    *(uint16_t *)(cli + 36) = chunk_sz;
    uint32_t total_chunks = bt_mesh_ext_ceil(mbt_f32_div(mbt_u32_to_f32(*(const uint32_t *)(cli + 32)),
                                                         mbt_i32_to_f32((int32_t)chunk_sz)));
    *(uint32_t *)(cli + 40) = total_chunks;
    uint16_t lim_chunks = (min_max_chunks >= max_max_chunks) ? min_max_chunks : max_max_chunks;
    if (last_caps != NULL && total_chunks > (uint32_t)lim_chunks) {
        bt_mesh_lib_log_warn("Total chunks %lu larger than the largest max total chunks %d", total_chunks, max_max_chunks);
        if (*(const uint16_t *)(in + 14) != 0xffffu) {
            bt_mesh_lib_log_error("Input chunk size %d is not appropriate", *(const uint16_t *)(in + 14));
            bt_mesh_ext_free(common);
            return -5;
        }
    }

start_block_send:
    bt_mesh_lib_log_info("Block number 0x%04x, current block size %lu, chunk size %d, total chunks %lu", *(const uint16_t *)(cli + 28), *(const uint32_t *)(cli + 32), *(const uint16_t *)(cli + 36), *(const uint32_t *)(cli + 40));

    err = bt_mesh_timer_alloc(cli + 88, send_block_start_timeout);
    if (err != 0) {
        bt_mesh_ext_free(common);
        return err;
    }

    bt_mesh_ext_timer_set_user_data(*(void **)(cli + 88), cli);
    cli[79] |= 0x04u;

    bt_mesh_ext_model_msg_init(&msg_buf, 0x8304u);
    bt_mesh_ext_buf_simple_add_le16(&msg_buf, *(const uint16_t *)(cli + 28));
    bt_mesh_ext_buf_simple_add_le16(&msg_buf, *(const uint16_t *)(cli + 36));

    if (flag != 0u) {
        for (uint32_t j = 0u; j < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); j++) {
            const uint8_t *rx = (*(const uint8_t * const * const *)(cli + 60))[j];
            if (rx == NULL) {
                continue;
            }
            bt_mesh_ext_client_common_set_addr(common, *(const uint16_t *)rx);
            bt_mesh_lib_log_info("Send BLOB Block Start to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
            err = bt_mesh_ext_client_send_msg(common, &msg_buf, 0, 0);
            if (err != 0) {
                bt_mesh_timer_free(cli + 88);
                cli[79] &= (uint8_t)~0x04u;
                bt_mesh_ext_free(common);
                return err;
            }
        }
    } else {
        bt_mesh_lib_log_info("Send BLOB Block Start to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
        err = bt_mesh_ext_client_send_msg(common, &msg_buf, 0, 0);
        if (err != 0) {
            bt_mesh_timer_free(cli + 88);
            cli[79] &= (uint8_t)~0x04u;
            bt_mesh_ext_free(common);
            return err;
        }
    }

    bt_mesh_ext_free(common);
    return err;
}
