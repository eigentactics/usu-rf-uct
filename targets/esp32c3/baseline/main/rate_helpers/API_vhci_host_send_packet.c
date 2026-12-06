/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void *vhci_env_p;

typedef const uint8_t *(*get_options_fn)(void);
typedef uint32_t (*check_packet_fn)(void *, uint32_t);
typedef void (*take_fn)(void *, uint32_t);
typedef void (*send_packet_fn)(void *, uint32_t);
typedef void (*notify_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t API_vhci_host_send_packet(void *packet, uint32_t length)
{
    if (r_plf_funcs_p == 0)
        return 0;

    if (((get_options_fn)r_plf_funcs_p[56 / 4])()[12] == 0)
        return (uint32_t)-1;

    if (((get_options_fn)r_plf_funcs_p[56 / 4])()[23] != 1 ||
        packet == 0 || length == 0)
        return (uint32_t)-2;

    if (vhci_env_p == 0)
        return (uint32_t)-5;

    if (((check_packet_fn)r_plf_funcs_p[208 / 4])(packet, length) == 0)
        return (uint32_t)-3;

    void *handle;
    __builtin_memcpy(&handle, (const uint8_t *)vhci_env_p + 4,
                     sizeof handle);
    ((take_fn)r_osi_funcs_p[52 / 4])(handle, UINT32_MAX);

    ((uint8_t *)vhci_env_p)[0] = 1;

    uint8_t type = ((const uint8_t *)packet)[0];
    if ((uint8_t)(type - 1u) <= 1u) {
        ((send_packet_fn)r_ip_funcs_p[88 / 4])(packet, length);
        ((notify_fn)r_plf_funcs_p[40 / 4])(2, 0, 0, 1);
        return 0;
    }

    ((notify_fn)r_plf_funcs_p[40 / 4])(2, 0, 0, 1);
    return (uint32_t)-5;
}
