/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4,
               "This translation unit requires RV32 ILP32.");
#if __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error "This translation unit requires little endian."
#endif

typedef unsigned char byte;
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern byte *volatile p_lld_env;
extern byte *volatile lld_sync_env[];
extern byte rwip_rf[];

extern byte *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_hex(uint32_t tag, uint32_t length,
                                   const void *data);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t value1,
                                  uint32_t value2);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern byte *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t size);
extern uint32_t r_lld_calc_aux_rx(void *aux, uint32_t rx_index,
                                  uint32_t aux_ptr);
extern void r_lld_sync_scan_dynamic_pti_process(void *env, uint32_t event);

/*
 * These two symbols are tail-call targets. The word return type forwards
 * their outgoing a0 without assuming it is a meaningful API result.
 */
extern uint32_t log_x1_raw(uint32_t tag, uint32_t value)
    __asm__("r_ble_log_internal_x1");
extern uint32_t msg_send_raw(void *msg) __asm__("r_ke_msg_send");

/* Use a non-builtin name to retain the external three-byte memcpy call. */
extern void *copy_external(void *dst, const void *src, size_t size)
    __asm__("memcpy");

/*
 * The listing does not include the contents of .LC0. Supply the original
 * string here if the assertion diagnostics must also match. No valid path
 * uses this string.
 */
#ifndef LLD_SYNC_ASSERT_FILE
#define LLD_SYNC_ASSERT_FILE "lld_sync.c"
#endif

static inline uint32_t load8(const void *p)
{
    return *(const volatile byte *)p;
}

static inline uint32_t load16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void store8(void *p, uint32_t value)
{
    *(volatile byte *)p = (byte)value;
}

static inline void store16(void *p, uint32_t value)
{
    *(volatile alias_u16 *)p = (uint16_t)value;
}

