/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct esp_netif_obj esp_netif_t;
typedef struct otInstance otInstance;
struct netif;

extern esp_netif_t *s_backbone_netif;

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

extern void esp_openthread_srp_server_init(void);
extern otInstance *esp_openthread_get_instance(void);
extern void esp_openthread_border_ephemeralkey_callback(void *context);
extern void otBorderAgentEphemeralKeySetCallback(
    otInstance *instance, void (*callback)(void *), void *context);

extern int32_t esp_openthread_dns_upstream_resolver_init(void);
extern int32_t esp_openthread_discovery_delegate_init(void);

extern void esp_openthread_border_router_state_callback(
    uint32_t flags, void *context);
extern int otSetStateChangedCallback(
    otInstance *instance, void (*callback)(uint32_t, void *), void *context);

extern void *esp_netif_get_netif_impl(esp_netif_t *netif);
extern int32_t esp_openthread_infra_if_init(struct netif *netif);
extern int32_t esp_openthread_multicast_router_init(void);

extern bool otDnssdUpstreamQueryIsEnabled(otInstance *instance);
extern void otDnssdUpstreamQuerySetEnabled(otInstance *instance, bool enabled);

uint32_t esp_openthread_border_router_init(void)
{
    int32_t result;
    int line;
    uint32_t timestamp;
    const char *tag = "OPENTHREAD";

    if (s_backbone_netif == NULL) {
        result = 259;
        line = 146;
        goto fail;
    }

    esp_openthread_srp_server_init();
    otBorderAgentEphemeralKeySetCallback(
        esp_openthread_get_instance(),
        esp_openthread_border_ephemeralkey_callback, NULL);

    result = esp_openthread_dns_upstream_resolver_init();
    if (result != 0) {
        line = 151;
        goto fail;
    }

    result = esp_openthread_discovery_delegate_init();
    if (result != 0) {
        line = 153;
        goto fail;
    }

    if (otSetStateChangedCallback(
            esp_openthread_get_instance(),
            esp_openthread_border_router_state_callback, NULL) != 0) {
        result = -1;
        line = 155;
        goto fail;
    }

    result = esp_openthread_infra_if_init(
        esp_netif_get_netif_impl(s_backbone_netif));
    if (result != 0) {
        line = 159;
        goto fail;
    }

    result = esp_openthread_multicast_router_init();
    if (result != 0) {
        line = 161;
        goto fail;
    }

    if (!otDnssdUpstreamQueryIsEnabled(esp_openthread_get_instance())) {
        otDnssdUpstreamQuerySetEnabled(esp_openthread_get_instance(), true);
    }
    return 0;

fail:
    timestamp = esp_log_timestamp();
    esp_log(1, tag, (line == 146 ? "E (%lu) %s: %s(%d): Backbone netif not set\n" : line == 151 ? "E (%lu) %s: %s(%d): Failed to initialize DNS upstream resolver\n" : line == 153 ? "E (%lu) %s: %s(%d): Failed to initialize discovery delegate\n" : line == 155 ? "E (%lu) %s: %s(%d): Failed to install OpenThread state callback\n" : line == 159 ? "E (%lu) %s: %s(%d): Failed to initialize infra interface\n" : "E (%lu) %s: %s(%d): Failed to initialize multicast router\n"), timestamp, tag, "esp_openthread_border_router_init", line);
    return (uint32_t)result;
}
