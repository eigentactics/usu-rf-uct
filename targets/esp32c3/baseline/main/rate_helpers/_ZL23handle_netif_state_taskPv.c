/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint8_t _ZL7s_netif[];
extern void *esp_openthread_get_instance(void);
extern uint32_t otPlatInfraIfStateChanged(void *instance, uint32_t index,
                                        bool is_running);
extern uint32_t esp_log_timestamp(void);

uint32_t _ZL23handle_netif_state_taskPv(void)
{
    void *instance = esp_openthread_get_instance();
    const uint8_t *netif;
    __builtin_memcpy(&netif, _ZL7s_netif, sizeof netif);

    uint32_t index = (uint8_t)(netif[530] + 1u);
    bool is_running = (netif[527] & 1u) != 0;
    if (otPlatInfraIfStateChanged(instance, index, is_running) == 0)
        return 0;

    uint32_t timestamp = esp_log_timestamp();
    const char *tag = "OPENTHREAD"; /* Retail .LC1. */

    /*
     * The original tail-calls the void logger, leaving its outgoing a0
     * as the return register. Capture that value without changing its type.
     */
    register uint32_t a0 __asm__("a0") = 1;
    register const char *a1 __asm__("a1") = tag;
    /* Retail .LC18. */
    register const char *a2 __asm__("a2") = "E (%lu) %s: otPlatInfraIfStateChanged error\n";
    register uint32_t a3 __asm__("a3") = timestamp;
    register const char *a4 __asm__("a4") = tag;

    __asm__ volatile(
        "call esp_log"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3), "+r"(a4)
        :
        : "ra", "a5", "a6", "a7", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
          "memory");

    return a0;
}
