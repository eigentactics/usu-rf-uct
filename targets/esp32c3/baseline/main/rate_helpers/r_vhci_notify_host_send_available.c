/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *vhci_env_p;
extern void **r_osi_funcs_p;

typedef void *alias_ptr __attribute__((__may_alias__));
typedef void (*notify_fn)(void);
typedef uint32_t (*osi_fn)(void *);

static uint32_t vhci_notify_impl(uint32_t incoming_a0)
    __asm__("rvhci_notify_send_available_impl")
    __attribute__((used, noinline));

static uint32_t vhci_notify_impl(uint32_t incoming_a0)
{
    volatile unsigned char *env = *(void *volatile *)&vhci_env_p;

    if (env[0] == 0)
        return incoming_a0;

    env[0] = 0;
    void *callbacks = *(volatile alias_ptr *)(env + 8);
    if (callbacks != 0) {
        notify_fn notify = (notify_fn)*(volatile alias_ptr *)callbacks;
        if (notify != 0)
            notify();
    }

    env = *(void *volatile *)&vhci_env_p;
    void **osi = *(void **volatile *)&r_osi_funcs_p;
    osi_fn give = (osi_fn)*(void *volatile *)&osi[14];
    void *handle = *(volatile alias_ptr *)(env + 4);
    return give(handle);
}

__attribute__((naked))
uint32_t r_vhci_notify_host_send_available(void)
{
    /* The zero-flag path returns with the incoming a0 unchanged. */
    __asm__("tail rvhci_notify_send_available_impl");
}
