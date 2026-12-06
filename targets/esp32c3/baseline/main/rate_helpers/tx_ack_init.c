/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ack_ap_addr0;
extern uint32_t ack_ap_addr1;
extern uint32_t ack_tx_rate;
extern uint32_t ack_tx_length;
extern uint32_t test_tx_rate;

extern uint32_t HTsigAddrGet(uint32_t);
extern void set_macrxfilter(uint32_t);
extern void get_macaddr(void *);
extern uint32_t fill_txdataframe(uint32_t, uint32_t, void *, void *,
                                uint32_t, void *, void *);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t tx_ack_init(void *addr0, void *addr1, uint32_t rate,
                     uint32_t length, uint32_t gi, uint32_t use_default_mac)
{
    uint32_t mac[2] = {UINT32_C(0x0134fe18), UINT32_C(0x05040302)};
    uint32_t frame_out[2];
    volatile uint32_t *htsig = (volatile uint32_t *)(uintptr_t)HTsigAddrGet(10);

    ack_ap_addr0 = (uint32_t)(uintptr_t)addr0;
    ack_ap_addr1 = (uint32_t)(uintptr_t)addr1;
    ack_tx_rate = rate;
    ack_tx_length = length;
    set_macrxfilter(1);

    if (use_default_mac == 0)
        get_macaddr(mac);

    MMIO32(0x60033040) = mac[0];
    MMIO32(0x60033044) = mac[1];
    MMIO32(0x60033c78) |= UINT32_C(0x00000002);
    test_tx_rate = rate;

    uint32_t result = fill_txdataframe(1, length, addr0, addr1,
                                       UINT32_C(0x74657373),
                                       &frame_out[0], &frame_out[1]);

    *htsig = (*htsig & UINT32_C(0xffffff7f)) | ((gi & UINT32_C(1)) << 7);
    MMIO32(0x60033084) &= UINT32_C(0x1fffffff);
    MMIO32(0x60033080) &= UINT32_C(0xefffffff);
    MMIO32(0x60033084) |= UINT32_C(0x80000000);
    MMIO32(0x60033c44) =
        (MMIO32(0x60033c44) & UINT32_C(0xffff00ff)) | UINT32_C(0x00004000);
    MMIO32(0x60033c44) =
        (MMIO32(0x60033c44) & UINT32_C(0xffffff00)) | UINT32_C(0x00000040);

    return result;
}
