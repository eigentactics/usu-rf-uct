/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct pbuf;
struct raw_pcb;

extern uint8_t _ZL9s_raw_pcb[];

extern struct pbuf *pbuf_alloc(uint32_t layer, uint16_t length, uint32_t type);
extern int32_t pbuf_take(struct pbuf *p, const void *data, uint32_t length);
extern uint8_t pbuf_free(struct pbuf *p);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

extern uint32_t esp_openthread_second_netif_nd6_get_state(void);
extern void *esp_openthread_get_instance(void);
extern uint32_t otThreadGetDeviceRole(void *instance);
extern void esp_openthread_second_netif_get_prefix(void *prefix);
extern void nd6_append_option_rio(struct pbuf *p, const void *prefix,
                                  uint32_t prefix_length, uint32_t lifetime,
                                  uint32_t preference);
extern int32_t icmp6_raw_send(struct raw_pcb *pcb, const void *destination,
                              struct pbuf *p, uint32_t flags);

uint32_t otPlatInfraIfSendIcmp6Nd(uint32_t instance, uint32_t infra_if_index,
                                 uint32_t destination, uint32_t buffer,
                                 uint32_t length)
{
    const uint8_t *message = (const uint8_t *)(uintptr_t)buffer;
    struct pbuf *p = pbuf_alloc(54, (uint16_t)(length + 24u), 640);

    (void)instance;
    (void)infra_if_index;

    if (p == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to allocate buffer for icmpv6 nd message on backbone netif\n", timestamp, "OPENTHREAD", "br_backbone_netif_create_nd6_msg", 214);
        pbuf_free(NULL);
        return 3;
    }

    if (pbuf_take(p, message, length) != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to create an icmpv6 nd message on backbone netif\n", timestamp, "OPENTHREAD", "br_backbone_netif_create_nd6_msg", 216);
        pbuf_free(p);
        pbuf_free(NULL);
        return 3;
    }

    unsigned char *pbuf_bytes = (unsigned char *)p;
    *(uint16_t *)(pbuf_bytes + 10) = (uint16_t)length;
    *(uint16_t *)(pbuf_bytes + 8) = (uint16_t)length;

    _Alignas(uint32_t) uint8_t address[20];
    _Alignas(uint32_t) uint8_t argument[20];

    /* Keep the memcpy calls out of line. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    if (length != 0 && message[0] == 134 &&
        esp_openthread_second_netif_nd6_get_state() != 0) {
        _Alignas(uint32_t) uint8_t prefix[20];
        uint32_t role = otThreadGetDeviceRole(esp_openthread_get_instance());
        uint32_t lifetime = role == 0 ? 0u : 1800u;
        uint32_t preference = role == 0 ? 3u : 0u;

        esp_openthread_second_netif_get_prefix(prefix);
        copy(address, prefix, 16);
        copy(argument, address, 20);
        nd6_append_option_rio(p, argument, prefix[16], lifetime, preference);
    }

    address[16] = 0;
    address[17] = 0;
    address[18] = 0;
    address[19] = 0;
    copy(address, (const void *)(uintptr_t)destination, 16);
    copy(argument, address, 20);

    struct raw_pcb *pcb = *(struct raw_pcb **)(void *)_ZL9s_raw_pcb;
    uint32_t result = icmp6_raw_send(pcb, argument, p, 0) != 0;
    pbuf_free(p);
    return result;
}
