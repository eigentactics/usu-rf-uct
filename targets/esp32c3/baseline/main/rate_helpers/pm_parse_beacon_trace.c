/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* ESP32-S3: the retail body is an empty windowed function in the same IRAM section. */
__attribute__((section(".iram1.7")))
void pm_parse_beacon_trace(void)
#else /* __riscv */
#include <stdint.h>

__attribute__((naked, section(".iram1.7")))
uint32_t pm_parse_beacon_trace(void)
#endif /* __riscv */
{
#ifdef __riscv
    /* Return without changing the incoming value in a0. */
    __asm__("ret");
#endif /* __riscv */
}
