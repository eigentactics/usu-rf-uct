/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef uint32_t (*rand_fn)(void);
typedef void (*msg_send_fn)(void *);

uint32_t hci_le_rand_cmd_handler(void)
{
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    void *msg = alloc(0x1101, 0, 0x2018, 9);
    volatile uint8_t *payload = msg;

    rand_fn get_rand = (rand_fn)r_osi_funcs_p[34];
    uint32_t first = get_rand();
    payload[2] = (uint8_t)(first >> 8);
    payload[1] = (uint8_t)first;
    payload[3] = (uint8_t)(first >> 16);
    void **osi = r_osi_funcs_p;
    payload[4] = (uint8_t)(first >> 24);

    get_rand = (rand_fn)osi[34];
    uint32_t second = get_rand();
    payload[6] = (uint8_t)(second >> 8);
    payload[7] = (uint8_t)(second >> 16);
    payload[0] = 0;
    void **ip = r_ip_funcs_p;
    payload[5] = (uint8_t)second;
    payload[8] = (uint8_t)(second >> 24);

    msg_send_fn send = (msg_send_fn)ip[35];
    send(msg);
    return 0;
}
