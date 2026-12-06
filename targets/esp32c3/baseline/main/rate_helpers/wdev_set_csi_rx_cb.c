/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void (*g_wdev_csi_rx)(void *, void *);
extern void *g_wdev_csi_rx_ctx;

void wdev_set_csi_rx_cb(void *callback, void *context)
{
    g_wdev_csi_rx = (void (*)(void *, void *))callback;
    g_wdev_csi_rx_ctx = context;

    /* Match the original register state despite the void prototype. */
#ifndef __riscv

#else /* __riscv */
    __asm__ volatile ("li a0, 0" ::: "a0", "memory");
#endif /* __riscv */
}
