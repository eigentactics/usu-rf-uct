/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct otInstance otInstance;

extern uint8_t s_nat64_initialized[];

extern otInstance *esp_openthread_get_instance(void);
extern uint32_t otBorderRoutingGetNat64Prefix(otInstance *, void *);
extern uint32_t nat64_init(void);
extern uint8_t *nat64_netif_get(void);
extern uint32_t esp_log_timestamp(void);
extern bool otIp6IsEnabled(otInstance *);
extern uint32_t otBackboneRouterGetState(otInstance *);
extern void esp_openthread_task_switching_lock_release(void);
extern void multicast_probe_task(void *);
extern int8_t tcpip_callback(void (*)(void *), void *);

/* Capture the raw RV32 a0 value, even for callees declared void upstream. */
extern uint32_t esp_log(int, const char *, const char *, ...);
extern uint32_t otBackboneRouterSetEnabled(otInstance *, bool);
extern uint32_t esp_openthread_multicast_forwarding_set_enabled(bool);
extern uint32_t esp_openthread_task_switching_lock_acquire(uint32_t);

uint32_t esp_openthread_border_router_state_callback(uint32_t flags)
{
    _Alignas(uint32_t) uint8_t prefix[20];
    otInstance *instance = esp_openthread_get_instance();
    uint32_t result = otBorderRoutingGetNat64Prefix(instance, prefix);

    if (result == 0) {
        bool needs_init = s_nat64_initialized[0] == 0;

        if (!needs_init) {
            uint8_t *netif = nat64_netif_get();
            result = (uint32_t)(uintptr_t)netif;
            needs_init = (netif[527] & 1u) == 0;
        }

        if (needs_init) {
            uint32_t status = nat64_init();
            uint32_t timestamp = esp_log_timestamp();

            if (status == 0) {
                result = esp_log(3, "OPENTHREAD", "I (%lu) %s: NAT64 ready\n", timestamp, "OPENTHREAD");
                s_nat64_initialized[0] = 1;
            } else {
                result = esp_log(1, "OPENTHREAD", "E (%lu) %s: Failed to initialize NAT64\n", timestamp, "OPENTHREAD");
            }
        }
    }

    if ((flags & (UINT32_C(1) << 24)) != 0) {
        otInstance *backbone_instance = esp_openthread_get_instance();
        otInstance *ip6_instance = esp_openthread_get_instance();
        bool enabled = otIp6IsEnabled(ip6_instance);
        result = otBackboneRouterSetEnabled(backbone_instance, enabled);
    }

    if ((flags & (UINT32_C(1) << 25)) != 0) {
        instance = esp_openthread_get_instance();
        uint32_t state = otBackboneRouterGetState(instance);

        if (state <= 1)
            return esp_openthread_multicast_forwarding_set_enabled(false);

        if (state == 2) {
            (void)esp_openthread_multicast_forwarding_set_enabled(true);
            esp_openthread_task_switching_lock_release();
            (void)tcpip_callback(multicast_probe_task, NULL);
            return esp_openthread_task_switching_lock_acquire(UINT32_MAX);
        }

        uint32_t timestamp = esp_log_timestamp();
        return esp_log(1, "OPENTHREAD", "E (%lu) %s: Unknown backbone border router state\n", timestamp, "OPENTHREAD");
    }

    return result;
}
