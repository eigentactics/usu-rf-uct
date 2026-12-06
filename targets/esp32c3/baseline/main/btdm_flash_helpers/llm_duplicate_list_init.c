/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* If linked separately from llm.o, expose its .LANCHOR0 storage to
   this translation unit under the same assembler name. */
extern unsigned char *volatile llm_duplicate_env __asm__("w59_llm_LANCHOR0");

extern uint32_t sdk_config_get_mask(void);
extern uint32_t r_co_list_size(void *list);
extern void llm_util_flush_list(void *list);
extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern void r_co_list_init(void *list);
extern uint32_t r_ble_log_internal_x2(uint32_t tag, uint32_t arg1,
                                     uint32_t arg2);

uint32_t llm_duplicate_list_init(void)
{
    unsigned char *const env = llm_duplicate_env;
    volatile unsigned char *const bytes = env;

    if ((sdk_config_get_mask() & UINT32_C(1)) != 0) {
        void *const secondary = env + 16;
        const volatile unsigned char *opts;
        uint16_t last;

        if (r_co_list_size(secondary) != 0)
            llm_util_flush_list(secondary);

        if (r_co_list_size(env) != 0)
            llm_util_flush_list(env);

        opts = r_sdk_config_get_opts_ext();
        bytes[8] = (unsigned char)(opts[4] == 1);

        opts = r_sdk_config_get_opts_ext();
        bytes[9] = opts[5];

        opts = r_sdk_config_get_opts_ext();
        *(volatile alias_u16 *)(bytes + 10) =
            *(const volatile alias_u16 *)(opts + 6);

        opts = r_sdk_config_get_opts_ext();
        last = *(const volatile alias_u16 *)(opts + 8);
        *(volatile alias_u32 *)(bytes + 24) = 0;
        *(volatile alias_u32 *)(bytes + 28) = 0;
        *(volatile alias_u16 *)(bytes + 12) = last;
    }

    if (bytes[8] != 0)
        r_co_list_init(env + 16);

    r_co_list_init(env);

    uint32_t high8 = bytes[9];
    uint32_t high16 = *(const volatile alias_u16 *)(bytes + 12);
    uint32_t low8 = bytes[8];
    uint32_t low16 = *(const volatile alias_u16 *)(bytes + 10);

    return r_ble_log_internal_x2(UINT32_C(0x40c1016e),
                                low16 | (high16 << 16),
                                low8 | (high8 << 8));
}
