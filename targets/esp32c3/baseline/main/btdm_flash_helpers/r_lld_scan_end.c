/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes of .LC0. Export that constant
 * from lld_scan.o as r_lld_scan_end_lc0, or supply its exact contents under
 * that name. It is used by the assertion path.
 */
extern const char r_lld_scan_end_lc0[] __asm__("w59_lld_scan_LC0");

extern uint8_t *volatile lld_scan_env;

extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_lld_ext_scan_dynamic_pti_process_eco(void *, bool);
extern bool r_sch_arb_remove(void *, bool);
extern void r_sch_slice_bg_remove(uint8_t);
extern const volatile uint8_t *r_sdk_config_get_opts_ext(void);
extern void r_assert_err(const char *, const char *, int);
extern void r_lld_scan_trunc_ind(uint8_t);
extern void r_ke_free(void *);
extern void *r_ke_msg_alloc(uint16_t, uint16_t, uint16_t, uint16_t);
extern void r_ke_msg_send(void *);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint16_t scan_halfword_t __attribute__((__may_alias__));

void r_lld_scan_end(void)
{
    for (uint32_t i = 0; i < 2; ++i) {
        volatile uint8_t *env = lld_scan_env;
        const unsigned slot_offset = 4u * i;
        uint8_t *scan = (uint8_t *)(uintptr_t)
            *(volatile scan_word_t *)(env + slot_offset);

        if (scan == 0)
            continue;

        volatile uint8_t *bytes = scan;
        uint32_t state = bytes[60];
        uint32_t log_word = *(volatile scan_word_t *)(bytes + 36);
        r_ble_log_internal_x2(UINT32_C(0x40010143), log_word,
                             (state << 8) | i);
        r_lld_ext_scan_dynamic_pti_process_eco(scan, true);

        state = bytes[60];
        if (state == 0) {
            r_sch_arb_remove(scan, false);
            r_sch_slice_bg_remove(0);

            if (bytes[61] == 3) {
                const volatile uint8_t *opts = r_sdk_config_get_opts_ext();
                if (opts[24] == 0)
                    r_assert_err(0, r_lld_scan_end_lc0, 1258);

                r_ble_log_internal_x1(UINT32_C(0x40410144), i);
                r_lld_scan_trunc_ind((uint8_t)i);
            }

            env = lld_scan_env;
            r_ke_free((void *)(uintptr_t)
                      *(volatile scan_word_t *)(env + slot_offset));

            env = lld_scan_env;
            *(volatile scan_word_t *)(env + slot_offset) = 0;
            env[12] = (uint8_t)(env[12] & ~(UINT32_C(1) << i));
        } else if (state == 1) {
            uint32_t index = bytes[56];
            uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
            *(volatile scan_halfword_t *)(base + 90u * index + 32u) = 1;

            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);
            uint32_t value = *reg;
            *reg = (value & UINT32_C(0xfeffffff)) | UINT32_C(0x01000000);
            bytes[60] = 2;
        }
    }

    volatile uint8_t *env = lld_scan_env;
    if (env[12] == 0) {
        void *msg = r_ke_msg_alloc(518, 0, 255, 2);
        env = lld_scan_env;
        uint8_t value = env[13];

        volatile uint8_t *payload = msg;
        payload[0] = 0;
        payload[1] = value;
        r_ke_msg_send(msg);
        r_ke_free(lld_scan_env);
        lld_scan_env = 0;
    }
}
