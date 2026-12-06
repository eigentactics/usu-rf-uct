/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct bt_mesh_model;

struct blob_progress_layout {
    uint8_t reserved_00[24];
    uint32_t chunk_count;
    uint8_t reserved_1c[36];
    const void *received_map;
};

_Static_assert(offsetof(struct blob_progress_layout, chunk_count) == 24,
               "unexpected chunk_count offset");
_Static_assert(offsetof(struct blob_progress_layout, received_map) == 64,
               "unexpected received_map offset");

extern void *bt_mesh_ext_model_get_user_data(const struct bt_mesh_model *);
extern uint32_t is_received(const void *, uint32_t);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);

/* The RV32 ILP32 soft-float ABI passes binary32 values in integer registers. */
extern uint32_t progress_u32_to_f32(uint32_t) __asm__("__floatunsisf");
extern uint32_t progress_f32_div(uint32_t, uint32_t) __asm__("__divsf3");
extern uint32_t progress_f32_mul(uint32_t, uint32_t) __asm__("__mulsf3");
extern uint32_t progress_f32_to_u32(uint32_t) __asm__("__fixunssfsi");

int bt_mesh_get_blob_reception_progress(const struct bt_mesh_model *model,
                                        uint8_t *progress)
{
    if (model == NULL || progress == NULL) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return -22;
    }

    const volatile struct blob_progress_layout *state =
        bt_mesh_ext_model_get_user_data(model);
    if (state == NULL) {
        bt_mesh_lib_log_error("No BLOB Transfer Server state provided");
        return -22;
    }

    const void *map = state->received_map;
    if (map == NULL) {
        bt_mesh_lib_log_warn("Unknown Blocks Not Received");
        *progress = 0;
        return 0;
    }

    uint32_t count = state->chunk_count;
    uint32_t numerator = 0;
    uint32_t denominator = 0;

    if (count != 0) {
        uint32_t index = 0;
        uint32_t received = 0;

        for (;;) {
            received += is_received(map, index);
            count = state->chunk_count;
            ++index;
            if (index >= count)
                break;
            map = state->received_map;
        }

        numerator = progress_u32_to_f32(received);
        denominator = progress_u32_to_f32(count);
    }

    uint32_t ratio = progress_f32_div(numerator, denominator);
    /* .LC57 is inferred to be 100.0f, the percentage scale factor. */
    uint32_t percent = progress_f32_mul(ratio, UINT32_C(0x42c80000));
    *progress = (uint8_t)progress_f32_to_u32(percent);
    return 0;
}
