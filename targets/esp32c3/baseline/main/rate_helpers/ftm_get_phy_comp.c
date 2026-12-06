/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ieee80211_sta_is_connected(void);
extern int cnx_is_any_node_connected(void);

#define DECLARE_COMP(role, pair)                              \
    extern int32_t est_PHY_##role##_FTM_COMP_##pair##U_MHZ;     \
    extern int32_t est_PHY_##role##_FTM_COMP_##pair##D_MHZ;     \
    extern int32_t est_PHY_##role##_FTM_COMP_##pair##U_MHZ_DIS; \
    extern int32_t est_PHY_##role##_FTM_COMP_##pair##D_MHZ_DIS

DECLARE_COMP(INIT, 20_20);
DECLARE_COMP(INIT, 20_40);
DECLARE_COMP(INIT, 40_40);
DECLARE_COMP(RESP, 20_20);
DECLARE_COMP(RESP, 20_40);
DECLARE_COMP(RESP, 40_40);

#undef DECLARE_COMP

#define COMP_ROW(role, pair) {                                \
    &est_PHY_##role##_FTM_COMP_##pair##U_MHZ,                  \
    &est_PHY_##role##_FTM_COMP_##pair##D_MHZ,                  \
    &est_PHY_##role##_FTM_COMP_##pair##U_MHZ_DIS,              \
    &est_PHY_##role##_FTM_COMP_##pair##D_MHZ_DIS               \
}

static const int32_t *const phy_comp[2][3][4] = {
    { COMP_ROW(INIT, 20_20), COMP_ROW(INIT, 20_40), COMP_ROW(INIT, 40_40) },
    { COMP_ROW(RESP, 20_20), COMP_ROW(RESP, 20_40), COMP_ROW(RESP, 40_40) }
};

#undef COMP_ROW

int ftm_get_phy_comp(uint32_t role, const uint8_t *chan, uint8_t use_40_40)
{
    unsigned pair = 0;
    unsigned responder = role != 0;

    if (use_40_40 != 0) {
        pair = 2;
    } else {
        uint8_t secondary = chan[1];

        if (secondary == 1) {
            pair = (uint8_t)(chan[0] - 1) <= 8;
        } else if (secondary == 2) {
            pair = (uint8_t)(chan[0] - 5) <= 8;
        }
    }

    int connected = responder ? cnx_is_any_node_connected()
                              : ieee80211_sta_is_connected();
    unsigned column = (connected ? 0u : 2u) + (chan[0] > 10);

    return *phy_comp[responder][pair][column];
}
