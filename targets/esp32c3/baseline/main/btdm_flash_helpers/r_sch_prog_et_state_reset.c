/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind these names to the original relocation targets. If the targets are
 * local to sch_prog.o, export aliases for them and override the corresponding
 * RESET_*_SYMBOL definitions with the alias names. The disassembly does not
 * supply the contents of the two string targets.
 */
#ifndef RESET_FLAG_SYMBOL
#define RESET_FLAG_SYMBOL "w59_sch_prog_LANCHOR1"
#endif
#ifndef RESET_FORMAT_SYMBOL
#define RESET_FORMAT_SYMBOL "w59_sch_prog_LANCHOR3"
#endif
#ifndef RESET_ASSERT_SYMBOL
#define RESET_ASSERT_SYMBOL "w59_sch_prog_LC0"
#endif

extern volatile uint8_t reset_flag __asm__(RESET_FLAG_SYMBOL);
extern const char reset_format[] __asm__(RESET_FORMAT_SYMBOL);
extern const char reset_assert_text[] __asm__(RESET_ASSERT_SYMBOL);

extern volatile uint8_t sch_prog_env[];
extern volatile int32_t g_bt_plf_log_level;

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern int ets_printf(const char *format, ...);

/* These declarations capture the raw RV32 a0 value left by each call. */
extern uintptr_t skip_isr_a0(uint32_t arg)
    __asm__("r_sch_prog_skip_isr");
extern uintptr_t end_isr_a0(uint32_t arg)
    __asm__("r_sch_prog_end_isr_handler");
extern uintptr_t assert_param_a0(uint32_t arg0, uint32_t arg1,
                                 const char *text, uint32_t line)
    __asm__("r_assert_param");

typedef uint16_t emi_halfword __attribute__((__may_alias__));

static uint16_t read_entry(uintptr_t offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(0);
    return *(volatile emi_halfword *)(base + offset);
}

/*
 * The disassembly does not establish a C prototype. At the register level
 * the routine returns with either the incoming a0 or the last handler's a0.
 */
uintptr_t r_sch_prog_et_state_reset(uintptr_t a0)
{
    if (reset_flag == 0)
        return a0;

    while (sch_prog_env[258] != 0) {
        unsigned index = sch_prog_env[256];
        uintptr_t offset = (uintptr_t)index << 4;
        unsigned state = (read_entry(offset) >> 3) & 7u;

        if (g_bt_plf_log_level > 1) {
            unsigned logged_state = (read_entry(offset) >> 3) & 7u;
            ets_printf(reset_format, (int)index, (int)logged_state);
        }

        if (state == 7u) {
            a0 = assert_param_a0(index, 7, reset_assert_text, 308);
            continue;
        }

        if (state <= 2u) {
            uint16_t old = read_entry(offset);
            uintptr_t base = r_emi_get_mem_addr_by_offset(0);
            unsigned replacement = state == 2u ? 0x20u : 0x30u;

            *(volatile emi_halfword *)(base + offset) =
                (uint16_t)((old & ~0x38u) | replacement);
        }

        if (state < 2u || state == 6u)
            a0 = skip_isr_a0(255);
        else
            a0 = end_isr_a0(255);
    }

    reset_flag = 0;
    return a0;
}
