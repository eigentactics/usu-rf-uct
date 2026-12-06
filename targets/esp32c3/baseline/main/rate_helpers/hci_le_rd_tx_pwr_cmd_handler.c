/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t rwip_rf[];

typedef uint8_t *(*alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef const uint8_t *(*platform_fn)(uint8_t *);
typedef int8_t (*tx_power_fn)(uint8_t, uint8_t);
typedef void (*send_fn)(void *);

typedef tx_power_fn rf_slot_t __attribute__((__may_alias__));

uint32_t hci_le_rd_tx_pwr_cmd_handler(void)
{
    uint8_t *event = ((alloc_fn)r_modules_funcs_p[50])(0x1101, 0, 0x204b, 3);

    /* The allocation result is still in a0 at the platform call. */
    const uint8_t *config = ((platform_fn)r_plf_funcs_p[60])(event);
    event[0] = config[24] ? 0 : 12;

    const rf_slot_t *tx_power = (const rf_slot_t *)(rwip_rf + 20);
    event[1] = (uint8_t)(*tx_power)(rwip_rf[48], 1);
    event[2] = (uint8_t)(*tx_power)(rwip_rf[49], 1);

    ((send_fn)r_ip_funcs_p[35])(event);
    return 0;
}
