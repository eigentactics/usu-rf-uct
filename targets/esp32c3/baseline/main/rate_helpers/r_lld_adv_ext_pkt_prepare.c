/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

/* Use a non-builtin C name so both memcpy calls remain external calls. */
extern void *adv_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t adv_u16 __attribute__((__may_alias__));
typedef uint32_t adv_u32 __attribute__((__may_alias__));

static inline uint8_t load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t load16(const void *p)
{
    return *(const volatile adv_u16 *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const volatile adv_u32 *)p;
}

static inline void store8(void *p, uint8_t x)
{
    *(volatile uint8_t *)p = x;
}

static inline void store16(void *p, uint16_t x)
{
    *(volatile adv_u16 *)p = x;
}

static inline void store32(void *p, uint32_t x)
{
    *(volatile adv_u32 *)p = x;
}

typedef uint8_t *(*map_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*sync_fn)(uint32_t, uint8_t *, uint8_t *, uint8_t *);
typedef int32_t (*power_adjust_fn)(void);
typedef uint32_t (*finish_fn)(uint32_t, uint32_t, uint32_t,
                              uint32_t, uint32_t, uint32_t,
                              void *, uint32_t, uint32_t,
                              uint32_t, uint32_t);

static inline uint8_t *map_offset(uint32_t offset)
{
    return ((map_fn)r_plf_funcs_p[188 / 4])(offset);
}

/*
 * The supplied seven-argument prototype does not match the disassembly.
 * The entry reads a7 and five incoming stack slots, so this definition
 * uses the observed 13-argument RV32 ABI. Callers must use this signature.
 */
uint32_t r_lld_adv_ext_pkt_prepare(
    uint32_t adv_id, uint32_t descriptor, uint32_t arg2, uint32_t mode,
    uint32_t adv_addr, uint32_t target_addr, uint32_t adi, uint32_t aux_ptr,
    uint32_t sync_arg, uint32_t power_arg, void *payload_offset,
    uint32_t finish_arg, void *remaining)
{
    uint8_t *env = (uint8_t *)(uintptr_t)
        load32(lld_adv_env + (adv_id << 2));
    const uint8_t sync_info = (uint8_t)sync_arg;
    const uint8_t tx_power = (uint8_t)power_arg;
    const uint32_t desc_offset = descriptor * UINT32_C(14);
    uint8_t *base = map_offset(0x1400);
    const uint16_t old_control = load16(base + desc_offset);

    base = map_offset(0x1400);
    store16(base + desc_offset, (uint16_t)(old_control & 0x8000u));

    const uint32_t adv_addr_len = adv_addr ? 6u : 0u;
    const uint32_t addr_len = adv_addr_len + (target_addr ? 6u : 0u);
    uint8_t field_offset = (uint8_t)(addr_len + (adi ? 2u : 0u));
    uint8_t ext_len = field_offset;

    if (aux_ptr)
        ext_len = (uint8_t)(ext_len + 3u);
    if (sync_info)
        ext_len = (uint8_t)(ext_len + 18u);
    if (tx_power)
        ext_len = (uint8_t)(ext_len + 1u);
    if (ext_len)
        ext_len = (uint8_t)(ext_len + 1u);

    if ((uint32_t)load16(remaining) + ext_len > 254u && !aux_ptr) {
        ext_len = (uint8_t)((ext_len ? ext_len : 1u) + 3u);
        aux_ptr = 1;
    }

    if (target_addr) {
        uint16_t offset = (uint16_t)(load16(payload_offset) + adv_addr_len);
        uint8_t *dst = map_offset(offset);
        adv_copy(dst, env + 44, 6);
    }

    if (adi) {
        uint16_t offset = (uint16_t)(load16(payload_offset) + addr_len);
        uint8_t *dst = map_offset(offset);
        store8(dst, load8(env + 118));
        store8(dst + 1, load8(env + 119));
    }

    if (aux_ptr)
        field_offset = (uint8_t)(field_offset + 3u);

    if (sync_info) {
        _Alignas(4) uint8_t info[18];
        const uint8_t *lld = p_lld_env;

        store32(info, 0);
        uint8_t sync_id = load8(env + 136);
        uint8_t sca = load8(lld + 214);
        uint32_t interval = load32(env + 104);
        store16(info + 2, (uint16_t)interval);
        sync_fn fill_sync = (sync_fn)r_ip_funcs_p[764 / 4];
        store32(info + 4, 0);
        store32(info + 8, 0);
        store32(info + 12, 0);
        store16(info + 16, 0);
        fill_sync(sync_id, info + 9, info + 13, info + 4);

        uint8_t channel_bits = load8(info + 8);
        uint16_t offset = (uint16_t)(load16(payload_offset) + field_offset);
        store8(info + 8, (uint8_t)((channel_bits & 31u) |
                                   ((uint32_t)sca << 5)));
        uint8_t *dst = map_offset(offset);
        adv_copy(dst, info, sizeof info);
        field_offset = (uint8_t)(field_offset + sizeof info);
    }

    if (tx_power) {
        power_adjust_fn adjust = (power_adjust_fn)r_ip_funcs_p[1272 / 4];
        uint8_t nominal = load8(env + 141);
        uint8_t power = (uint8_t)((int32_t)nominal + adjust() / 10);
        uint16_t offset = (uint16_t)(load16(payload_offset) + field_offset);
        uint8_t *dst = map_offset(offset);
        store8(dst, power);
        field_offset = (uint8_t)(field_offset + 1u);
    }

    uint16_t left = load16(remaining);
    uint8_t data_len = 0;
    if (left != 0) {
        data_len = (uint8_t)(254u - ext_len);
        if (left < data_len)
            data_len = (uint8_t)left;
        store16(remaining, (uint16_t)(left - data_len));
    }

    const uint32_t mode_bits = mode << 6;
    if (mode_bits & ~UINT32_C(0xc0))
        ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", 500);

    const uint16_t header = (uint16_t)(
        ((uint32_t)tx_power << 14) | mode_bits |
        ((uint32_t)sync_info << 13) | (adi << 11) |
        (target_addr << 9) | (adv_addr << 8) | ext_len | (aux_ptr << 12));

    base = map_offset(0x1400);
    store16(base + desc_offset + 6u, header);

    return ((finish_fn)r_ip_funcs_p[1896 / 4])(
        adv_id, descriptor, arg2, adv_addr, target_addr, aux_ptr,
        payload_offset, finish_arg, ext_len, data_len, field_offset);
}
