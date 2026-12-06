/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/*
 * RV32IMC, little-endian ILP32. The return type represents the raw a0
 * result of the final call on each path.
 *
 * The disassembly does not include the bytes of the .LC objects. Bind
 * these references to the original constants, and expose the two local
 * helpers under the assembler names below, when linking the replacement.
 * The archive's local symbols cannot satisfy these references as-is.
 */

#define LOG_STRING(n) extern const char lc##n[] __asm__(".LC" #n)
LOG_STRING(8);
LOG_STRING(29);
LOG_STRING(30);
LOG_STRING(31);
LOG_STRING(32);
LOG_STRING(33);
LOG_STRING(34);
LOG_STRING(35);
LOG_STRING(36);
LOG_STRING(37);
LOG_STRING(38);
LOG_STRING(39);
LOG_STRING(40);
LOG_STRING(41);
LOG_STRING(42);
LOG_STRING(43);
LOG_STRING(44);
LOG_STRING(45);
LOG_STRING(46);
LOG_STRING(47);
LOG_STRING(48);
LOG_STRING(49);
LOG_STRING(50);
LOG_STRING(51);
LOG_STRING(52);
#undef LOG_STRING

extern const uint32_t lc19_bits __asm__("w60_mbt_srv_LC19");

extern unsigned char *bt_mesh_ext_model_get_user_data(void *);
extern uint8_t bt_mesh_ext_buf_simple_pull_u8(void *);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *, size_t);
extern uint32_t bt_mesh_ext_buf_simple_pull_le32(void *);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *);
extern const char *bt_hex(const void *, size_t);
extern int compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

extern uint32_t bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_warn(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);

extern uint32_t send_status(void *, void *, unsigned)
    __asm__("send_blob_transfer_status.isra.0");
extern void set_all_not_received(void *, uint32_t);
extern void *bt_mesh_ext_calloc(size_t);
extern int bt_mesh_timer_submit(void *, uint32_t);
extern const unsigned char *bt_mesh_ext_config_get(void);
extern const unsigned char *bt_mesh_ext_funcs_get(void);

/* Single-precision operands and results use integer registers in this ABI. */
extern uint32_t uint_to_float_bits(uint32_t) __asm__("__floatunsisf");
extern uint32_t int_to_float_bits(int32_t) __asm__("__floatsisf");
extern uint32_t divide_float_bits(uint32_t, uint32_t) __asm__("__divsf3");
extern uint32_t multiply_float_bits(uint32_t, uint32_t) __asm__("__mulsf3");
extern uint32_t log2_float_bits(uint32_t) __asm__("bt_mesh_ext_log2");
extern int32_t ceil_float_bits(uint32_t) __asm__("bt_mesh_ext_ceil");

typedef uint32_t (*start_callback)(unsigned, void *, void *);

