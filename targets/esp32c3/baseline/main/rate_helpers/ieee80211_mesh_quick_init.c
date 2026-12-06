/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern const uint8_t *g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern void *esp_mesh_appie;
extern uint32_t g_mesh_init_ps_type;
extern uint8_t esp_mesh_ps_duty[27];
extern uint8_t g_mesh_is_started;

extern void pp_register_tx_cb(void *, uint32_t, uint32_t);
extern void ieee80211_hostapd_data_txcb(void);
extern void ieee80211_init_mesh_assoc_ie(uint8_t *, void *, uint32_t);
extern void esp_wifi_internal_set_msdu_lifetime(uint32_t, uint32_t);
extern void esp_wifi_internal_set_retry_counter(uint32_t, uint32_t);
extern void wDev_Mesh_Enable_Tsf(void);
extern void ieee80211_recv_action_register(uint32_t, uint32_t, void *);
extern int ieee80211_public_action_recv_mesh_awake(void *, void *,
                                                  uint8_t *, uint8_t *);

/* Keep both calls to the external memset, including the one after zalloc. */
extern void *mesh_init_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t mesh_u16 __attribute__((__may_alias__));
typedef uint32_t mesh_u32 __attribute__((__may_alias__));
typedef void *(*mesh_zalloc_fn)(size_t) __attribute__((__may_alias__));
typedef void (*mesh_lock_fn)(void *) __attribute__((__may_alias__));

int ieee80211_mesh_quick_init(void (*init_cb)(void), void *tx_cb,
                             uint32_t assoc_arg)
{
    if (init_cb == NULL || tx_cb == NULL)
        return 258;

    if (*(const volatile mesh_u32 *)(g_ic + 116) != 0)
        return 0;

    pp_register_tx_cb(tx_cb, 10, 0);
    pp_register_tx_cb((void *)ieee80211_hostapd_data_txcb, 11, 0);

    uint8_t *appie = (*(const mesh_zalloc_fn *)(g_osi_funcs_p + 372))(73);
    if (appie == NULL)
        return 257;

    _Alignas(4) uint8_t assoc[58];
    mesh_init_memset(appie, 0, 73);
    mesh_init_memset(assoc, 0, sizeof assoc);
    *(mesh_u32 *)(assoc + 8) = UINT32_MAX;
    *(mesh_u16 *)(assoc + 12) = UINT16_MAX;
    *(mesh_u16 *)(assoc + 28) = 0x8888;
    assoc[37] = 0x88;
    assoc[44] = 0x88;
    ieee80211_init_mesh_assoc_ie(appie + 2, assoc, assoc_arg);

    (*(const mesh_lock_fn *)(g_osi_funcs_p + 84))(g_wifi_global_lock);
    *(volatile mesh_u32 *)(g_ic + 116) = (uint32_t)(uintptr_t)appie;
    *(volatile mesh_u16 *)appie = 71;
    *(volatile uint8_t *)(g_ic + 532) = 1;
    (*(const mesh_lock_fn *)(g_osi_funcs_p + 88))(g_wifi_global_lock);

    init_cb();
    *(void *volatile *)&esp_mesh_appie = appie;
    uint32_t ps_type = *(const volatile uint32_t *)&g_mesh_init_ps_type;
    *(volatile mesh_u16 *)appie = 71;

    esp_wifi_internal_set_msdu_lifetime(512, ps_type == 0 ? 768 : 1280);
    esp_wifi_internal_set_retry_counter(11, 11);
    wDev_Mesh_Enable_Tsf();

    *(volatile mesh_u32 *)esp_mesh_ps_duty = UINT32_C(0xff0a0a01);
    *(volatile mesh_u16 *)(esp_mesh_ps_duty + 4) = UINT16_MAX;
    *(volatile uint8_t *)(esp_mesh_ps_duty + 6) = 0xff;
    *(volatile uint8_t *)(esp_mesh_ps_duty + 14) = 10;

    ieee80211_recv_action_register(
        4, 9, (void *)ieee80211_public_action_recv_mesh_awake);
    g_mesh_is_started = 1;
    return 0;
}
