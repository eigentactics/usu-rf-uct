/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_model_get_user_data_vendor_data(void *model);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern uint32_t is_received(const void *map, uint32_t idx);
extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

extern uint32_t mbt_u32_to_f32(uint32_t v) __asm__("__floatunsisf");
extern uint32_t mbt_f32_div(uint32_t a, uint32_t b) __asm__("__divsf3");
extern uint32_t mbt_f32_mul(uint32_t a, uint32_t b) __asm__("__mulsf3");
extern uint32_t mbt_f32_to_u32(uint32_t a) __asm__("__fixunssfsi");

int bt_mesh_get_transfer_progress(void *model, uint16_t addr, uint8_t *block_percent, uint8_t *chunk_percent)
{
    if (model == NULL || (int16_t)addr <= 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (block_percent == NULL || chunk_percent == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    if (bt_mesh_ext_model_get_user_data(model) == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    const uint8_t *cli = (const uint8_t *)bt_mesh_ext_model_get_user_data_vendor_data(model);
    if (cli == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Client state provided");
        return -22;
    }

    const uint8_t *rx = NULL;
    for (uint32_t i = 0; i < *(const uint16_t *)(bt_mesh_ext_config_get() + 36); i++) {
        const uint8_t *cand = *(const uint8_t * const *)(cli + 56) + i * 44u;
        if (*(const uint16_t *)cand == addr) {
            rx = cand;
            break;
        }
    }

    if (rx == NULL) {
        bt_mesh_lib_log_error("BLOB receiver 0x%04x not exists", addr);
        return -19;
    }

    if (*(void * const *)(rx + 8) == NULL) {
        bt_mesh_lib_log_warn("Unknown Blocks Not Received");
        *block_percent = 0u;
    } else {
        uint32_t total = *(const uint32_t *)(cli + 24);
        uint32_t num = 0u;
        uint32_t den = 0u;
        if (total != 0u) {
            uint32_t cnt = 0u;
            uint32_t j = 0u;
            for (;;) {
                cnt += is_received(*(void * const *)(rx + 8), j);
                total = *(const uint32_t *)(cli + 24);
                j++;
                if (j >= total) {
                    break;
                }
            }
            num = mbt_u32_to_f32(cnt);
            den = mbt_u32_to_f32(total);
        }
        uint32_t ratio = mbt_f32_div(num, den);
        uint32_t pct = mbt_f32_mul(ratio, 0x42c80000u);
        *block_percent = (uint8_t)mbt_f32_to_u32(pct);
    }

    if (*(void * const *)(rx + 16) == NULL) {
        bt_mesh_lib_log_warn("Unknown Missing Chunks");
        *chunk_percent = 0u;
    } else {
        uint32_t total = *(const uint32_t *)(cli + 40);
        uint32_t num = 0u;
        uint32_t den = 0u;
        if (total != 0u) {
            uint32_t cnt = 0u;
            uint32_t j = 0u;
            for (;;) {
                cnt += is_received(*(void * const *)(rx + 16), j);
                total = *(const uint32_t *)(cli + 40);
                j++;
                if (j >= total) {
                    break;
                }
            }
            num = mbt_u32_to_f32(cnt);
            den = mbt_u32_to_f32(total);
        }
        uint32_t ratio = mbt_f32_div(num, den);
        uint32_t pct = mbt_f32_mul(ratio, 0x42c80000u);
        *chunk_percent = (uint8_t)mbt_f32_to_u32(pct);
    }

    return 0;
}
