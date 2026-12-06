/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];
extern const uint8_t *g_osi_funcs_p;
extern const uint8_t *net80211_funcs;
extern uint8_t beacon_send_start_flag;
extern uint8_t TmpSTAAPCloseAP;
extern uint32_t BcnIntvl;
extern uint8_t beacon_timer[20];
extern uint8_t g_beacon_dtim_send_mc;
extern uint32_t g_mesh_init_ps_type;
extern uint8_t g_mesh_is_root;

extern uint32_t ic_get_next_tbtt(void);
extern int ieee80211_sta_is_connected(void);
extern int pm_is_open(void);
extern void pwrsave_flushq(void *, uint32_t);

/* The pinned ABI stores these values in aligned 32-bit slots. */
typedef uint32_t slot_u32 __attribute__((__may_alias__));
typedef void *slot_ptr __attribute__((__may_alias__));
typedef void (*callback_fn)(void) __attribute__((__may_alias__));
typedef void (*timer_disarm_fn)(void *) __attribute__((__may_alias__));
typedef void (*timer_arm_fn)(void *, uint32_t, int)
    __attribute__((__may_alias__));

void ieee80211_hostapd_beacon_txcb(void)
{
    volatile uint8_t *const flag = &beacon_send_start_flag;
    const uint8_t old_flag = *flag;
    *flag = (uint8_t)(old_flag & 0xfeu);

    const uint8_t closing = *(const volatile uint8_t *)&TmpSTAAPCloseAP;
    void *const ap = *(const volatile slot_ptr *)(g_ic + 20);

    if (closing != 0) {
        if ((old_flag & 2u) != 0) {
            *flag = (uint8_t)(old_flag & 0xfcu);
            callback_fn cb =
                *(const volatile callback_fn *)(net80211_funcs + 200);
            if (cb != 0)
                cb();
        }
    } else if (!(*(const volatile slot_u32 *)(g_ic + 116) != 0 &&
                 g_mesh_init_ps_type != 0 &&
                 ieee80211_sta_is_connected() != 0 &&
                 g_mesh_is_root == 0 &&
                 pm_is_open() != 0)) {
        const uint32_t next = ic_get_next_tbtt();
        timer_disarm_fn disarm =
            *(const volatile timer_disarm_fn *)(g_osi_funcs_p + 228);
        BcnIntvl = next;
        disarm(beacon_timer);

        const uint8_t *const osi = g_osi_funcs_p;
        const uint32_t interval = BcnIntvl;
        timer_arm_fn arm = *(const volatile timer_arm_fn *)(osi + 224);
        arm(beacon_timer, interval, 0);
    }

    if (ap != 0) {
        void *const queue =
            *(const volatile slot_ptr *)((const uint8_t *)ap + 236);
        if (queue != 0 && g_beacon_dtim_send_mc != 0)
            pwrsave_flushq(queue, 0);
    }
}
