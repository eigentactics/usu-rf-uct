/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 initial radio options.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct phy_config {
    const void *volatile profile;
    const void *volatile channels;
    const struct phy_config *volatile alternate;
    volatile uint32_t has_alternate;
};

extern const struct phy_config *const volatile RAIL_IEEE802154_Phy2p4GHzAntDiv;
extern const struct phy_config *const volatile RAIL_IEEE802154_Phy2p4GHz;
extern void sli_rail_171f424fc160b143d72e8b724c33f1c6(const void *profile);
extern void sli_rail_fc431c63280fcec9c8f1f2616df249e6(void *handle, uint32_t mask, uint32_t options);
extern void sli_rail_2fd87bc1616c65bab5aaf8241d078d01(void *handle, uint32_t first, uint32_t second);

uint32_t sli_rail_98bbf79a9d5372aef3bfc63b8029e5b5(void *handle, uint32_t first, uint32_t second,
                                                 uint32_t third, uint8_t frame_mask)
{
    const struct phy_config *diversity = RAIL_IEEE802154_Phy2p4GHzAntDiv;
    if (diversity) {
        sli_rail_171f424fc160b143d72e8b724c33f1c6(diversity->profile);
        if (diversity->has_alternate) {
            sli_rail_171f424fc160b143d72e8b724c33f1c6(diversity->alternate->profile);
        }
    }
    const struct phy_config *phy = RAIL_IEEE802154_Phy2p4GHz;
    if (phy && phy->has_alternate) {
        sli_rail_171f424fc160b143d72e8b724c33f1c6(phy->alternate->profile);
    }

    uint32_t options = (third << 29) | (second << 16) | (first << 27)
                       | (((uint32_t)frame_mask << 21) & UINT32_C(0x05e00000)) | UINT32_C(0x190);
    sli_rail_fc431c63280fcec9c8f1f2616df249e6(handle, UINT32_C(0x2de10790), options);
    sli_rail_2fd87bc1616c65bab5aaf8241d078d01(handle, 0, 0);
    return 0;
}
