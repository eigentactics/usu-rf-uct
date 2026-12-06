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
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint32_t bt_mesh_ext_buf_simple_pull_le32(void *buf);
extern const void *bt_mesh_ext_buf_simple_pull_mem(void *buf, size_t len);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_timer_free(void *timer);
extern uint32_t bt_mesh_ext_ceil(uint32_t f32);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

extern uint32_t mbt_u32_to_f32(uint32_t v) __asm__("__floatunsisf");
extern uint32_t mbt_f32_mul(uint32_t a, uint32_t b) __asm__("__mulsf3");

typedef void (*mbt_cli_cb_t)(uint8_t evt, uint8_t status, void *model);

void blob_transfer_status(void *model, void *ctx, void *buf)
{
    uint16_t init_len = *(const uint16_t *)((const uint8_t *)buf + 4);
    if ((init_len & 0xfff7u) != 2u && init_len < 18u) {
        bt_mesh_lib_log_error("Invalid BLOB Transfer Status (len %d)", init_len);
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

    uint8_t *cli = (uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return;
    }

    if ((cli[79] & 0x62u) == 0u) {
        bt_mesh_lib_log_warn("BLOB Transfer Status related procedure is not ongoing");
        return;
    }

    uint8_t hdr = bt_mesh_ext_buf_simple_pull_u8(buf);
    uint8_t status = hdr & 0x0fu;
    if (status > 10u) {
        bt_mesh_lib_log_error("Invalid blob status 0x%02x", status);
        return;
    }

    uint8_t mode = (uint8_t)(hdr >> 6);
    if (mode == 3u) {
        bt_mesh_lib_log_error("Invalid transfer mode 0x%02x", mode);
        return;
    }

    uint8_t phase = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (phase > 5u) {
        bt_mesh_lib_log_error("Invalid retrieved transfer phase 0x%02x", phase);
        return;
    }

    uint16_t rem_len = *(const uint16_t *)((const uint8_t *)buf + 4);
    const uint8_t *blob_id = NULL;
    uint32_t blob_size = 0u;
    uint8_t blk_sz_log = 0u;
    uint16_t mtu = 0u;

    if (phase == 0u) {
        if (rem_len != 0u) {
            bt_mesh_lib_log_warn("Transfer Phase 0x%02x with dummy data (len %d)", 0, rem_len);
            rem_len = 0u;
        }
    } else if (rem_len != 0u) {
        blob_id = (const uint8_t *)bt_mesh_ext_buf_simple_pull_mem(buf, 8u);
        rem_len = *(const uint16_t *)((const uint8_t *)buf + 4);
        if (phase == 1u) {
            if (rem_len != 0u) {
                bt_mesh_lib_log_warn("Transfer Phase 0x%02x with dummy data (len %d)", phase, rem_len);
                rem_len = 0u;
            }
        } else if (rem_len != 0u) {
            blob_size = bt_mesh_ext_buf_simple_pull_le32(buf);
            if (blob_size == 0u) {
                bt_mesh_lib_log_error("Invalid blob size 0x%08lx", 0);
                return;
            }
            blk_sz_log = bt_mesh_ext_buf_simple_pull_u8(buf);
            if ((uint8_t)(blk_sz_log - 6u) > 26u) {
                bt_mesh_lib_log_error("Invalid block size log 0x%02x", blk_sz_log);
                return;
            }
            mtu = bt_mesh_ext_buf_simple_pull_le16(buf);
            if (mtu <= 19u) {
                bt_mesh_lib_log_error("Invalid transfer mtu size 0x%04x", mtu);
                return;
            }
            uint32_t expected = bt_mesh_ext_ceil(mbt_f32_mul(mbt_u32_to_f32(*(const uint32_t *)(cli + 24)), 0x3e000000u));
            rem_len = *(const uint16_t *)((const uint8_t *)buf + 4);
            if (rem_len != expected) {
                bt_mesh_lib_log_error("Mismatch Blocks Not Received length %d, expected %lu", rem_len, expected);
                return;
            }
        }
    }

    uint16_t src = bt_mesh_ext_msg_ctx_get_addr(ctx);
    uint8_t flags = cli[79];

    if ((flags & 0x20u) != 0u) {
        for (uint32_t i = 0u; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
            uint8_t *elem = *(uint8_t **)(cli + 112) + i * 12u;
            if (*(const uint16_t *)elem == src) {
                if (*(void **)(elem + 4) != NULL) {
                    bt_mesh_lib_log_warn("Already determined transfer status of 0x%04x", src);
                    return;
                }
                elem[2] = phase;
                uint16_t det_len = *(const uint16_t *)((const uint8_t *)buf + 4);
                if (det_len != 0u) {
                    *(void **)(elem + 4) = bt_mesh_ext_calloc(det_len);
                    elem = *(uint8_t **)(cli + 112) + i * 12u;
                    if (*(void **)(elem + 4) == NULL) {
                        bt_mesh_lib_log_error("%s, Out of memory", __func__);
                        *(uint16_t *)elem = 0u;
                        return;
                    }
                    memcpy(*(void **)(elem + 4), *(const void **)buf, det_len);
                    elem = *(uint8_t **)(cli + 112) + i * 12u;
                    *(uint16_t *)(elem + 8) = det_len;
                }
                bt_mesh_lib_log_info("Determine transfer status of 0x%04x, phase 0x%02x", src, phase);
                return;
            }
        }
        return;
    }

    if ((flags & 0x40u) != 0u) {
        for (uint32_t i = 0u; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
            uint8_t *elem = *(uint8_t **)(cli + 120) + i * 4u;
            if (*(const uint16_t *)elem == src) {
                elem[2] = 1u;
                bt_mesh_lib_log_info("Cancel blob transfer of 0x%04x", src);
                break;
            }
        }
        uint32_t j;
        for (j = 0u; j < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); j++) {
            const uint8_t *elem = *(const uint8_t * const *)(cli + 120) + j * 4u;
            if (*(const int16_t *)elem > 0 && elem[2] == 0u) {
                break;
            }
        }
        if (j == *(const uint16_t *)(bt_mesh_ext_config_get() + 36)) {
            bt_mesh_lib_log_info("All receivers respond, Cancel Transfer procedure completes");
            bt_mesh_timer_free(cli + 124);
            cli[79] &= (uint8_t)~0x40u;
            uint8_t evt = bt_mesh_ext_config_get()[96];
            uint8_t ok = bt_mesh_ext_config_get()[103];
            const uint8_t *funcs = bt_mesh_ext_funcs_get();
            mbt_cli_cb_t cb = *(mbt_cli_cb_t const *)(funcs + 736);
            cb(evt, ok, *(void **)cli);
        }
        return;
    }

    uint8_t **rx_slot = (uint8_t **)get_active_blob_receiver(cli, src);
    if (rx_slot == NULL) {
        bt_mesh_lib_log_warn("Active BLOB Receiver 0x%04x not exists", src);
        return;
    }

    uint8_t *rx = *rx_slot;
    rx[2] = phase;
    rx[20] = (uint8_t)((rx[20] & 0xfcu) | (mode & 3u));
    rx[3] = (uint8_t)((rx[3] & 0xf0u) | status);

    if (blob_id != NULL) {
        for (uint32_t k = 0u; k < 8u; k++) {
            rx[21u + k] = blob_id[k];
        }
        if (blob_size != 0u) {
            uint8_t *rx2 = *rx_slot;
            rx2[36] = blk_sz_log;
            *(uint32_t *)(rx2 + 32) = blob_size;
            *(uint16_t *)(rx2 + 38) = mtu;
            uint16_t pull_len = *(const uint16_t *)((const uint8_t *)buf + 4);
            if (*(void **)(rx2 + 8) == NULL) {
                *(void **)(rx2 + 8) = bt_mesh_ext_calloc(pull_len);
                rx2 = *rx_slot;
                if (*(void **)(rx2 + 8) == NULL) {
                    bt_mesh_lib_log_error("%s, Out of memory", __func__);
                    return;
                }
                *(uint16_t *)(rx2 + 4) = *(const uint16_t *)((const uint8_t *)buf + 4);
                memcpy(*(void **)(rx2 + 8), *(const void **)buf, *(const uint16_t *)((const uint8_t *)buf + 4));
            } else if (pull_len != *(const uint16_t *)(rx2 + 4)) {
                bt_mesh_lib_log_warn("Mismatch Blocks Not Received length %d, expected %d", pull_len, *(const uint16_t *)(rx2 + 4));
            } else {
                memcpy(*(void **)(rx2 + 8), *(const void **)buf, pull_len);
            }
        }
    }

    if (status != 0u) {
        uint8_t *rx3 = *rx_slot;
        bt_mesh_ext_free(*(void **)(rx3 + 16));
        rx3 = *rx_slot;
        uint8_t st = rx3[3] & 0x0fu;
        uint16_t rx_addr = *(const uint16_t *)rx3;
        *(void **)(rx3 + 16) = NULL;
        *(uint16_t *)(rx3 + 12) = 0u;
        bt_mesh_lib_log_warn("Remove Active BLOB Receiver 0x%04x, status 0x%02x", rx_addr, st);
        *rx_slot = NULL;
    }
}
