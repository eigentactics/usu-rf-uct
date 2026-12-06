/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_channel_timer_init;
extern uint32_t g_SC_Select;
extern uint8_t channel_timer[20];
extern uint8_t SnifGlob[32];
extern void **g_osi_funcs_p;
extern void *psni_info;
extern void *pETGuideGlob;
extern void *pAKGuideGlob;

extern uint32_t sc_listen_next_channel(void);

uint32_t sc_channel_timer_cb_local(void)
{
    typedef void (*timer_op_t)(void *);
    uint32_t mode;
    unsigned char *guide;

    if (((const unsigned char *)&g_channel_timer_init)[0] == 0)
        return UINT32_MAX;

    ((timer_op_t)g_osi_funcs_p[228 / 4])(channel_timer);

    if (g_SC_Select == 3 && ((const unsigned char *)psni_info)[0] != 0)
        return UINT32_MAX;

    if (sc_listen_next_channel() == UINT32_MAX)
        return UINT32_MAX;

    mode = g_SC_Select;
    if (mode == 0 || mode == 2) {
        guide = pETGuideGlob;
        if (guide[25] == 1) {
            if (guide[24] == SnifGlob[1])
                guide[26] = 1;
            return 0;
        }
    }

    if (mode == 1 || mode == 2) {
        guide = pAKGuideGlob;
        if (guide[28] == 1 && guide[26] == SnifGlob[1])
            guide[29] = 1;
    }

    return 0;
}
