/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *vhci_env_p;

typedef void *(*plf_get_state_fn)(void);

uint32_t API_vhci_host_check_send_available(void)
{
    void **table = r_plf_funcs_p;
    if (table == 0)
        return 0;

    plf_get_state_fn get_state = (plf_get_state_fn)table[14];
    const volatile unsigned char *state = get_state();
    if (state[12] == 0)
        return 0;

    table = r_plf_funcs_p;
    get_state = (plf_get_state_fn)table[14];
    state = get_state();
    if (state[23] != 1)
        return 0;

    return vhci_env_p != 0;
}
