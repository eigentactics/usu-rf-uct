/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4,
               "This implementation requires the ESP32-C3 ILP32 ABI");

/*
 * The listing gives relocations to the log strings but not their bytes.
 * Supply these symbols from the corresponding .LC objects in mbt_srv.c.o
 * (for example, by exporting aliases when extracting the string data).
 * Identical logging requires the original format strings.
 */

/*
 * Word returns on the tail-call paths model the RV32 a0 result. They
 * do not imply that the original source declared non-void returns.
 */
extern uintptr_t bt_mesh_lib_log_error(const char *, ...);
extern uintptr_t bt_mesh_lib_log_warn(const char *, ...);
extern uintptr_t bt_mesh_lib_log_info(const char *, ...);

extern void *bt_mesh_ext_model_get_user_data(void *);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_timer_submit(void *, uint32_t);
extern void bt_mesh_timer_free(void *);

extern uintptr_t is_received(const void *, uint32_t);
extern void set_is_received(void *, uint32_t);
extern uintptr_t is_all_received(const void *, uint32_t);

typedef void (*write_cb_t)(void *, const void *, uint32_t);
typedef uintptr_t (*event_cb_t)(uint32_t, void *, void *);

_Static_assert(sizeof(write_cb_t) == 4 && sizeof(event_cb_t) == 4,
               "This implementation requires 32-bit function pointers");

static uint8_t load8(const unsigned char *p, unsigned offset)
{
    return p[offset];
}

static uint16_t load16(const unsigned char *p, unsigned offset)
{
    uint16_t value;
    memcpy(&value, p + offset, sizeof value);
    return value;
}

static uint32_t load32(const unsigned char *p, unsigned offset)
{
    uint32_t value;
    memcpy(&value, p + offset, sizeof value);
    return value;
}

static void *load_ptr(const unsigned char *p, unsigned offset)
{
    return (void *)(uintptr_t)load32(p, offset);
}

static write_cb_t load_writer(const unsigned char *state)
{
    write_cb_t callback;
    memcpy(&callback, state + 48, sizeof callback);
    return callback;
}

static uintptr_t notify(unsigned config_offset, void *model, void *ctx)
{
    const unsigned char *config = bt_mesh_ext_config_get();
    uint32_t event = load8(config, config_offset);
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    event_cb_t callback;

    memcpy(&callback, funcs + 740, sizeof callback);
    return callback(event, model, ctx);
}

uintptr_t blob_chunk_transfer(void *model, void *ctx, void *buffer)
{
    unsigned char *state;
    unsigned char *buf = buffer;
    uint32_t len, chunk, chunk_count, chunk_size, phase;
    void *received;
    write_cb_t write;
    uintptr_t complete;

    if (!model)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    state = bt_mesh_ext_model_get_user_data(model);
    if (!state)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    len = load16(buf, 4);
    if (len <= 2 || len > load16(state, 36))
        return bt_mesh_lib_log_error("Invalid BLOB Chunk Transfer (len %d)", len);

    if (load8(state, 100)) {
        uint32_t delay = ((uint32_t)load16(state, 80) + 1u) * 10000u;
        bt_mesh_timer_submit(load_ptr(state, 104), delay);
    }

    chunk = bt_mesh_ext_buf_simple_pull_le16(buffer);
    phase = load8(state, 54);
    if (phase != 3)
        return bt_mesh_lib_log_warn("Ignore, invalid Transfer Phase 0x%02x", phase);

    chunk_count = load32(state, 40);
    if (chunk >= chunk_count)
        return bt_mesh_lib_log_warn("Ignore, too large Chunk Number 0x%04x", chunk);

    len = load16(buf, 4);
    chunk_size = load16(state, 36);
    if (chunk == chunk_count - 1u) {
        uint32_t block_size = load32(state, 32);
        /* RV32 REMU returns the dividend when the divisor is zero. */
        uint32_t remainder = chunk_size ? block_size % chunk_size : block_size;
        uint32_t expected = remainder ? remainder : chunk_size;
        if (len != expected)
            return bt_mesh_lib_log_warn("Ignore, invalid last chunk data len %d, expected %d, Chunk Number 0x%04x",
                                        len, expected, chunk);
    } else if (len != chunk_size) {
        return bt_mesh_lib_log_warn("Ignore, invalid chunk data len %d, expected %d, Chunk Number 0x%04x",
                                    len, chunk_size, chunk);
    }

    received = load_ptr(state, 72);
    if (!received)
        return bt_mesh_lib_log_error("Chunk data received, but Missing Chunks not exists");
    if (is_received(received, chunk))
        return bt_mesh_lib_log_info("Chunk 0x%04x already received", chunk);

    write = load_writer(state);
    if (write) {
        uint32_t base = load32(state, 44);
        if (base) {
            uint32_t dest = base + (uint32_t)load16(state, 36) * chunk;
            write((void *)(uintptr_t)dest, load_ptr(buf, 0), load16(buf, 4));
        }
    }

    set_is_received(load_ptr(state, 72), chunk);
    (void)notify(113, model, ctx);

    complete = is_all_received(load_ptr(state, 72), load32(state, 40));
    if (!complete)
        return complete;

    (void)bt_mesh_lib_log_info("All chunks of block 0x%04x received",
                               (uint32_t)load16(state, 28));
    set_is_received(load_ptr(state, 64), load16(state, 28));

    write = load_writer(state);
    if (write) {
        uint32_t base = load32(state, 20);
        if (base) {
            uint32_t offset = (uint32_t)load16(state, 28)
                              << (load8(state, 16) & 31u);
            write((void *)(uintptr_t)(base + offset),
                  load_ptr(state, 44), load32(state, 32));
        }
    }

    if (is_all_received(load_ptr(state, 64), load32(state, 24))) {
        state[54] = 4;
        bt_mesh_timer_free(state + 104);
        state[100] = 0;
        return notify(116, model, ctx);
    }

    state[54] = 2;
    return notify(115, model, ctx);
}
