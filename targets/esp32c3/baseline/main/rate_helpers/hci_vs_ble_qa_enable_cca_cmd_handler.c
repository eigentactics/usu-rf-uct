/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern void bt_bb_tx_cca_set(uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t);

typedef uint8_t *(*alloc_event_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef const uint8_t *(*get_config_fn)(void);
typedef void (*send_event_fn)(uint8_t *);

uint32_t hci_vs_ble_qa_enable_cca_cmd_handler(uint32_t arg0, uint32_t arg1,
                                            uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    alloc_event_fn alloc_event =
        (alloc_event_fn)(uintptr_t)r_modules_funcs_p[200 / 4];
    uint8_t *event = alloc_event(0x1101u, arg3, 0xfd13u, 2u);

    get_config_fn get_config =
        (get_config_fn)(uintptr_t)r_plf_funcs_p[240 / 4];
    const uint8_t *config = get_config();
    /* Retail answers 1 (unknown HCI command) unless the CCA option byte is
       exactly 1; it does not echo the option byte. */
    uint8_t status = 1u;

    if (config[25] == 1u) {
        const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
        uint32_t raw = params[1];
        uint32_t magnitude = raw < 128u ? raw : 256u - raw;

        bt_bb_tx_cca_set(params[0], 256u - magnitude,
                         0u, 0u, 0u, 0u, 0u, 0u, 0u, 0u);
        status = 0u;
    }

    event[0] = status;
    event[1] = (uint8_t)arg0;

    send_event_fn send_event =
        (send_event_fn)(uintptr_t)r_ip_funcs_p[140 / 4];
    send_event(event);
    return 0u;
}
