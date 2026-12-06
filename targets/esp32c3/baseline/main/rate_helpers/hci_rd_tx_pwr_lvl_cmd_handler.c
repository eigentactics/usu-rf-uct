/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];
extern uint8_t rwip_rf[];

typedef uint16_t __attribute__((__may_alias__)) hci_u16;
typedef uint8_t *hci_env_ptr __attribute__((__may_alias__));
typedef int8_t (*hci_rf_power_fn)(uint8_t, uint8_t);
typedef hci_rf_power_fn hci_rf_power_slot __attribute__((__may_alias__));

uint32_t hci_rd_tx_pwr_lvl_cmd_handler(void *link, void *params)
{
    typedef void *(*alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
    typedef const uint8_t *(*get_config_fn)(void);
    typedef int8_t (*get_power_fn)(uint8_t, uint8_t);
    typedef void (*send_fn)(void *);

    const uint8_t *cmd = params;
    const uintptr_t link_id = (uintptr_t)link;
    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *evt = alloc(0x1101, *(const hci_u16 *)cmd, 0x0c2d, 6);
    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[56 / 4];
    const uint8_t *cfg = get_config();
    volatile uint8_t *status = evt;
    const uint8_t *env;
    uint8_t power = 0;

    if (link_id >= cfg[13] ||
        (env = *(const hci_env_ptr *)(llc_env + 4 * link_id)) == 0 ||
        (env[68] & 3u) == 3u) {
        *status = 12;
    } else {
        *status = 0;
        switch (cmd[2]) {
        case 0:
            power = (uint8_t)((get_power_fn)r_ip_funcs_p[804 / 4])
                ((uint8_t)link_id, 1);
            break;
        case 1: {
            hci_rf_power_fn rf_power =
                *(const hci_rf_power_slot *)(rwip_rf + 20);
            power = (uint8_t)rf_power(rwip_rf[49], 1);
            break;
        }
        default:
            *status = 18;
            break;
        }
    }

    evt[4] = power;
    *(hci_u16 *)(evt + 2) = *(const hci_u16 *)cmd;
    ((send_fn)r_ip_funcs_p[140 / 4])(evt);
    return 0;
}
