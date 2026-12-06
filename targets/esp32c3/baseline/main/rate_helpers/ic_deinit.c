/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t pm_deattach(void);
extern uint32_t wDev_Rxbuf_Deinit(void);
extern uint32_t pp_deattach(void);
extern uint32_t trc_deinit(void);

int ic_deinit(void)
{
    pm_deattach();
    wDev_Rxbuf_Deinit();
    pp_deattach();
    trc_deinit();
    return 0;
}
