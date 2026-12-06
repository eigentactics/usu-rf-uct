/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t r_lld_init_start(void *params);
extern void r_ble_log_internal_x2(uintptr_t log_address, uint32_t arg1,
                                uint32_t arg2);
extern uint8_t *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
/* .LC0 of lld_init.o ("lld_init.c"), exported by the archive rewrite. */
extern const char lld_init_hook_assert_file[] __asm__("w59_lld_init_LC0");
extern uintptr_t r_sdk_config_get_opts_ext(void);
extern uint32_t llm_csa_get(void);
extern void lld_rpa_renew_start(uint32_t own_addr_type);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);

/*
 * r_lld_init_start_hook for mode 0 (retail: the local cold tail
 * r_lld_init_start_hook.part.0, which the archive rewrite removes).
 */
static void init_start_hook(const void *params)
{
    const volatile unsigned char *p = params;
    uint8_t desc = (uint8_t)(9u * p[19]);
    uint32_t off = 14u * desc + 2u;
    const volatile unsigned char *opts =
        (const volatile unsigned char *)(uintptr_t)r_sdk_config_get_opts_ext();

    if (opts[24] == 0) {
        uint16_t v = *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off);
        *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off) =
            (uint16_t)(v & ~0x20u);
    }

    uint32_t csa = llm_csa_get();
    if (csa != 0) {
        uint32_t bits = (uint32_t)(uint8_t)(csa - 1u) << 5;
        if ((bits & ~0x20u) != 0)
            r_assert_err(0, lld_init_hook_assert_file, 354);
        uint16_t v = *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off);
        *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off) =
            (uint16_t)((v & ~0x20u) | bits);
    }

    lld_rpa_renew_start(p[20]);
    uint16_t word = *(volatile uint16_t *)(r_emi_get_mem_addr_by_offset(0x1400u) + off);
    r_ble_log_internal_x1(0x40020121u, ((uint32_t)desc << 16) | word);
}

uint32_t r_lld_init_start_hack(void *params)
{
    uint32_t result = r_lld_init_start(params);
    init_start_hook(params);

    const volatile unsigned char *bytes = params;
    uint32_t byte17 = bytes[17];
    uint32_t byte19 = bytes[19];
    uint32_t byte18 = bytes[18];

    r_ble_log_internal_x2((uintptr_t)0x40020122u, byte18,
                         (result << 16) | (byte17 << 8) | byte19);
    return result;
}
