/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile lld_test_env;

extern void *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x1(uint32_t id, uint32_t value);
extern void r_sch_arb_remove(void *element, uint32_t flag);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                            uint16_t length);
extern void r_ke_msg_send(void *param);
extern void r_assert_err(const char *condition, const char *file, uint32_t line);
/* .LC0 of lld_test.o (the source file name), exported by the archive rewrite. */
extern const char lld_test_assert_file[] __asm__("w59_lld_test_LC0");

/* Forward the tail callee's a0 value without assuming a source-level
   return type for either ROM routine. */
extern uintptr_t r_lld_test_cleanup(uint32_t flag);
extern uintptr_t r_lld_test_frm_isr(uintptr_t arg0, uintptr_t arg1);

uintptr_t r_lld_test_frm_isr_hack(uintptr_t arg0, uintptr_t arg1)
{
    if (lld_test_env == 0)
        r_assert_err(0, lld_test_assert_file, 153);
    const volatile uint8_t *env = lld_test_env;

    const volatile uint16_t *em = r_emi_get_mem_addr_by_offset(1024);
    uint32_t log_value = *em & UINT32_C(31);
    r_ble_log_internal_x1(UINT32_C(0x40260164), log_value);

    *(volatile uint32_t *)(uintptr_t)UINT32_C(0x600310d0) = 0;

    if (env[42] == 2 && env[38] == 1) {
        r_sch_arb_remove((void *)env, 1);

        uint8_t *msg = r_ke_msg_alloc(522, 0, 255, 4);
        *(volatile uint8_t *)msg = 0;

        const volatile uint8_t *base = r_emi_get_mem_addr_by_offset(1024);
        uint16_t value = *(const volatile uint16_t *)(base + 68);
        *(volatile uint16_t *)(msg + 2) = value;
        r_ke_msg_send(msg);

        return r_lld_test_cleanup(1);
    }

    return r_lld_test_frm_isr(arg0, arg1);
}
