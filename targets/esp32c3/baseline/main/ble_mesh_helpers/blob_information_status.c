/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint32_t bt_mesh_ext_buf_simple_pull_le32(void *buf);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

void blob_information_status(void *model, void *ctx, void *buf)
{
    uint16_t len = *(const uint16_t *)((const uint8_t *)buf + 4);
    if (len != 13u) {
        bt_mesh_lib_log_error("Invalid BLOB Information Status (len %d)", len);
        return;
    }

    if (model == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return;
    }

    const uint8_t *cli = (const uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return;
    }

    if ((cli[79] & 0x01u) == 0u) {
        bt_mesh_lib_log_warn("Retrieve Capabilities procedure is not ongoing");
        return;
    }

    uint16_t src = bt_mesh_ext_msg_ctx_get_addr(ctx);
    if ((int16_t)src > 0) {
        for (uint32_t i = 0u; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
            const uint8_t *caps = *(const uint8_t * const *)(cli + 64) + i * 20u;
            if (*(const uint16_t *)caps == src) {
                bt_mesh_lib_log_warn("Already received capabilities of 0x%04x", bt_mesh_ext_msg_ctx_get_addr(ctx));
                return;
            }
        }
    }

    uint8_t min_blk_sz_log = bt_mesh_ext_buf_simple_pull_u8(buf);
    if ((uint8_t)(min_blk_sz_log - 6u) > 26u) {
        bt_mesh_lib_log_error("Invalid min block size log 0x%02x", min_blk_sz_log);
        return;
    }

    uint8_t max_blk_sz_log = bt_mesh_ext_buf_simple_pull_u8(buf);
    if ((uint8_t)(max_blk_sz_log - 6u) > 26u) {
        bt_mesh_lib_log_error("Invalid max block size log 0x%02x", min_blk_sz_log);
        return;
    }

    if (max_blk_sz_log < min_blk_sz_log) {
        bt_mesh_lib_log_error("Min block size log 0x%02x larger than max block size 0x%02x", min_blk_sz_log, max_blk_sz_log);
        return;
    }

    uint16_t max_chunks = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (max_chunks == 0u) {
        bt_mesh_lib_log_error("Invalid max total chunks 0x%04x", 0);
        return;
    }

    uint16_t max_chunk_sz = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (max_chunk_sz <= 7u) {
        bt_mesh_lib_log_error("Invalid max chunk size 0x%04x", max_chunk_sz);
        return;
    }

    uint32_t max_blob_sz = bt_mesh_ext_buf_simple_pull_le32(buf);
    if (max_blob_sz == 0u) {
        bt_mesh_lib_log_error("Invalid max blob size 0x%08lx", 0);
        return;
    }

    uint16_t server_mtu = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (server_mtu <= 19u) {
        bt_mesh_lib_log_error("Invalid server mtu size 0x%04x", server_mtu);
        return;
    }

    uint8_t modes = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (modes > 3u) {
        bt_mesh_lib_log_error("Invalid supported transfer mode 0x%02x", modes);
        return;
    }

    for (uint32_t i = 0u; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        uint8_t *caps = *(uint8_t * const *)(cli + 64) + i * 20u;
        if (*(const uint16_t *)caps == 0u) {
            uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
            *(uint16_t *)caps = addr;
            caps[4] = min_blk_sz_log;
            caps[5] = max_blk_sz_log;
            *(uint16_t *)(caps + 6) = max_chunks;
            *(uint16_t *)(caps + 8) = max_chunk_sz;
            *(uint32_t *)(caps + 12) = max_blob_sz;
            *(uint16_t *)(caps + 16) = server_mtu;
            caps[18] = modes;
            return;
        }
    }

    bt_mesh_lib_log_warn("BLOB Receiver Capabilities is full!");
}
