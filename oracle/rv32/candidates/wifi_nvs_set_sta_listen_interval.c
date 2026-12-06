/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *g_wifi_nvs;

void wifi_nvs_set_sta_listen_interval(uint16_t interval)
{
    uint8_t *base = g_wifi_nvs;

#ifdef __riscv
    __asm__ volatile ("sh %1, 154(%0)"
                      :
                      : "r"(base), "r"(interval)
                      : "memory");
#else /* __riscv */
    *(volatile uint16_t *)(base + 154) = interval;
#endif /* __riscv */
}
