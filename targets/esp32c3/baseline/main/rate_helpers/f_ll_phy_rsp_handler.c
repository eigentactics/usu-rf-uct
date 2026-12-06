/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern uint8_t one_bits[];
extern void **r_ip_funcs_p;

typedef uint32_t (*proc_id_fn)(uint32_t, uint32_t);
typedef uint8_t *(*proc_get_fn)(uint32_t, uint32_t);
typedef void (*proc_continue_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t f_ll_phy_rsp_handler(uint32_t link_id, void *param)
{
    const uint8_t *pdu = param;
    uint8_t rx_phys = pdu[2];
    const uint8_t *env =
        (const uint8_t *)(uintptr_t)load_le32(llc_env + 4u * link_id);
    uint32_t status = (rx_phys != 0 && pdu[1] != 0) ? 0u : 30u;

    if ((env[66] & 1u) == 0)
        return 36u;

    if (((proc_id_fn)r_ip_funcs_p[1656 / 4])(link_id, 0u) != 9u)
        return 36u;

    uint8_t *proc = ((proc_get_fn)r_ip_funcs_p[1652 / 4])(link_id, 0u);

    rx_phys = pdu[2];
    proc[10] &= rx_phys;

    uint8_t tx_phys = pdu[1];
    proc[11] &= tx_phys;
    proc[15] = (uint8_t)(rx_phys == tx_phys && one_bits[rx_phys] == 1u);

    ((proc_continue_fn)r_ip_funcs_p[1608 / 4])(link_id, 2u, status);
    return status;
}
