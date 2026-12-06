/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*length_req_check_fn)(uint32_t, uint32_t);
typedef void (*length_req_apply_fn)(uint32_t, uint32_t, uint32_t,
                                    uint32_t, uint32_t);

uint32_t ll_length_req_handler(uint32_t link_id, void *pdu)
{
    length_req_check_fn check = (length_req_check_fn)r_ip_funcs_p[1656 / 4];
    if (check(link_id, 1) != 0)
        return 36;

    const volatile uint16_t *fields = pdu;

    uint32_t rx_octets = fields[1];
    if (rx_octets <= 26)
        return 32;

    uint32_t tx_octets = fields[3];
    if (tx_octets <= 26)
        return 32;

    uint32_t rx_time = fields[2];
    if (rx_time <= 327)
        return 32;

    uint32_t tx_time = fields[4];
    if ((uint16_t)(tx_time - 328u) > 0x4148u)
        return 32;

    if (rx_octets > 251 || tx_octets > 251 || rx_time > 0x4290u)
        return 32;

    length_req_apply_fn apply = (length_req_apply_fn)r_ip_funcs_p[1496 / 4];
    apply(link_id, tx_time, tx_octets, rx_time, rx_octets);
    return 0;
}
