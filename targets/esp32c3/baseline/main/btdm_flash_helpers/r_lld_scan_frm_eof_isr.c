/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Declarations describe the RV32 register interface. */
extern volatile uint8_t * volatile * volatile lld_scan_env;

extern void r_sch_arb_remove(volatile uint8_t *element, uint32_t flag);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern const volatile uint8_t *r_sdk_config_get_opts_ext(void);
extern void r_assert_err(uint32_t value, const char *file, uint32_t line);
extern uint32_t r_assert_param(uint32_t value, uintptr_t context,
                               const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t code, uint32_t value);
extern void r_lld_scan_trunc_ind(uint32_t index);
extern void r_lld_scan_process_pkt_rx_hack(uint32_t index);
extern uint32_t r_lld_rxdesc_check_hack(uint32_t slot);
extern void r_lld_rxdesc_free(uint32_t descriptor);
extern uint32_t r_lld_scan_end(uint32_t value);
extern uint32_t r_lld_scan_sched(uint32_t index, uint32_t arg1, uint32_t arg2);

/*
 * The listing supplies the relocation to .LC0, not its contents.
 * A separate-object build must export the original .LC0 or bind
 * LLD_SCAN_ASSERT_FILE_SYMBOL to a link-visible alias for that object.
 */
#ifndef LLD_SCAN_ASSERT_FILE_SYMBOL
#define LLD_SCAN_ASSERT_FILE_SYMBOL "w59_lld_scan_LC0"
#endif
extern const char scan_assert_file[] __asm__(LLD_SCAN_ASSERT_FILE_SYMBOL);

static void scan_report_truncation(uint32_t index, uint32_t line,
                                   uint32_t log_code)
{
    if (r_sdk_config_get_opts_ext()[24] == 0)
        r_assert_err(0, scan_assert_file, line);

    r_ble_log_internal_x1(log_code, index);
    r_lld_scan_trunc_ind(index);
}

uint32_t r_lld_scan_frm_eof_isr(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    volatile uint8_t * volatile *env = lld_scan_env;
    if (env == 0)
        return r_assert_param(index, 0, scan_assert_file, 0x9f7);

    volatile uint8_t *scan = env[index];
    if (scan == 0)
        return r_assert_param(index, (uintptr_t)env, scan_assert_file, 0x9f7);

    uint8_t old_state = scan[60];
    scan[60] = 0;
    uint32_t slot = scan[56];

    if (old_state == 2) {
        uint32_t descriptor;
        while ((descriptor = r_lld_rxdesc_check_hack(slot)) != 0)
            r_lld_rxdesc_free(descriptor);

        return r_lld_scan_end(0);
    }

    r_sch_arb_remove(scan, 1);

    uintptr_t offset = 90u * slot + 24u;
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
    if ((*(volatile uint16_t *)(base + offset) & 0x0400u) != 0) {
        base = r_emi_get_mem_addr_by_offset(1024);
        uint16_t value = *(volatile uint16_t *)(base + offset);
        base = r_emi_get_mem_addr_by_offset(1024);
        *(volatile uint16_t *)(base + offset) = (uint16_t)(value & 0xfbffu);

        if (scan[61] == 3)
            scan_report_truncation(index, 0x9cb, 0x4041014bu);

        scan[62] = 0;
        scan[61] = 0;
    }

    r_lld_scan_process_pkt_rx_hack(index);

    uint8_t status = scan[62];
    uint8_t phase = scan[61];
    if (status == 2 || (scan[67] == 0 && status == 1)) {
        if (phase == 3)
            scan_report_truncation(index, 0x9e0, 0x4041014cu);

        scan[62] = 0;
        scan[61] = 0;
    } else if (phase == 2) {
        scan[61] = 0;
    }

    return r_lld_scan_sched(index, arg1, arg2);
}
