/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char **lld_scan_env;
extern const uint16_t lld_scan_max_aux_dur_tab[];
extern const unsigned char sdk_cfg_priv_opts[];
extern const unsigned char rwip_priority[];

extern uint32_t r_lld_scan_try_sched_eco(uint32_t, uint32_t, uint32_t);
extern void r_sch_slice_bg_remove(uint32_t);
extern uint32_t r_sch_arb_insert(void *);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_lld_scan_trunc_ind(uint32_t);

/* On success the original returns with the logger's a0 unchanged. */
extern uint32_t r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);

/* The listing does not include the contents of .LC0. Override this literal
   with the archive's string if assertion diagnostics must match exactly. */
#ifndef LLD_SCAN_ASSERT_FILE
#define LLD_SCAN_ASSERT_FILE "lld_scan.c"
#endif

typedef uint16_t scan_u16 __attribute__((__may_alias__));
typedef uint32_t scan_u32 __attribute__((__may_alias__));

static inline uint8_t scan_read8(uintptr_t addr)
{
    return *(const volatile unsigned char *)addr;
}

static inline uint16_t scan_read16(uintptr_t addr)
{
    return *(const volatile scan_u16 *)addr;
}

static inline uint32_t scan_read32(uintptr_t addr)
{
    return *(const volatile scan_u32 *)addr;
}

static inline void scan_write8(uintptr_t addr, uint8_t value)
{
    *(volatile unsigned char *)addr = value;
}

static inline void scan_write16(uintptr_t addr, uint16_t value)
{
    *(volatile scan_u16 *)addr = value;
}

static inline void scan_write32(uintptr_t addr, uint32_t value)
{
    *(volatile scan_u32 *)addr = value;
}

static inline uintptr_t scan_emi_addr(uint32_t offset)
{
    return r_emi_get_mem_addr_by_offset(1024u) + offset;
}

static inline void scan_emi_update16(uint32_t offset, uint16_t keep_mask,
                                     uint32_t bits)
{
    uint16_t old = scan_read16(scan_emi_addr(offset));
    scan_write16(scan_emi_addr(offset), (uint16_t)((old & keep_mask) | bits));
}

uint32_t r_lld_scan_sched(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    uintptr_t env = (uintptr_t)lld_scan_env[index];
    uint8_t state = scan_read8(env + 62u);
    uint32_t slot = scan_read8(env + 56u);

    if (state != 1u)
        return r_lld_scan_try_sched_eco(index, arg1, arg2);

    r_sch_slice_bg_remove(0u);

    uint32_t clock = scan_read32(env + 72u);
    uint32_t phy = scan_read8(env + 85u);
    scan_write32(env + 4u, clock);
    uint32_t fine = scan_read32(env + 76u);
    uint8_t priority = scan_read8(env + 22u);
    scan_write32(env + 8u, fine);

    uintptr_t aux_table = (uintptr_t)lld_scan_max_aux_dur_tab;
    uint32_t aux = scan_read16(aux_table + 2u * phy);
    uint32_t window = scan_read32(env + 80u);
    uint32_t extra = scan_read16((uintptr_t)sdk_cfg_priv_opts + 50u);
    scan_write32(env + 16u, 2u * (window + aux) + extra);

    uint8_t min_priority = scan_read8((uintptr_t)rwip_priority + 2u);
    uint8_t priority_flags = scan_read8((uintptr_t)rwip_priority + 3u);
    scan_write8(env + 22u, priority < min_priority ? min_priority : priority);
    scan_write16(env + 20u, (uint16_t)(0x2000u | (priority_flags & 15u)));

    uint32_t inserted = r_sch_arb_insert((void *)env) == 0u;
    if (inserted) {
        phy = scan_read8(env + 85u);
        window = scan_read32(env + 80u);
        uint32_t phy_bits = phy << 4;
        if ((phy_bits & ~UINT32_C(0x30)) != 0u)
            r_assert_err(0u, LLD_SCAN_ASSERT_FILE, 447u);

        uint32_t record = slot * 90u;
        scan_emi_update16(record + 4u, 0xffcfu, phy_bits);

        aux = scan_read16(aux_table + 2u * phy);
        uint32_t rounded_window = window + 624u;
        uint8_t total_slots = (uint8_t)((rounded_window + aux) / 625u);
        scan_write16(scan_emi_addr(record + 32u), total_slots);

        uint16_t allowance = (uint16_t)(1650u - scan_read16(env + 54u));
        if ((allowance & 0xf800u) != 0u)
            r_assert_err(0u, LLD_SCAN_ASSERT_FILE, 1728u);
        scan_emi_update16(record + 40u, 0xf800u, allowance);

        uint16_t window_field;
        if (window < 0x4000u)
            window_field = (uint16_t)((window + 1u) >> 1);
        else
            window_field = (uint16_t)(0x8000u |
                                      (uint8_t)(rounded_window / 625u));
        scan_write16(scan_emi_addr(record + 26u), window_field);

        uint32_t field = (uint32_t)scan_read8(env + 84u) << 10;
        if ((field & 0x30000u) != 0u)
            r_assert_err(0u, LLD_SCAN_ASSERT_FILE, 1589u);
        scan_emi_update16(record + 38u, 0x03ffu, field);

        if (scan_read8(env + 111u) != 255u)
            scan_write16(scan_emi_addr(record + 20u), 0u);

        if (scan_read8(env + 61u) == 3u && scan_read8(env + 57u) == 1u)
            scan_emi_update16(record, 0xffe0u, 10u);

        scan_write8(env + 67u, 0u);
    } else if (scan_read8(env + 61u) == 3u) {
        uintptr_t opts = (uintptr_t)r_sdk_config_get_opts_ext();
        if (scan_read8(opts + 24u) == 0u)
            r_assert_err(0u, LLD_SCAN_ASSERT_FILE, 2432u);

        r_ble_log_internal_x1(0x40410149u, index);
        r_lld_scan_trunc_ind(index);
        scan_write8(env + 62u, 0u);
        scan_write8(env + 61u, 0u);
    }

    uint32_t mode = scan_read8(env + 61u);
    priority = scan_read8(env + 22u);
    clock = scan_read32(env + 4u);
    fine = scan_read32(env + 8u);
    uint32_t duration = scan_read32(env + 16u);

    uint32_t timestamp = (uint32_t)(((uint64_t)clock * 625u + fine) >> 1);
    uint32_t detail = ((uint32_t)priority << 24) | (mode << 16) |
                      (inserted << 8) | index;
    uint32_t log_result =
        r_ble_log_internal_x3(0x4041014au, timestamp, duration, detail);

    if (inserted)
        return log_result;
    return r_lld_scan_try_sched_eco(index, arg1, arg2);
}
