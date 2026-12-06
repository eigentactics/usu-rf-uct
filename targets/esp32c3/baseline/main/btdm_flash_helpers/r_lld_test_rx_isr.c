/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *volatile lld_test_env;
extern uintptr_t r_assert_err(uintptr_t, const char *, int);
extern uintptr_t r_lld_rxdesc_check_hack(uintptr_t);
extern void r_lld_rxdesc_free(uintptr_t);

/*
 * The disassembly does not include the contents of .LC0. The link must
 * resolve this reference to the original .LC0 data from lld_test.o;
 * if that label is object-local, it must be made visible to this unit.
 */
extern const char lld_test_assert_site[] __asm__("w59_lld_test_LC0");

uintptr_t r_lld_test_rx_isr(void)
{
    if (lld_test_env == 0)
        return r_assert_err(0, lld_test_assert_site, 492);

    for (;;) {
        uintptr_t desc = r_lld_rxdesc_check_hack(0);
        if (desc == 0)
            return desc;
        r_lld_rxdesc_free(desc);
    }
}
