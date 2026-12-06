/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint8_t SnifGlob[32];
extern uint32_t g_SC_Select;
extern void *psni_info;
extern uint32_t g_channel_timer_init;
extern uint32_t CHANGE_CH_FREQ;
extern uint8_t channel_timer[20];
extern void **g_osi_funcs_p;

extern uint64_t __lshrdi3(uint64_t value, int shift);
extern int esp_wifi_set_channel(uint8_t primary, int secondary);
extern int sc_printf(const char *format, ...);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t sc_listen_next_channel(void)
{
    unsigned channel = SnifGlob[0];
    uint32_t mask_low = load_le32(SnifGlob + 8);
    uint32_t mask_high = load_le32(SnifGlob + 12);
    uint64_t mask = ((uint64_t)mask_high << 32) | mask_low;

    for (;;) {
        if (channel > 14)
            channel = 1;
        if ((__lshrdi3(mask, (int)channel) & UINT64_C(1)) != 0)
            break;
        ++channel;
    }

    SnifGlob[0] = (uint8_t)(channel + 1);
    SnifGlob[1] = (uint8_t)channel;

    int err = esp_wifi_set_channel((uint8_t)channel, 0);
    if (err != 0)
        sc_printf("smartconfig errno %d@%s %u\n", err, "sc_sniffer.c", 156u);

    if (g_SC_Select == 3 && *(const uint8_t *)psni_info != 0)
        return UINT32_MAX;
    if ((uint8_t)g_channel_timer_init == 0)
        return UINT32_MAX;

    typedef void (*timer_arm_fn)(void *, uint32_t, bool);
    timer_arm_fn timer_arm = (timer_arm_fn)g_osi_funcs_p[56];
    timer_arm(channel_timer, (uint8_t)CHANGE_CH_FREQ, false);
    return 0;
}
