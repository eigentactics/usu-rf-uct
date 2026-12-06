/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* ESP32-S3: the retail body is an empty windowed function in the same IRAM section. */
__attribute__((section(".wifirxiram.49")))
void pm_hmac_rx_data_process(void)
#else /* __riscv */
#include <stdint.h>

/* The original returns without modifying a0 or memory. */
__attribute__((naked, section(".wifirxiram.49")))
uint32_t pm_hmac_rx_data_process(void)
#endif /* __riscv */
{
#ifdef __riscv
    __asm__("ret");
#endif /* __riscv */
}
