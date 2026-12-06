/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "pp/if_hwctrl.h"
#include "pp/trc.h"

extern uint8_t s_is_6m;
extern uint8_t g_mesh_is_started;
extern uint8_t g_mesh_is_root;

extern struct trc *rc_enable_trc(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t rc_disable_trc(uint32_t, uint32_t, uint32_t);
extern uint32_t rcUpdateAMPDUParam(uint32_t, uint32_t, uint32_t, uint32_t);
extern void rcUpdatePhyMode(void *, int8_t, uint32_t, uint32_t, uint32_t);

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

#define P(field) offsetof(struct ic_trc_params, field)

/* Enable or disable the rate-control state of a peer. `arg` is a struct
   ic_trc_params, read through a byte view with its pinned offsets. */
void ic_set_trc(void *arg)
{
    const uint8_t *p = arg;
    uint8_t enable = p[P(enable)];
    uint32_t ifx = p[P(ifx)];
    uint32_t peer = load_u32(p + P(addr));
    uint32_t index = p[P(index)];

    if (enable == 0) {
        (void)rc_disable_trc(ifx, peer, index);
        return;
    }

    /* The low byte of the AID is rc_enable_trc()'s flags argument. */
    uint32_t flags = p[P(aid)];
    const uint8_t *override = (const uint8_t *)(uintptr_t)load_u32(p + P(lr_rates));
    struct trc *trc = rc_enable_trc(ifx, peer, index, flags);
    if (trc == 0)
        return;

    ifx = p[P(ifx)];
    uint32_t rate = if_ctrl[ifx].no_11b_rate;
    if (g_mesh_is_started && (ifx != 0 || !g_mesh_is_root))
        rate = s_is_6m;

    /* The HT A-MPDU parameters: maximum length exponent and density. */
    uint32_t ampdu = p[P(htparam)];
    (void)rcUpdateAMPDUParam((uint32_t)(uintptr_t)trc, p[P(phy_type)],
                            ampdu & 3u, (ampdu >> 2) & 7u);

    trc->phy_mode = p[P(phy_type)];
    if (override != 0) {
        trc->rs_nrate = override[1];
        if (override[0] != 0)
            trc->phy_mode = TRC_PHY_LR;
    }

    uint32_t mode = (load_u32(p + P(rssi)) + 96u) & 255u;
    uint32_t phy_arg4 = p[P(sig)];
    uint32_t phy_arg3 = p[P(max_rate)];
    int8_t signed_mode = (int8_t)((int)mode - (mode >= 128u ? 256 : 0));
    rcUpdatePhyMode(trc, signed_mode, rate, phy_arg3, phy_arg4);
}
