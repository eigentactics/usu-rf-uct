/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct netif;
struct pbuf;

struct ip6_addr {
    uint32_t addr[4];
    uint8_t zone;
};

extern uint8_t _ZL13s_nat64_netif[];

extern void nat64_get_prefix(struct ip6_addr *prefix);
extern int8_t netif_add_ip6_address(struct netif *netif,
                                   const struct ip6_addr *addr,
                                   int8_t *index);
extern void netif_ip6_addr_set_state(struct netif *netif, int8_t index,
                                     uint8_t state);
extern int8_t _ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr(
    struct netif *netif, struct pbuf *p, const struct ip6_addr *addr);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t _ZL19netif_init_internalP5netif(uint32_t arg)
{
    uint8_t *const netif_bytes = (uint8_t *)(uintptr_t)arg;
    struct netif *const nat64_netif =
        (struct netif *)(void *)_ZL13s_nat64_netif;
    struct ip6_addr addr;
    int8_t index;

    nat64_get_prefix(&addr);
    index = -1;

    *(volatile alias_u16 *)(netif_bytes + 528) = 0x746e;
    *(volatile uint8_t *)(netif_bytes + 526) = 6;
    *(volatile alias_u16 *)(netif_bytes + 516) = 1280;
    *(volatile alias_u32 *)(netif_bytes + 484) =
        (uint32_t)(uintptr_t)_ZL19nat64_translate_ip6P5netifP4pbufPK8ip6_addr;
    *(volatile alias_u32 *)(netif_bytes + 476) = 0;

    ((unsigned char *)&addr)[15] = 1;
    const int8_t result = netif_add_ip6_address(nat64_netif, &addr, &index);

    if (result == 0 && index >= 0) {
        netif_ip6_addr_set_state(nat64_netif, index, 48);
    } else {
        const uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "NAT64", "E (%lu) %s: %s(%d): Failed to add address to nat64 interface\n", timestamp, "NAT64", "netif_init_internal", 172);
    }

    return (uint32_t)(int32_t)result;
}
