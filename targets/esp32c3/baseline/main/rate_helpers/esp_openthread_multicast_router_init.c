/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct esp_netif_obj;
struct netif;
struct otInstance;
struct otIp6Address;

extern uint8_t s_multicast_router_initialized[];

extern struct esp_netif_obj *esp_openthread_get_backbone_netif(void);
extern struct esp_netif_obj *esp_openthread_get_netif(void);
extern struct netif *to_underlying_lwip_netif(struct esp_netif_obj *netif);

extern void *find_or_create_netif_listener_list(struct netif *netif);
extern void free_all_netif_listener_list(void);

extern void esp_openthread_task_switching_lock_release(void);
extern bool esp_openthread_task_switching_lock_acquire(uint32_t ticks);
extern int32_t multicast_router_init_on_lwip_task(void *context);
extern int32_t esp_netif_tcpip_exec(int32_t (*callback)(void *), void *context);

typedef void (*multicast_listener_callback_t)(
    int event, const struct otIp6Address *address, void *context);

extern struct otInstance *esp_openthread_get_instance(void);
extern void esp_openthread_handle_thread_multicast_listener(
    int event, const struct otIp6Address *address, void *context);
extern void otBackboneRouterSetMulticastListenerCallback(
    struct otInstance *instance, multicast_listener_callback_t callback,
    void *context);
extern int otBackboneRouterGetState(struct otInstance *instance);
extern void esp_openthread_multicast_forwarding_set_enabled(bool enabled);

uint32_t esp_openthread_multicast_router_init(void)
{
    struct netif *backbone =
        to_underlying_lwip_netif(esp_openthread_get_backbone_netif());
    struct netif *thread =
        to_underlying_lwip_netif(esp_openthread_get_netif());

    if (s_multicast_router_initialized[0] != 0) {
        return 0x103u;
    }

    if (find_or_create_netif_listener_list(backbone) == NULL) {
        return 0x101u;
    }

    if (find_or_create_netif_listener_list(thread) == NULL) {
        free_all_netif_listener_list();
        return 0x101u;
    }

    esp_openthread_task_switching_lock_release();
    int32_t result = esp_netif_tcpip_exec(multicast_router_init_on_lwip_task, NULL);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    if (result != 0) {
        return (uint32_t)result;
    }

    otBackboneRouterSetMulticastListenerCallback(
        esp_openthread_get_instance(),
        esp_openthread_handle_thread_multicast_listener, NULL);

    if (otBackboneRouterGetState(esp_openthread_get_instance()) == 2) {
        esp_openthread_multicast_forwarding_set_enabled(true);
    }

    s_multicast_router_initialized[0] = 1;
    return 0;
}
