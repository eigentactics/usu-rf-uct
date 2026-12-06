/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];
extern const uint8_t *g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern void *esp_mesh_appie;
extern uint8_t g_mesh_is_started;

extern void wDev_Mesh_Disable_Tsf(void);
extern void pp_unregister_tx_cb(uint32_t);

typedef void *mesh_ptr __attribute__((__may_alias__));
typedef void (*mesh_osi_fn)(void *) __attribute__((__may_alias__));

int ieee80211_mesh_quick_deinit(void (*deinit_cb)(void))
{
    mesh_ptr volatile *const state =
        (mesh_ptr volatile *)(void *)(g_ic + 116);
    const uint8_t *const volatile *const osi = &g_osi_funcs_p;
    void *const volatile *const global_lock = &g_wifi_global_lock;
    const uint8_t *table;
    void *arg;
    mesh_osi_fn fn;

    if (*state == 0 || deinit_cb == 0)
        return 258;

    wDev_Mesh_Disable_Tsf();

    table = *osi;
    arg = *global_lock;
    fn = *(const volatile mesh_osi_fn *)(const void *)(table + 84);
    fn(arg);

    table = *osi;
    arg = *state;
    fn = *(const volatile mesh_osi_fn *)(const void *)(table + 176);
    fn(arg);

    *(volatile uint8_t *)(g_ic + 532) = 1;
    table = *osi;
    arg = *global_lock;
    *state = 0;
    fn = *(const volatile mesh_osi_fn *)(const void *)(table + 88);
    fn(arg);

    esp_mesh_appie = 0;
    pp_unregister_tx_cb(10);
    pp_unregister_tx_cb(11);
    deinit_cb();
    g_mesh_is_started = 0;
    return 0;
}