static inline void store32(void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static inline uint32_t rx_desc16(uint32_t offset)
{
    byte *base = r_emi_get_mem_addr_by_offset(0x1000u);
    return load16(base + offset);
}

static inline uint32_t clock_remainder(uint32_t clock, uint32_t period)
{
    if (period == 0u) {
        r_assert_err(0u, LLD_SYNC_ASSERT_FILE, 148u);
        /* RV32 REMU returns the dividend when the divisor is zero. */
        return clock;
    }
    return clock % period;
}

uint32_t r_lld_sync_process_pkt_rx_pkt_check(uint32_t sync_id,
                                             uint32_t chained)
{
    byte *lld = p_lld_env;
    uint32_t rx_index = load8(lld + 216);
    byte *env = lld_sync_env[sync_id];
    uint32_t desc = rx_index * 20u;
    uint32_t status = rx_desc16(desc + 2u);
    uint32_t payload_offset = rx_desc16(desc + 18u);

    if ((status & 0x603du) != 0u) {
        return log_x1_raw(0x20a5015au,
                          (rx_index << 24) | (sync_id << 16) | status);
    }

    uint32_t log_index = (rx_index << 8) | sync_id;
    (void)log_x1_raw(0x20a50157u, log_index);

    uint32_t header = rx_desc16(desc + 4u);
    byte *payload = r_emi_get_mem_addr_by_offset(payload_offset);
    r_ble_log_internal_hex(0x20a50158u, header >> 8, payload);

    if ((rx_desc16(desc + 4u) & 0x0fu) != 7u)
        r_assert_err(0u, LLD_SYNC_ASSERT_FILE, 469u);

    store32(env + 60, load32(env + 68));
    store8(env + 100, load8(env + 100) + 1u);
    if (chained == 0u)
        store8(env + 84, load8(env + 84) + 1u);

    uint32_t ext_len = rx_desc16(desc + 16u) & 0x3fu;
    if (ext_len >= (rx_desc16(desc + 4u) >> 8))
        r_assert_err(0u, LLD_SYNC_ASSERT_FILE, 484u);

    uint32_t ext_skip = ext_len != 0u ? ext_len - 1u : 0u;
    header = rx_desc16(desc + 4u);
    byte *msg = r_ke_msg_alloc(516u, 0u, 255u, 28u);

    store8(msg, sync_id);
    store16(msg + 8, load16(env + 74));

    uint32_t span = (byte)((header >> 8) - ext_len);
    uint32_t data_len = (byte)(span - 1u);

    if (load8(env + 87) == 0u) {
        store8(env + 87, 1u);
        store8(msg + 1, load8(env + 88));
        store8(msg + 2, load8(env + 89));

        uint32_t interval = load32(env + 64);
        uint32_t clock = load32(env + 68) >> 1;
        store16(msg + 4, interval >> 2);
        store16(msg + 6, clock_remainder(clock, interval >> 1));
        store8(msg + 10, load8(env + 90));

        r_ble_log_internal_x2(0x40050159u, load32(env + 68),
                             (chained << 16) | log_index);
    } else {
        uint32_t period = load32(env + 64) >> 1;
        uint32_t value = period;
        if (chained != 0u) {
            uint32_t clock = load32(env + 68) >> 1;
            value = clock_remainder(clock, period);
        }
        store16(msg + 6, value);
    }

    uint32_t flags = rx_desc16(desc + 16u);
    if (ext_len == 0u) {
        store16(env + 98, 0u);
    } else {
        uint32_t consumed = 0u;
        if ((flags & 0x0100u) != 0u)
            consumed += 6u;
        if ((flags & 0x0200u) != 0u)
            consumed += 6u;
        if ((flags & 0x0400u) != 0u)
            consumed += 1u;
        if ((flags & 0x0800u) != 0u)
            consumed += 2u;

        if ((flags & 0x1000u) != 0u) {
            /* The over-the-air field has three bytes; byte 3 is padding. */
            uint32_t aux_ptr = 0u;
            byte *src = r_emi_get_mem_addr_by_offset(
                (uint16_t)(payload_offset + consumed));
            (void)copy_external(&aux_ptr, src, 3u);

            uint32_t state;
            uint32_t aux_mode;
            if ((rx_desc16(desc + 2u) & 0x0200u) != 0u) {
                state = 1u;
                aux_mode = 2u;
            } else if (load8(env + 84) <= 6u &&
                       r_lld_calc_aux_rx(env + 36, rx_index, aux_ptr) != 0u) {
                state = 1u;
                aux_mode = 1u;
            } else {
                state = 2u;
                aux_mode = 0u;
            }

            store8(env + 99, aux_mode);
            store8(env + 98, state);
            consumed += 3u;
        } else {
            store16(env + 98, 0u);
        }

        if ((flags & 0x2000u) != 0u)
            consumed += 18u;
        if ((flags & 0x4000u) != 0u) {
            byte *src = r_emi_get_mem_addr_by_offset(
                (uint16_t)(payload_offset + consumed));
            uint32_t tx_power = load8(src);
            consumed += 1u;
            store8(msg + 11, tx_power);
        }

        if (chained != 0u) {
            store8(msg + 25, ext_len - 1u - (byte)consumed);
            store8(msg + 26, consumed);
        } else {
            store8(msg + 25, 0u);
            store8(msg + 26, 0u);
        }
    }

    typedef uint32_t (*rf_convert_fn)(uint32_t);
    rf_convert_fn rf_convert =
        (rf_convert_fn)(uintptr_t)load32(rwip_rf + 32);
    uint32_t rf_raw = rx_desc16(desc + 6u) & 0xffu;
    store8(msg + 12, rf_convert(rf_raw));

    uint32_t total = (uint16_t)(load16(env + 82) + data_len);
    store16(env + 82, total);
    if (total > 1650u) {
        data_len = (byte)(span + 113u - total);
        store16(env + 98, 2u);
    }

    store8(msg + 14, data_len);
    store8(msg + 13, load8(env + 98));

    if (data_len != 0u || load8(msg + 25) != 0u) {
        store16(msg + 16, payload_offset);
        payload = r_emi_get_mem_addr_by_offset(payload_offset);
        lld = p_lld_env;
        store32(msg + 20, (uintptr_t)payload);
        store8(msg + 24, ext_skip);

        uint32_t current_index = load8(lld + 216);
        byte *base = r_emi_get_mem_addr_by_offset(0x1000u);
        store16(base + current_index * 20u + 18u, 0u);
    }

    uint32_t state = load8(msg + 13);
    if (state == 0u)
        r_lld_sync_scan_dynamic_pti_process(env, 3u);
    else if (state == 2u)
        r_lld_sync_scan_dynamic_pti_process(env, 2u);

    return msg_send_raw(msg);
}
