/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct otMessage;
struct pbuf;
struct udp_pcb;
struct netif;

struct dhcp6_destination {
    uint32_t address[4];
    uint8_t zone;
    uint8_t type_padding[3];
    uint8_t type;
};

extern uint8_t _ZL14s_dhcp6_pd_pcb[];

extern uint16_t otMessageGetLength(const struct otMessage *);
extern uint16_t otMessageRead(const struct otMessage *, uint16_t, void *, uint16_t);
extern void otMessageFree(struct otMessage *);
extern struct pbuf *pbuf_alloc(int, uint16_t, int);
extern uint8_t pbuf_free(struct pbuf *);
extern struct netif *netif_get_by_index(uint8_t);
extern int8_t udp_sendto_if(struct udp_pcb *, struct pbuf *,
                           const struct dhcp6_destination *, uint16_t,
                           struct netif *);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t _ZL18dhcp6_pd_send_taskPv(uint32_t arg)
{
    const uint8_t *ctx = (const uint8_t *)(uintptr_t)arg;
    uint16_t length = otMessageGetLength(
        (const struct otMessage *)(uintptr_t)load_le32(ctx));
    struct pbuf *packet = pbuf_alloc(74, length, 640);
    uint32_t result;

    if (packet == 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to allocate send pbuf\n", timestamp, "OPENTHREAD", "dhcp6_pd_send_task", 384);
        result = 257;
    } else {
        void *payload = (void *)(uintptr_t)load_le32((const uint8_t *)packet + 4);
        (void)otMessageRead(
            (const struct otMessage *)(uintptr_t)load_le32(ctx), 0, payload, length);

        struct dhcp6_destination destination;
        destination.address[0] = load_le32(ctx + 4);
        destination.address[1] = load_le32(ctx + 8);
        destination.address[2] = load_le32(ctx + 12);
        destination.address[3] = load_le32(ctx + 16);
        destination.zone = ctx[20];
        destination.type = 6;

        uint8_t index = ctx[24];
        struct udp_pcb *pcb =
            (struct udp_pcb *)(uintptr_t)load_le32(_ZL14s_dhcp6_pd_pcb);
        struct netif *interface = netif_get_by_index(index);
        int error = udp_sendto_if(pcb, packet, &destination, 547, interface);

        result = 0;
        if (error != 0) {
            uint32_t timestamp = esp_log_timestamp();
            esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): UDP send failed: %d\n", timestamp, "OPENTHREAD", "dhcp6_pd_send_task", 394, error);
            result = UINT32_MAX;
        }
    }

    if (result != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Finished dhcp6_pd_send_task with some errors\n", timestamp, "OPENTHREAD");
    }

    (void)pbuf_free(packet);
    otMessageFree((struct otMessage *)(uintptr_t)load_le32(ctx));
    return result;
}
