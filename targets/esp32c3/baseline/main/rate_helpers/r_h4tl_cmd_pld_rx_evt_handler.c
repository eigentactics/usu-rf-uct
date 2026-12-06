/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t h4tl_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t env_halfword_t __attribute__((__may_alias__));
typedef uint32_t env_word_t __attribute__((__may_alias__));

uint32_t r_h4tl_cmd_pld_rx_evt_handler(void)
{
    volatile env_word_t *const payload_word =
        (volatile env_word_t *)(h4tl_env + 4);
    volatile env_halfword_t *const payload_state =
        (volatile env_halfword_t *)(h4tl_env + 8);

    ((void (*)(uint32_t))r_modules_funcs_p[236 / 4])(10u);

    void (*dispatch)(uint32_t, uint32_t, void *) =
        (void (*)(uint32_t, uint32_t, void *))r_ip_funcs_p[44 / 4];
    uint32_t opcode = *(const volatile env_halfword_t *)(h4tl_env + 10);
    void *payload = (void *)(uintptr_t)*payload_word;
    uint32_t length = *(const volatile uint8_t *)(h4tl_env + 12);
    dispatch(opcode, length, payload);

    payload = (void *)(uintptr_t)*payload_word;
    if (payload != 0) {
        ((void (*)(void *))r_modules_funcs_p[272 / 4])(payload);
        *payload_state = 0;
        *payload_word = 0;
    }

    return ((uint32_t (*)(uint8_t *))r_modules_funcs_p[120 / 4])(h4tl_env);
}
