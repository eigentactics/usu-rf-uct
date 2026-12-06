/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;

extern void wifi_gpio_debug(uint32_t, uint32_t);
extern void sta_reset_beacon_timeout(void);
extern void pm_process_tim(uint32_t, uint32_t);
extern uint32_t hal_clear_rx_beacon_pti(void);

typedef void (*osi_beacon_fn)(uint32_t);
typedef uint16_t pm_alias_u16 __attribute__((__may_alias__));

static uint32_t pm_rx_beacon_process_impl(const uint8_t *, uint32_t)
    __asm__("pm_rx_beacon_process_impl")
    __attribute__((__used__, __noinline__));

static uint32_t
pm_rx_beacon_process_impl(const uint8_t *tim, uint32_t reset_timeout)
{
    volatile uint8_t *const pm = (volatile uint8_t *)&g_pm;
    uint32_t unicast = pm[offsetof(struct pm, on_channel)];

    pm[offsetof(struct pm, reserved_21d)] = 0;
    pm[offsetof(struct pm, awaiting_beacon)] = 0;

    if (unicast != 0) {
        uint32_t multicast = 0;

        wifi_gpio_debug(1, 2);

        if (reset_timeout != 0) {
            sta_reset_beacon_timeout();
            unicast = 0;
        } else if (tim != 0) {
            uint32_t aid = *(const volatile pm_alias_u16 *)(
                pm + offsetof(struct pm, aid));
            uint32_t bitmap_control = tim[4];
            uint32_t masked_aid = aid & 0x3fffu;

            unicast = 1;
            if (masked_aid != 0) {
                uint32_t octet = masked_aid >> 3;
                uint32_t first = bitmap_control & 0xfeu;

                unicast = 0;
                if (octet >= first) {
                    uint32_t last = (uint8_t)(tim[1] + first - 4u);
                    if (octet <= last)
                        unicast = (tim[5u + octet - first] >> (aid & 7u)) & 1u;
                }
            }

            if (*((const volatile uint8_t *)&g_pm_cfg + 40) == 0)
                multicast = bitmap_control & 1u;
        }

        pm_process_tim(unicast, multicast);
    }

    ((osi_beacon_fn)g_osi_funcs_p[412u / 4u])(0);
    return hal_clear_rx_beacon_pti();
}

/* Forward incoming a0 and a1 before a C prologue can clobber them. */
#ifndef __riscv
uint32_t pm_rx_beacon_process(void *a0, uint32_t a1) { return pm_rx_beacon_process_impl(a0, a1); }
#else /* __riscv */
__attribute__((__naked__))
uint32_t pm_rx_beacon_process(void)
{
    __asm__("tail pm_rx_beacon_process_impl");
}
#endif /* __riscv */
