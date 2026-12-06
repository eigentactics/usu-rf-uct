/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef struct otInstance otInstance;
typedef void (*otStateChangedCallback)(uint32_t, void *);

extern void esp_openthread_route_table_clear(void);
extern void esp_openthread_dns_upstream_resolver_deinit(void);
extern void esp_openthread_srp_server_deinit(void);
extern void esp_openthread_discovery_delegate_deinit(void);
extern void esp_openthread_multicast_router_deinit(void);
extern otInstance *esp_openthread_get_instance(void);
extern void esp_openthread_border_router_state_callback(uint32_t, void *);
extern void otRemoveStateChangeCallback(otInstance *, otStateChangedCallback, void *);
extern void nat64_remove_all_sessions(void);
extern void esp_border_router_turn_off_nat64_netif(void);
extern int32_t esp_openthread_infra_if_deinit(void);

uint32_t esp_openthread_border_router_deinit(void)
{
    esp_openthread_route_table_clear();
    esp_openthread_dns_upstream_resolver_deinit();
    esp_openthread_srp_server_deinit();
    esp_openthread_discovery_delegate_deinit();
    esp_openthread_multicast_router_deinit();

    otInstance *instance = esp_openthread_get_instance();
    otRemoveStateChangeCallback(instance,
                                esp_openthread_border_router_state_callback,
                                0);

    nat64_remove_all_sessions();
    esp_border_router_turn_off_nat64_netif();
    return (uint32_t)esp_openthread_infra_if_deinit();
}
