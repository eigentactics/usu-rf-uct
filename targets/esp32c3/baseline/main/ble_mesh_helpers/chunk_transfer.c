/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void *bt_mesh_ext_alloc_buf(size_t size);
extern void bt_mesh_ext_free_buf(void *buf);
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
extern void bt_mesh_ext_buf_simple_add_mem(void *buf, const void *data, size_t len);
extern int bt_mesh_timer_alloc(void *timer, void (*cb)(void *));
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_timer_set_user_data(void *timer, void *data);
extern uint32_t is_not_received(void *map, uint32_t idx);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void send_data_timeout(void *timer);

extern const uint8_t chunk_transfer_send_cb[];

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

int chunk_transfer(void *cli_ptr)
{
    uint8_t *cli = (uint8_t *)cli_ptr;
    uint8_t flag = 0u;

    void *common = bt_mesh_ext_calloc(bt_mesh_ext_config_get()[40]);
    if (common == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        return -12;
    }

    uint16_t *addrs = (uint16_t *)bt_mesh_ext_calloc((size_t)*(const uint16_t *)(bt_mesh_ext_config_get() + 36) * 2u);
    if (addrs == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(common);
        return -12;
    }

    bt_mesh_ext_client_common_set_opcode(common, 102u);
    bt_mesh_ext_client_common_set_model(common, *(void **)cli);
    bt_mesh_ext_client_common_set_cb(common, chunk_transfer_send_cb);
    bt_mesh_ext_client_common_set_cb_data(common, cli);

    int err = update_blob_client_msg_ctx(cli, common, cli[100], *(const uint16_t *)(cli + 98),
                                         *(const uint16_t *)(cli + 96), &flag);
    if (err != 0) {
        bt_mesh_ext_free(common);
        bt_mesh_ext_free(addrs);
        return err;
    }

    uint32_t ttl = bt_mesh_ext_client_common_get_send_ttl(common);
    uint32_t net_idx = bt_mesh_ext_client_common_get_net_idx(common);
    uint32_t app_idx = bt_mesh_ext_client_common_get_app_idx(common);
    bt_mesh_lib_log_info("BLOB Chunk Transfer, ttl 0x%02x, net_idx 0x%04x, app_idx 0x%04x", ttl, net_idx, app_idx);

    uint32_t total_chunks = *(const uint32_t *)(cli + 40);
    uint16_t chunk_idx = 0u;
    uint8_t addr_cnt = 0u;

    if (total_chunks != 0u) {
        for (;;) {
            addr_cnt = 0u;
            for (uint32_t j = 0u; j < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); j++) {
                const uint8_t *rx = (*(const uint8_t * const * const *)(cli + 60))[j];
                if (rx != NULL && *(void * const *)(rx + 16) != NULL) {
                    if (is_not_received(*(void * const *)(rx + 16), chunk_idx)) {
                        addrs[addr_cnt] = *(const uint16_t *)rx;
                        addr_cnt = (uint8_t)(addr_cnt + 1u);
                    }
                }
            }
            total_chunks = *(const uint32_t *)(cli + 40);
            if (addr_cnt != 0u) {
                break;
            }
            chunk_idx = (uint16_t)(chunk_idx + 1u);
            if ((uint32_t)chunk_idx >= total_chunks) {
                break;
            }
        }
    }

    if ((uint32_t)chunk_idx == total_chunks) {
        bt_mesh_lib_log_warn("No chunks need to send for block 0x%04x", *(const uint16_t *)(cli + 28));
        bt_mesh_ext_free(common);
        bt_mesh_ext_free(addrs);
        return err;
    }

    uint16_t chunk_sz = *(const uint16_t *)(cli + 36);
    void *buf = bt_mesh_ext_alloc_buf((uint16_t)(chunk_sz + 5u));
    if (buf == NULL) {
        bt_mesh_lib_log_error("%s, Out of memory", __func__);
        bt_mesh_ext_free(common);
        bt_mesh_ext_free(addrs);
        return -12;
    }

    if ((cli[79] & 0x08u) == 0u) {
        err = bt_mesh_timer_alloc(cli + 104, send_data_timeout);
        if (err != 0) {
            bt_mesh_ext_free_buf(buf);
            bt_mesh_ext_free(common);
            bt_mesh_ext_free(addrs);
            return err;
        }
        bt_mesh_ext_timer_set_user_data(*(void **)(cli + 104), cli);
        cli[79] |= 0x08u;
    }

    *(uint16_t *)(cli + 92) = chunk_idx;
    bt_mesh_ext_model_msg_init(buf, 0x8304u);
    bt_mesh_ext_buf_simple_add_le16(buf, chunk_idx);

    uint16_t csz = *(const uint16_t *)(cli + 36);
    const uint8_t *src_ptr = *(const uint8_t * const *)(cli + 44) + (uint32_t)chunk_idx * (uint32_t)csz;
    uint32_t add_len = csz;
    if ((uint32_t)chunk_idx == *(const uint32_t *)(cli + 40) - 1u) {
        uint32_t rem = *(const uint32_t *)(cli + 32) % (uint32_t)csz;
        if (rem != 0u) {
            add_len = rem;
        }
    }
    bt_mesh_ext_buf_simple_add_mem(buf, src_ptr, add_len);

    if ((cli[74] & 0x04u) != 0u || (!flag && addr_cnt >= 2u)) {
        bt_mesh_lib_log_info("Send BLOB Chunk Transfer to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
        err = bt_mesh_ext_client_send_msg(common, buf, 0, 0);
        if (err != 0) {
            bt_mesh_lib_log_error("Failed to transfer chunk to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
            bt_mesh_timer_free(cli + 104);
            cli[79] &= (uint8_t)~0x08u;
        }
    } else {
        for (uint32_t j = 0u; j < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); j++) {
            uint16_t dst = addrs[j];
            if ((int16_t)dst <= 0) {
                continue;
            }
            bt_mesh_ext_client_common_set_addr(common, dst);
            bt_mesh_lib_log_info("Send BLOB Chunk Transfer to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
            err = bt_mesh_ext_client_send_msg(common, buf, 0, 0);
            if (err != 0) {
                bt_mesh_lib_log_error("Failed to transfer chunk to 0x%04x", bt_mesh_ext_client_common_get_addr(common));
                bt_mesh_timer_free(cli + 104);
                cli[79] &= (uint8_t)~0x08u;
                break;
            }
        }
    }

    bt_mesh_ext_free(common);
    bt_mesh_ext_free(addrs);
    bt_mesh_ext_free_buf(buf);
    return err;
}
