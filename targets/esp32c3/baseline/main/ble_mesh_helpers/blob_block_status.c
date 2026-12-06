/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern uint16_t bt_mesh_ext_msg_ctx_get_addr(void *ctx);
extern void **get_active_blob_receiver(void *cli, uint16_t addr);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern uint32_t bt_mesh_ext_ceil(uint32_t f32);
extern uint32_t is_last_not_received(void *map, uint32_t total, uint16_t block_num);
extern void set_is_received(void *map, uint16_t block_num);
extern void set_is_not_received(void *map, uint16_t block_num);
extern void set_all_not_received(void *map, uint32_t total);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

extern uint32_t mbt_u32_to_f32(uint32_t v) __asm__("__floatunsisf");
extern uint32_t mbt_f32_mul(uint32_t a, uint32_t b) __asm__("__mulsf3");

void blob_block_status(void *model, void *ctx, void *buf)
{
    if (model == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return;
    }

    uint8_t *cli = (uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return;
    }

    if ((cli[79] & 0x14u) == 0u) {
        bt_mesh_lib_log_warn("BLOB Block Status related procedure is not ongoing");
        return;
    }

    uint8_t hdr = bt_mesh_ext_buf_simple_pull_u8(buf);
    uint8_t status = hdr & 0x0fu;
    if (status > 10u) {
        bt_mesh_lib_log_error("Invalid blob status 0x%02x", status);
        return;
    }

    uint8_t fmt = (uint8_t)(hdr >> 6);
    uint16_t rem_len = *(const uint16_t *)((const uint8_t *)buf + 4);
    if ((uint8_t)(fmt - 2u) <= 1u) {
        if (rem_len <= 5u) {
            bt_mesh_lib_log_error("Invalid BLOB Block Status (len %d)", rem_len + 1u);
            return;
        }
    } else {
        if (rem_len != 5u) {
            bt_mesh_lib_log_error("Invalid BLOB Block Status (len %d)", rem_len + 1u);
            return;
        }
    }

    uint16_t addr = bt_mesh_ext_msg_ctx_get_addr(ctx);
    uint8_t **rx_slot = (uint8_t **)get_active_blob_receiver(cli, addr);
    if (rx_slot == NULL) {
        bt_mesh_lib_log_warn("Active BLOB Receiver 0x%04x not exists", bt_mesh_ext_msg_ctx_get_addr(ctx));
        return;
    }

    if (status != 0u) {
        uint8_t *rx = *rx_slot;
        rx[3] = (uint8_t)((rx[3] & 0xf0u) | status);
        bt_mesh_ext_free(*(void **)(rx + 16));
        rx = *rx_slot;
        uint8_t st = rx[3] & 0x0fu;
        uint16_t rx_addr = *(const uint16_t *)rx;
        *(void **)(rx + 16) = NULL;
        *(uint16_t *)(rx + 12) = 0u;
        bt_mesh_lib_log_warn("Remove Active BLOB Receiver 0x%04x, status 0x%02x", rx_addr, st);
        *rx_slot = NULL;
        return;
    }

    uint16_t block_num = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t chunk_sz = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (chunk_sz == 0u) {
        bt_mesh_lib_log_error("Invalid chunk size 0x%04x", 0);
        return;
    }

    if (*(const uint16_t *)(cli + 28) != block_num) {
        bt_mesh_lib_log_warn("Mismatch block number 0x%04x, expected 0x%04x", block_num, *(const uint16_t *)(cli + 28));
    }
    if (*(const uint16_t *)(cli + 36) != chunk_sz) {
        bt_mesh_lib_log_warn("Mismatch chunk size 0x%04x, expected 0x%04x", chunk_sz, *(const uint16_t *)(cli + 36));
    }

    uint8_t *rx = *rx_slot;
    rx[40] = 1u;

    if (fmt == 2u) {
        uint32_t expected = bt_mesh_ext_ceil(mbt_f32_mul(mbt_u32_to_f32(*(const uint32_t *)(cli + 40)), 0x3e000000u));
        uint16_t cur_len = *(const uint16_t *)((const uint8_t *)buf + 4);
        if (cur_len != expected) {
            bt_mesh_lib_log_error("Mismatch Missing Chunks length %d, expected %lu", cur_len, expected);
            return;
        }
        rx = *rx_slot;
        if (*(void **)(rx + 16) == NULL) {
            *(void **)(rx + 16) = bt_mesh_ext_calloc(cur_len);
            rx = *rx_slot;
            if (*(void **)(rx + 16) == NULL) {
                bt_mesh_lib_log_error("%s, Out of memory", __func__);
                return;
            }
            *(uint16_t *)(rx + 12) = *(const uint16_t *)((const uint8_t *)buf + 4);
            set_all_not_received(*(void **)(rx + 16), *(const uint32_t *)(cli + 40));
            rx = *rx_slot;
        }
        *(uint16_t *)(rx + 2) = (*(const uint16_t *)(rx + 2) & 0xf000u) | 3u;
        if (*(void **)(rx + 8) != NULL) {
            set_is_not_received(*(void **)(rx + 8), block_num);
            rx = *rx_slot;
        }
        if (*(const uint16_t *)(rx + 12) != *(const uint16_t *)((const uint8_t *)buf + 4)) {
            bt_mesh_lib_log_warn("Mismatch Missing Chunks length %d, expected %d", *(const uint16_t *)((const uint8_t *)buf + 4), *(const uint16_t *)(rx + 12));
            return;
        }
        memcpy(*(void **)(rx + 16), *(const void **)buf, *(const uint16_t *)(rx + 12));
        return;
    }

    if (fmt == 3u) {
        uint32_t expected = bt_mesh_ext_ceil(mbt_f32_mul(mbt_u32_to_f32(*(const uint32_t *)(cli + 40)), 0x3e000000u));
        uint16_t cur_len = *(const uint16_t *)((const uint8_t *)buf + 4);
        if (cur_len != expected) {
            bt_mesh_lib_log_error("Mismatch Encoded Missing Chunks length %d, expected %lu", cur_len, expected);
            return;
        }
        rx = *rx_slot;
        if (*(void **)(rx + 16) == NULL) {
            *(void **)(rx + 16) = bt_mesh_ext_calloc(cur_len);
            rx = *rx_slot;
            if (*(void **)(rx + 16) == NULL) {
                bt_mesh_lib_log_error("%s, Out of memory", __func__);
                return;
            }
            *(uint16_t *)(rx + 12) = *(const uint16_t *)((const uint8_t *)buf + 4);
            set_all_not_received(*(void **)(rx + 16), *(const uint32_t *)(cli + 40));
            rx = *rx_slot;
            cur_len = *(const uint16_t *)((const uint8_t *)buf + 4);
        }
        if (*(const uint16_t *)(rx + 12) != cur_len) {
            bt_mesh_lib_log_warn("Mismatch Encoded Missing Chunks length %d, expect %d", cur_len, *(const uint16_t *)(rx + 12));
            return;
        }
        memcpy(*(void **)(rx + 16), *(const void **)buf, *(const uint16_t *)(rx + 12));
        return;
    }

    if (fmt == 1u) {
        rx[3] &= 0xf0u;
        if (*(void **)(rx + 8) != NULL) {
            if (is_last_not_received(*(void **)(rx + 8), *(const uint32_t *)(cli + 24), block_num)) {
                rx = *rx_slot;
                rx[2] = 4u;
                memset(*(void **)(rx + 8), 0, *(const uint16_t *)(rx + 4));
            } else {
                rx = *rx_slot;
                rx[2] = 2u;
                set_is_received(*(void **)(rx + 8), block_num);
            }
            rx = *rx_slot;
        }
        if (*(void **)(rx + 16) != NULL) {
            memset(*(void **)(rx + 16), 0, *(const uint16_t *)(rx + 12));
        }
        return;
    }

    *(uint16_t *)(rx + 2) = (*(const uint16_t *)(rx + 2) & 0xf000u) | 3u;
    if (*(void **)(rx + 8) != NULL) {
        set_is_not_received(*(void **)(rx + 8), block_num);
        rx = *rx_slot;
    }
    if (*(void **)(rx + 16) == NULL) {
        uint16_t sz = (uint16_t)bt_mesh_ext_ceil(mbt_f32_mul(mbt_u32_to_f32(*(const uint32_t *)(cli + 40)), 0x3e000000u));
        rx = *rx_slot;
        *(uint16_t *)(rx + 12) = sz;
        *(void **)(rx + 16) = bt_mesh_ext_calloc(sz);
        rx = *rx_slot;
        if (*(void **)(rx + 16) == NULL) {
            bt_mesh_lib_log_error("%s, Out of memory", __func__);
            return;
        }
    }
    set_all_not_received(*(void **)(rx + 16), *(const uint32_t *)(cli + 40));
}
