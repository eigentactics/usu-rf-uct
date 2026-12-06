/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_le_set_ext_adv_param_cmd_handler(void *, uint32_t);

typedef const uint8_t *(*get_config_fn)(void);
typedef uint8_t *(*alloc_event_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_event_fn)(void *);

uint32_t hci_le_set_ext_adv_param_cmd_handler(void *params, uint32_t opcode)
{
    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[60])();

    if (config[24] != 0) {
        config = ((get_config_fn)r_plf_funcs_p[60])();
        if (config[37] != 0)
            return f_hci_le_set_ext_adv_param_cmd_handler(params, opcode);
    }

    uint8_t *event =
        ((alloc_event_fn)r_modules_funcs_p[50])(0x1101u, 0u, opcode, 2u);
    event[0] = 0x0cu;
    ((send_event_fn)r_ip_funcs_p[35])(event);
    return 0;
}
