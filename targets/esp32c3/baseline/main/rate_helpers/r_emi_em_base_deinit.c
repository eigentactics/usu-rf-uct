/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_emi_em_base_deinit(void);

extern uint32_t emi_deinit_call_release(uint32_t address, void *target);
extern void emi_deinit_call_diagnostic(uint32_t index, uint32_t base,
                                      const char *file, uint32_t line,
                                      void *target);

static uint32_t emi_em_base_deinit_impl(uint32_t result)
    __asm__("emi_em_base_deinit_impl") __attribute__((used, noinline));

/*
 * The entry trampoline preserves incoming a0 when no release is called.
 * The release trampoline exposes the callback's raw post-call a0.
 */
__asm__(
    ".pushsection .text.r_emi_em_base_deinit,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl r_emi_em_base_deinit\n"
    ".type r_emi_em_base_deinit,@function\n"
    "r_emi_em_base_deinit:\n"
    "  tail emi_em_base_deinit_impl\n"
    ".size r_emi_em_base_deinit,.-r_emi_em_base_deinit\n"
    ".type emi_deinit_call_release,@function\n"
    "emi_deinit_call_release:\n"
    "  jr a1\n"
    ".size emi_deinit_call_release,.-emi_deinit_call_release\n"
    ".type emi_deinit_call_diagnostic,@function\n"
    "emi_deinit_call_diagnostic:\n"
    "  jr a4\n"
    ".size emi_deinit_call_diagnostic,.-emi_deinit_call_diagnostic\n"
    ".popsection\n"
);

static uint32_t emi_em_base_deinit_impl(uint32_t result)
{
    for (uint32_t index = 0; index < 56; ++index) {
        uintptr_t reg_addr = UINT32_C(0x60031204) + 4u * index;
        if (index >= 48)
            reg_addr += 28u;

        uint32_t base = *(volatile uint32_t *)reg_addr & UINT32_C(0x3ffff);
        if (base == 0)
            continue;

        uintptr_t bitmap_addr;
        uint32_t bit;
        if (index < 32) {
            bitmap_addr = UINT32_C(0x600312c4);
            bit = index;
        } else if (index < 48) {
            bitmap_addr = UINT32_C(0x600312c8);
            bit = index - 32u;
        } else {
            bitmap_addr = UINT32_C(0x60031300);
            bit = index - 48u;
        }

        volatile uint32_t *bitmap = (volatile uint32_t *)bitmap_addr;
        uint32_t mask = UINT32_C(1) << bit;
        if ((*bitmap & mask) == 0)
            emi_deinit_call_diagnostic(index, base, "emi.c", 91u,
                                       r_plf_funcs_p[4]);

        result = emi_deinit_call_release(UINT32_C(0x3fc00000) | (base << 2),
                                         r_osi_funcs_p[31]);

        /* Read again after the callbacks, then clear only this entry's bit. */
        *bitmap = *bitmap & ~mask;
    }

    return result;
}
