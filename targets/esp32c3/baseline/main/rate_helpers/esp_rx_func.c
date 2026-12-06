/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mac_filter_en;
extern uint8_t tx_cbw40m_en;

extern void set_macrxfilter(uint32_t);
extern void setmacaddr(uint32_t, uint32_t);
extern void rftest_set_chan(uint32_t, uint32_t);
extern int phy_printf(const char *, ...);
extern uint32_t WifiRxStart(uint32_t);

typedef uint32_t rx_word_t __attribute__((__may_alias__));

uint32_t esp_rx_func(void *arg)
{
    const unsigned char *bytes = arg;
    const rx_word_t *words = arg;

    set_macrxfilter(mac_filter_en);
    setmacaddr(UINT32_C(0x0134fe18), UINT32_C(0x05040302));
    rftest_set_chan(bytes[0], tx_cbw40m_en ? 2u : 0u);

    uint32_t rate = words[1];
    int32_t channel = (int32_t)words[0];
    phy_printf("wifi rx start: channel is %d, rate is 0x%x\n",
               (int)channel, (unsigned int)rate);

    return WifiRxStart(words[1]);
}
