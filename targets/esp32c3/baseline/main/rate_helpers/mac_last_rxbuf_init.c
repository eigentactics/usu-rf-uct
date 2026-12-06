/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/hal_mac.h"

#define MAC_REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

/* Program one match rule (see WIFI_MAC_LAST_RXBUF_RULE_* in pp/hal_mac.h). */
#define RULE(i, ctrl, value, mask)                                  \
    do {                                                            \
        MAC_REG32(WIFI_MAC_LAST_RXBUF_RULE_CTRL_REG(i)) = (ctrl);   \
        MAC_REG32(WIFI_MAC_LAST_RXBUF_RULE_VALUE_REG(i)) = (value); \
        MAC_REG32(WIFI_MAC_LAST_RXBUF_RULE_MASK_REG(i)) = (mask);   \
    } while (0)

void mac_last_rxbuf_init(void)
{
    RULE(0, 0x00023006u, 0x00000608u, 0x0000ffffu);  /* EtherType ARP */
    RULE(1, 0x00023006u, 0x00000808u, 0x0000ffffu);  /* EtherType 0x0808 */
    RULE(2, 0x00023006u, 0x00008e88u, 0x0000ffffu);  /* EtherType EAPOL */
    RULE(3, 0x0002301cu, 0x44004300u, 0xffffffffu);  /* UDP 67 -> 68 */
    RULE(4, 0x0002301cu, 0x43004400u, 0xffffffffu);  /* UDP 68 -> 67 */
    RULE(5, 0x00023011u, 0x00000001u, 0x000000ffu);  /* IPv4 protocol ICMP */

    MAC_REG32(WIFI_MAC_LAST_RXBUF_RULE_EN_REG) |= 0x00003f00u;
    MAC_REG32(WIFI_MAC_LAST_RXBUF_RULE_EN_REG) |= 0x0000007eu;
    MAC_REG32(0x6003309cu) |= 0x08000000u;
}

#undef RULE
#undef MAC_REG32
