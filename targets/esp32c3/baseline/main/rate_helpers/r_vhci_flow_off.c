/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *vhci_env_p;
extern void **r_osi_funcs_p;

typedef void *vhci_handle_word __attribute__((__may_alias__));
typedef int32_t (*vhci_take_fn)(void *, uint32_t);

uint32_t r_vhci_flow_off(void)
{
    const unsigned char *env = vhci_env_p;
    if (env == 0)
        return 0;

    void **osi = r_osi_funcs_p;
    void *handle = *(const vhci_handle_word *)(env + 4);
    vhci_take_fn take = (vhci_take_fn)osi[13];
    return take(handle, 0) != 0;
}
