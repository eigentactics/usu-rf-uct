/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *volatile lld_rpa_renew_env;

extern void r_ble_log_internal_x1(uint32_t id, uint32_t value);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_sch_arb_remove(void *event, uint32_t flag);

/* Preserve the raw RV32 a0 result, irrespective of the source-level API. */
extern uintptr_t r_ke_free(void *ptr);
extern uintptr_t r_assert_err(uint32_t condition, const char *site,
                              uint32_t line);

/*
 * The disassembly does not include the contents of .LC0. If it is local
 * to lld.o, set LLD_RPA_RENEW_LC0_SYMBOL to the assembler name of a
 * link-visible alias for the original object.
 */
#ifndef LLD_RPA_RENEW_LC0_SYMBOL
#define LLD_RPA_RENEW_LC0_SYMBOL "w59_lld_LC0"
#endif
extern const char lld_rpa_renew_assert_site[]
    __asm__(LLD_RPA_RENEW_LC0_SYMBOL);

static volatile uint16_t *renew_entry_word(uint32_t displacement)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(0x0c60u);
    return (volatile uint16_t *)(base + displacement);
}

uintptr_t r_lld_rpa_renew_instant_cbk(void)
{
    void *env = lld_rpa_renew_env;

    if (env == 0)
        return r_assert_err(0u, lld_rpa_renew_assert_site, 1137u);

    uint32_t log_value;
    memcpy(&log_value, (const unsigned char *)env + 4, sizeof log_value);
    r_ble_log_internal_x1(0x202800cau, log_value);

    for (uint32_t displacement = 0; displacement != 520u;
         displacement += 52u) {
        if ((*renew_entry_word(displacement) & 0x8000u) == 0)
            continue;

        uint16_t bit6_source = *renew_entry_word(displacement);
        uint16_t bit2_source = *renew_entry_word(displacement);
        uint16_t current = *renew_entry_word(displacement);

        uint16_t updated = (uint16_t)((current & 0xffbfu) |
                                    ((bit6_source & 0x0020u) << 1));
        *renew_entry_word(displacement) = updated;

        current = *renew_entry_word(displacement);
        updated = (uint16_t)((current & 0xfffbu) |
                            ((bit2_source & 0x0002u) << 1));
        *renew_entry_word(displacement) = updated;
    }

    r_sch_arb_remove(env, 1u);
    uintptr_t result = r_ke_free(lld_rpa_renew_env);
    lld_rpa_renew_env = 0;
    return result;
}
