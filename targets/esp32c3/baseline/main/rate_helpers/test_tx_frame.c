/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lr_enable;
extern uint8_t phy_tx_pwr_track_en;
extern uint8_t phy_tx_pwr_print_en;
extern uint8_t phy_tx_pwr_correct_en;
extern uint32_t tx_temp_time;
extern uint8_t phy_param[844];

extern volatile uint32_t *Plcp1AddrGet(void *);
extern volatile uint32_t *HTsigAddrGet(void *);
extern volatile uint32_t *HT40LenAddrGet(void *);
extern void tx_a_frame(void *);
extern void tx_pwctrl_background(uint32_t, uint32_t);
extern int rom1_tsens_temp_read(void);
extern int phy_printf(const char *, ...);
extern void ram2_rfpll_cap_track(uint32_t);

/* The original forwards the value left in a0 by the final delay call. */
extern uint32_t ets_delay_us(uint32_t);

uint32_t test_tx_frame(void *frame, void *rate_arg, uint32_t count,
                       uint32_t delay, uint32_t bandwidth, uint32_t flag)
{
    volatile uint32_t *plcp = Plcp1AddrGet(frame);
    volatile uint32_t *htsig = HTsigAddrGet(frame);
    volatile uint32_t *ht40len = HT40LenAddrGet(frame);
    uint32_t result = (uint32_t)(uintptr_t)ht40len;
    uint32_t rate = (uint32_t)(uintptr_t)rate_arg;
    volatile const uint32_t *const timer =
        (volatile const uint32_t *)(uintptr_t)0x60035000u;

    if (rate <= 15u || lr_enable == 1u) {
        *plcp = (*plcp & 0xfffe0fffu) | ((rate << 12) & 0x0001f000u);
        *plcp = *plcp & 0xf9ffffffu;
    } else {
        *plcp = (*plcp & 0xfffe0fffu) | 0x0000b000u;
        *plcp = (*plcp & 0xf9ffffffu) | 0x02000000u;
        *htsig = (*htsig & 0xffffff80u) | ((rate - 16u) & 0x7fu);
        if (bandwidth == 1u)
            *ht40len = (*ht40len & 0x0fffffffu) | (rate << 28);
    }

    *plcp = (*plcp & 0xf7ffffffu) | ((flag & 1u) << 27);
    *htsig = (*htsig & 0xffffff7fu) | ((bandwidth & 1u) << 7);
    {
        uint32_t word = *plcp;
        *plcp = bandwidth != 0u ? word | 0x20000000u
                                : word & 0xdfffffffu;
    }

    for (uint32_t i = 0; i != count; ++i) {
        tx_a_frame(frame);

        if (phy_tx_pwr_track_en != 0u)
            tx_pwctrl_background(phy_tx_pwr_correct_en, phy_tx_pwr_print_en);

        if (phy_tx_pwr_print_en != 0u) {
            uint32_t now = *timer;
            if (now - tx_temp_time > 999999u) {
                int temperature = rom1_tsens_temp_read();
                phy_printf("%d,", temperature);
                tx_temp_time = *timer;
            }
        }

        if (phy_param[156] != 0u)
            ram2_rfpll_cap_track(phy_param[155]);

        result = ets_delay_us((uint16_t)delay);
    }

    return result;
}
