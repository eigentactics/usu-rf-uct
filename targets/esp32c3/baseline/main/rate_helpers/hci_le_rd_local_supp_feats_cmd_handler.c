/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

/* Use a separate C identifier so the compiler retains the external call. */
extern void *copy_event_features(void *, const void *, size_t)
    __asm__("memcpy");

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef const void *(*features_get_fn)(void);
typedef void (*msg_send_fn)(const void *);

uint32_t hci_le_rd_local_supp_feats_cmd_handler(void)
{
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *event = alloc(0x1101, 0, 0x2003, 9);

    features_get_fn get_features = (features_get_fn)r_ip_funcs_p[313];
    const void *features = get_features();
    copy_event_features(event + 1, features, 8);
    event[0] = 0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(event);
    return 0;
}
