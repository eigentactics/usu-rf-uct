/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind lld_scan_eof_eco_anchor3 to the original lld_scan.o .LANCHOR3
 * address when linking the replacement. .LANCHOR3 is object-local, so it
 * must be exposed through an alias; allocating a new array is not equivalent.
 */
extern volatile uint8_t lld_scan_eof_eco_anchor3[] __asm__("w59_lld_scan_LANCHOR3");

/* These declarations describe the RV32 register-level call interfaces. */
extern volatile uintptr_t lld_scan_env;
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uint32_t r_lld_scan_frm_eof_isr(uint32_t arg0, uint32_t arg1,
                                     uint32_t arg2);
extern uint32_t r_lld_ext_scan_dynamic_pti_reset(uintptr_t scan);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_lld_scan_frm_eof_isr_eco(uint32_t index, uint32_t arg1,
                                   uint32_t arg2)
{
    lld_scan_eof_eco_anchor3[index] = 0;

    const uint32_t slot_offset = index << 2;
    uintptr_t env = lld_scan_env;
    uint32_t handle = 255;
    uint32_t low_bits = 0;

    if (env != 0) {
        uintptr_t scan = *(const volatile alias_u32 *)(env + slot_offset);
        if (scan != 0)
            handle = *(const volatile uint8_t *)(scan + 56u);
    }

    if (handle != 255) {
        uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
        low_bits = *(const volatile alias_u16 *)(base + 90u * handle) & 31u;
    }

    r_ble_log_internal_x1(UINT32_C(0x4041013d), (handle << 16) | low_bits);
    uint32_t result = r_lld_scan_frm_eof_isr(index, arg1, arg2);

    env = lld_scan_env;
    if (env == 0)
        return result;

    /* The post-call slot load overwrites a0 even if no reset follows. */
    uintptr_t scan = *(const volatile alias_u32 *)(env + slot_offset);
    if (scan != 0 && *(const volatile uint8_t *)(env + 23u) != 0)
        return r_lld_ext_scan_dynamic_pti_reset(scan);

    return (uint32_t)scan;
}
