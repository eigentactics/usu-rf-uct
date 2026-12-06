/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

/* Use a separate C identifier so the compiler emits the external call. */
extern void *copy_channel_map(void *, const void *, size_t) __asm__("memcpy");

uint32_t hci_le_set_host_ch_class_cmd_handler(uint32_t parameters,
                                              uint32_t opcode)
{
    typedef uint8_t (*count_channels_fn)(const uint8_t *);
    typedef void (*timer_set_fn)(uint16_t, uint16_t, uint32_t);
    typedef void (*timer_clear_fn)(uint16_t, uint16_t);
    typedef void (*update_channel_map_fn)(void);
    typedef void (*command_complete_fn)(uint32_t, uint8_t);

    uint8_t status = 12;

    if (((const uint8_t *)p_llm_env)[35] == 0) {
        const uint8_t *map = (const uint8_t *)(uintptr_t)parameters;
        status = 18;

        if ((map[4] & 0xe0u) == 0) {
            uint8_t count = ((count_channels_fn)r_modules_funcs_p[3])(map);

            if ((uint8_t)(count - 1u) <= 36u) {
                copy_channel_map((uint8_t *)p_llm_env + 24, map, 5);
                ((timer_set_fn)r_modules_funcs_p[49])(5, 0, 100);
                ((uint8_t *)p_llm_env)[35] = 1;
                ((timer_clear_fn)r_modules_funcs_p[46])(4, 0);
                ((update_channel_map_fn)r_ip_funcs_p[301])();
                status = 0;
            }
        }
    }

    ((command_complete_fn)r_ip_funcs_p[302])(opcode, status);
    return 0;
}
