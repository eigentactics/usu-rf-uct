/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "core/wifi_menuconfig.h"

extern uint32_t trc_init(uint32_t);
extern uint32_t lmacInit(void);
extern uint32_t pp_attach(uint32_t);
extern uint32_t wDev_Rxbuf_Init(uint32_t);
extern uint32_t pm_attach(void);
extern uint32_t ic_deinit(void);
extern uint32_t pm_enable_sta_disconnected_power_management(uint32_t);

extern void esp_wifi_internal_on_coex_start(void);
extern void esp_wifi_internal_on_coex_schm_phase(void);

int ic_init(uint32_t rxbuf_arg, uint32_t pp_arg, uint32_t trc_arg)
{
    (void)trc_init(trc_arg);
    (void)lmacInit();

    uint32_t status = pp_attach(pp_arg);
    if (status == 0)
        status = wDev_Rxbuf_Init(rxbuf_arg);

    if (status != 0) {
        (void)ic_deinit();
        return (int)status;
    }

    (void)pm_attach();
    (void)g_osi_funcs_p->_coex_register_start_cb(
        (int (*)(void))esp_wifi_internal_on_coex_start);
    (void)g_osi_funcs_p->_coex_schm_register_cb(
        0, (int (*)(int))esp_wifi_internal_on_coex_schm_phase);

    if (g_wifi_menuconfig.sta_disconnected_pm != 0)
        (void)pm_enable_sta_disconnected_power_management(1);

    return 0;
}
