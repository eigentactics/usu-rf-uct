/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void (*assert_warn_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void *(*event_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*event_send_fn)(void *);

uint32_t r_llc_hci_le_phy_upd_cmp_evt_send(uint32_t handle, uint32_t status,
                                         uint32_t tx_phy, uint32_t rx_phy)
{
    if ((uint8_t)(tx_phy - 1u) > 2u)
        ((assert_warn_fn)r_plf_funcs_p[3])(tx_phy, 0, "llc_phy_upd.c", 874);

    if ((uint8_t)(rx_phy - 1u) > 2u)
        ((assert_warn_fn)r_plf_funcs_p[3])(rx_phy, 0, "llc_phy_upd.c", 875);

    uint16_t conhdl = (uint16_t)handle;
    void *event = ((event_alloc_fn)r_modules_funcs_p[50])(
        0x1104, conhdl, 0x3e, 6);
    volatile uint8_t *bytes = event;

    bytes[0] = 0x0c;
    bytes[1] = (uint8_t)status;
    void **ip_funcs = *(void **volatile *)&r_ip_funcs_p;
    bytes[4] = (uint8_t)tx_phy;
    bytes[5] = (uint8_t)rx_phy;
    *(volatile uint16_t *)(bytes + 2) = conhdl;

    return ((event_send_fn)((void *volatile *)ip_funcs)[35])(event);
}
