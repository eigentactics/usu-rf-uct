/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4 &&
               sizeof(float) == 4, "Requires the RV32 ILP32 soft-float ABI");

/*
 * The listing does not include the bytes behind its .LC relocations.
 * Link against the original constants, exporting these labels and the
 * referenced local helpers from mbt_srv.c.o if they are not visible.
 * The original blob_block_start itself is not needed.
 */
/* mbt_srv.c.o .LC19 (.srodata.cst4) in the standard build; the log-compressed
 * mbt_srv.c.o has no such constant, so an anchor read 0.0f there. */
static const float bitmap_scale = 0.125f;

extern void *bt_mesh_ext_model_get_user_data(const void *);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *);
extern void bt_mesh_timer_submit(void *, uint32_t);
extern uint32_t bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);
extern uint32_t send_block_status(void *, const void *, uint32_t)
    __asm__("send_blob_block_status.isra.0");
extern uint32_t is_received(const void *, uint32_t);
extern void set_all_not_received(void *, uint32_t);
extern void bt_mesh_ext_free(void *);
extern void *bt_mesh_ext_calloc(uint32_t);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);

extern float __floatunsisf(uint32_t);
extern float __floatsisf(int32_t);
extern float __divsf3(float, float);
extern float __mulsf3(float, float);
extern uint32_t bt_mesh_ext_ceil(float);

typedef uint32_t (*block_start_callback)(uint32_t, const void *, const void *);

static uint8_t load8(const void *base, unsigned offset)
{
    return ((const unsigned char *)base)[offset];
}

static uint16_t load16(const void *base, unsigned offset)
{
    uint16_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static uint32_t load32(const void *base, unsigned offset)
{
    uint32_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static void *load_ptr(const void *base, unsigned offset)
{
    void *value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static void store16(void *base, unsigned offset, uint16_t value)
{
    memcpy((unsigned char *)base + offset, &value, sizeof value);
}

static void store32(void *base, unsigned offset, uint32_t value)
{
    memcpy((unsigned char *)base + offset, &value, sizeof value);
}

static void store_ptr(void *base, unsigned offset, void *value)
{
    memcpy((unsigned char *)base + offset, &value, sizeof value);
}

uint32_t blob_block_start(const void *model, const void *ctx, void *buf)
{
    uint16_t length = load16(buf, 4);
    if (length != 4)
        return bt_mesh_lib_log_error("Invalid BLOB Block Start (len %d)", (int)length);

    if (model == NULL)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    void *srv = bt_mesh_ext_model_get_user_data(model);
    if (srv == NULL)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    if (load8(srv, 100) != 0) {
        uint32_t delay = ((uint32_t)load16(srv, 80) + 1u) * 10000u;
        bt_mesh_timer_submit(load_ptr(srv, 104), delay);
    }

    if (load8(srv, 54) <= 1) {
        bt_mesh_lib_log_warn("Invalid Transfer Phase 0x%02x for BLOB Block Start", load8(srv, 54));
        return send_block_status(srv, ctx, 4);
    }

    uint16_t block = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t chunk = bt_mesh_ext_buf_simple_pull_le16(buf);

    if (chunk == 0)
        return bt_mesh_lib_log_error("Invalid chunk size 0x%04x", 0);

    uint8_t phase = load8(srv, 54);
    if (phase != 2 && phase != 4 && phase != 5) {
        if (phase == 3) {
            uint32_t status = (load16(srv, 36) == chunk &&
                               load16(srv, 28) == block) ? 0u : 4u;
            return send_block_status(srv, ctx, status);
        }
        return chunk; /* The direct return leaves the second pull in a0. */
    }

    uint32_t block_count = load32(srv, 116);
    if (block >= block_count) {
        bt_mesh_lib_log_warn("Too large Block Number 0x%04x, Transfer Max Total Blocks 0x%04lx", (int)block, block_count);
        return send_block_status(srv, ctx, 1);
    }

    uint16_t max_chunk = load16(srv, 110);
    if (chunk > max_chunk) {
        bt_mesh_lib_log_warn("Too large Chunk Size 0x%04x, Transfer Max Chunk Size 0x%04x", (int)chunk, (int)max_chunk);
        return send_block_status(srv, ctx, 3);
    }

    uint8_t block_log = load8(srv, 16);
    uint32_t block_size;
    if (block_log == 32) {
        block_size = load32(srv, 12);
    } else {
        block_size = UINT32_C(1) << (block_log & 31u);
        if (block == block_count - 1u) {
            uint32_t remainder = load32(srv, 12) & (block_size - 1u);
            if (remainder != 0)
                block_size = remainder;
        }
    }

    float size_f = __floatunsisf(block_size);
    float chunk_f = __floatsisf(chunk);
    uint16_t chunk_count = (uint16_t)bt_mesh_ext_ceil(__divsf3(size_f, chunk_f));

    if (chunk_count > load16(srv, 112)) {
        bt_mesh_lib_log_warn("Too large Total Chunks 0x%04x, Transfer Max Total Chunks 0x%04x", (int)chunk_count, (int)load16(srv, 112));
        return send_block_status(srv, ctx, 3);
    }

    if (load8(srv, 54) == 4)
        return send_block_status(srv, ctx, 0);

    if (is_received(load_ptr(srv, 64), block) != 0) {
        bt_mesh_lib_log_info("Block 0x%04x already received", (int)block);
        store16(srv, 28, block);
        store16(srv, 36, chunk);
        return send_block_status(srv, ctx, 0);
    }

    void *old_bitmap = load_ptr(srv, 72);
    store16(srv, 36, chunk);
    ((unsigned char *)srv)[54] = 3;
    store32(srv, 40, chunk_count);
    store16(srv, 28, block);
    store32(srv, 44, 0);
    bt_mesh_ext_free(old_bitmap);

    uint32_t count = load32(srv, 40);
    store16(srv, 76, 0);
    float count_f = __floatunsisf(count);
    uint16_t bytes = (uint16_t)bt_mesh_ext_ceil(__mulsf3(count_f, bitmap_scale));
    store16(srv, 76, bytes);

    void *bitmap = bt_mesh_ext_calloc(bytes);
    store_ptr(srv, 72, bitmap);
    if (bitmap == NULL) {
        bt_mesh_lib_log_warn("Out of memory for Missing Chunks, len %d", (int)load16(srv, 76));
        return send_block_status(srv, ctx, 9);
    }

    set_all_not_received(bitmap, load32(srv, 40));
    store32(srv, 32, block_size);
    (void)send_block_status(srv, ctx, 0);

    uint32_t config_byte = load8(bt_mesh_ext_config_get(), 112);
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    block_start_callback callback;
    memcpy(&callback, funcs + 740, sizeof callback);
    return callback(config_byte, model, ctx);
}