static uint16_t load16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load32(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store16(unsigned char *p, uint16_t value)
{
    memcpy(p, &value, sizeof value);
}

static void store32(unsigned char *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

static int32_t chunk_capacity_log(const unsigned char *srv)
{
    uint32_t product = (uint32_t)load16(srv + 110) * load16(srv + 112);
    return ceil_float_bits(log2_float_bits(int_to_float_bits((int32_t)product)));
}

uint32_t blob_transfer_start(void *model, void *ctx, void *buf)
{
    uint16_t len = load16((const unsigned char *)buf + 4);
    if (len != 16)
        return bt_mesh_lib_log_error("Invalid BLOB Transfer Start (len %d)", (unsigned)len);

    if (!model)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    unsigned char *srv = bt_mesh_ext_model_get_user_data(model);
    if (!srv)
        return bt_mesh_lib_log_error("No BLOB Transfer Server state provided");

    if (srv[54] == 0) {
        bt_mesh_lib_log_warn("Invalid Inactive Transfer Phase");
        return send_status(srv, ctx, 4);
    }

    unsigned mode = bt_mesh_ext_buf_simple_pull_u8(buf) >> 6;
    if (mode != 1 && mode != 2)
        return bt_mesh_lib_log_error("Invalid Transfer Mode 0x%02x", mode);

    if ((mode & srv[98]) == 0) {
        bt_mesh_lib_log_warn("Unsupported Transfer Mode 0x%02x, supported 0x%02x", mode, (unsigned)srv[98]);
        return send_status(srv, ctx, 8);
    }

    const void *id = bt_mesh_ext_buf_simple_pull_mem(buf, 8);
    if (compare_bytes(srv + 55, id, 8) != 0) {
        bt_mesh_lib_log_error("Invalid BLOB ID:%s", bt_hex(id, 8));
        bt_mesh_lib_log_error("Expected:%s", bt_hex(srv + 55, 8));
        return send_status(srv, ctx, 6);
    }

    uint32_t size = bt_mesh_ext_buf_simple_pull_le32(buf);
    if (size == 0)
        return bt_mesh_lib_log_error("Invalid BLOB Size %lu", size);

    unsigned block_log = bt_mesh_ext_buf_simple_pull_u8(buf);
    if (block_log < 6 || block_log > 32)
        return bt_mesh_lib_log_error("Invalid Block Size Log 0x%02x", block_log);

    if (block_log < srv[84]) {
        bt_mesh_lib_log_warn("Too small Block Size Log 0x%02x, Min Block Size Log 0x%02x", block_log, (unsigned)srv[84]);
        return send_status(srv, ctx, 2);
    }

    uint16_t mtu = bt_mesh_ext_buf_simple_pull_le16(buf);
    if (mtu <= 19)
        return bt_mesh_lib_log_error("Invalid Client MTU Size 0x%04x", (unsigned)mtu);

    unsigned phase = srv[54];
    if (phase != 1) {
        if (mode != ((load32(srv + 52) >> 8) & 3u) ||
            size != load32(srv + 12) ||
            block_log != srv[16] ||
            mtu != load16(srv + 78)) {
            bt_mesh_lib_log_warn("Idempotency check failed");
            return send_status(srv, ctx, 4);
        }

        if (phase != 5) {
            bt_mesh_lib_log_info("Idempotency check succeed");
            return send_status(srv, ctx, 0);
        }

        bt_mesh_lib_log_info("Suspended Transfer Phase, resuming");
        uint32_t timeout = 10000u * (1u + load16(srv + 80));
        void *timer = (void *)(uintptr_t)load32(srv + 104);
        srv[54] = 2;
        if (bt_mesh_timer_submit(timer, timeout) == 0)
            srv[100] = 1;
    } else {
        uint16_t effective_mtu = load16(srv + 96);
        if (mtu < effective_mtu)
            effective_mtu = mtu;
        store16(srv + 108, effective_mtu);

        uint32_t blocks = 1;
        if (block_log != 32) {
            uint32_t numerator = uint_to_float_bits(size);
            uint32_t denominator =
                int_to_float_bits((int32_t)(UINT32_C(1) << block_log));
            blocks = (uint32_t)ceil_float_bits(
                divide_float_bits(numerator, denominator));
            effective_mtu = load16(srv + 108);
        }
        store32(srv + 24, blocks);

        int32_t chunk_size = load16(srv + 88);
        if (chunk_size >= (int32_t)effective_mtu - 2)
            chunk_size = (uint16_t)((int32_t)effective_mtu - 3);

        int32_t chunk_count = load16(srv + 86);
        int32_t mtu_bits = ((int32_t)effective_mtu - 6) * 8;
        store16(srv + 110, (uint16_t)chunk_size);
        if (chunk_count > mtu_bits)
            chunk_count = mtu_bits;
        store16(srv + 112, (uint16_t)chunk_count);
        store32(srv + 116, (uint32_t)(mtu_bits - 104));

        int32_t capacity_log = chunk_capacity_log(srv);
        unsigned max_block_log = srv[85];
        if (capacity_log < (int32_t)max_block_log)
            max_block_log = (uint8_t)chunk_capacity_log(srv);

        uint32_t max_size = load32(srv + 116) << (max_block_log & 31u);
        uint32_t size_limit = load32(srv + 92);
        srv[120] = (uint8_t)max_block_log;
        if (max_size > size_limit)
            max_size = size_limit;
        store32(srv + 124, max_size);

        bt_mesh_lib_log_info("Transfer MTU Size %d", (unsigned)load16(srv + 108));
        bt_mesh_lib_log_info("Total Blocks %lu", load32(srv + 24));
        bt_mesh_lib_log_info("Transfer Max Chunk Size %d", (unsigned)load16(srv + 110));
        bt_mesh_lib_log_info("Transfer Max Total Chunks %d", (unsigned)load16(srv + 112));
        bt_mesh_lib_log_info("Transfer Max Total Blocks %lu", load32(srv + 116));
        bt_mesh_lib_log_info("Transfer Max Block Size Log 0x%02x", (unsigned)srv[120]);
        bt_mesh_lib_log_info("Transfer Max BLOB Size %lu", load32(srv + 124));

        if (size > load32(srv + 124)) {
            bt_mesh_lib_log_warn("Too large BLOB Size %lu", size);
            return send_status(srv, ctx, 7);
        }
        if (block_log > srv[120]) {
            bt_mesh_lib_log_warn("Too large Block Size Log 0x%02x", block_log);
            return send_status(srv, ctx, 2);
        }

        blocks = load32(srv + 24);
        if (blocks > load32(srv + 116)) {
            bt_mesh_lib_log_warn("Too large Total Blocks %lu", blocks);
            return send_status(srv, ctx, 5);
        }

        uint32_t block_bits = uint_to_float_bits(blocks);
        uint16_t bitmap_size = (uint16_t)ceil_float_bits(
            multiply_float_bits(block_bits, 0x3e000000u));
        store16(srv + 68, bitmap_size);
        void *bitmap = bt_mesh_ext_calloc(bitmap_size);
        store32(srv + 64, (uint32_t)(uintptr_t)bitmap);
        if (!bitmap) {
            bt_mesh_lib_log_warn("Out of memory for Blocks Not Received, len %d", (unsigned)load16(srv + 68));
            return send_status(srv, ctx, 9);
        }

        unsigned flags = srv[53];
        blocks = load32(srv + 24);
        srv[53] = (uint8_t)((flags & ~3u) | (mode & 3u));
        store32(srv + 12, size);
        srv[16] = (uint8_t)block_log;
        store16(srv + 78, mtu);
        srv[54] = 2;
        set_all_not_received(bitmap, blocks);

        uint32_t timeout = 10000u * (1u + load16(srv + 80));
        void *timer = (void *)(uintptr_t)load32(srv + 104);
        if (bt_mesh_timer_submit(timer, timeout) == 0)
            srv[100] = 1;
    }

    (void)send_status(srv, ctx, 0);
    unsigned config_value = bt_mesh_ext_config_get()[109];
    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    start_callback callback;
    memcpy(&callback, funcs + 740, sizeof callback);
    return callback(config_value, model, ctx);
}
