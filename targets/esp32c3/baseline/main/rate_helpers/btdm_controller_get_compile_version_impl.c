/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "btdm/variant.h"

#if BTDM_FLASH_VARIANT
/* The flash build returns arch_main.o's own .LC0 ("51d9dfd"), exported by
   the member rewrite, so callers see the retail pointer, not a copy. */
extern const char btdm_compile_version_lc0[] __asm__("w59_arch_main_LC0");
#endif

uint32_t btdm_controller_get_compile_version_impl(void)
{
    /* Retail .LC0 of arch_main.o (both controller archives): the controller
       library commit, not a file name. */
#if BTDM_FLASH_VARIANT
    return (uint32_t)(uintptr_t)btdm_compile_version_lc0;
#else
    return (uint32_t)(uintptr_t)"51d9dfd";
#endif
}
