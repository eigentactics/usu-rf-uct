/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t sdk_config_get_mask(void);
extern void llm_util_flush_list(void *);

typedef uint8_t *(*get_bytes_fn)(void);
typedef uint32_t (*list_op_fn)(void *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t llm_duplicate_list_init(void)
{
    uint8_t *base = ((get_bytes_fn)r_ip_funcs_p[585])();

    if ((sdk_config_get_mask() & 1u) != 0u) {
        uint8_t *secondary = base + 16;

        if (((list_op_fn)r_modules_funcs_p[20])(secondary) != 0u)
            llm_util_flush_list(secondary);

        if (((list_op_fn)r_modules_funcs_p[20])(base) != 0u)
            llm_util_flush_list(base);

        const uint8_t *option = ((get_bytes_fn)r_plf_funcs_p[60])();
        *(volatile uint8_t *)(base + 8) = (option[4] == 1u);

        option = ((get_bytes_fn)r_plf_funcs_p[60])();
        *(volatile uint8_t *)(base + 9) = option[5];

        option = ((get_bytes_fn)r_plf_funcs_p[60])();
        *(volatile alias_u16 *)(base + 10) =
            *(const volatile alias_u16 *)(option + 6);

        option = ((get_bytes_fn)r_plf_funcs_p[60])();
        uint16_t value = *(const volatile alias_u16 *)(option + 8);
        *(volatile alias_u32 *)(base + 24) = 0;
        *(volatile alias_u32 *)(base + 28) = 0;
        *(volatile alias_u16 *)(base + 12) = value;
    }

    if (*(const volatile uint8_t *)(base + 8) != 0u)
        (void)((list_op_fn)r_modules_funcs_p[11])(base + 16);

    return ((list_op_fn)r_modules_funcs_p[11])(base);
}
