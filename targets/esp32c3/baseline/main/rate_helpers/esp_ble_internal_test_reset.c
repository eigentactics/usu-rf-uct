/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

extern void llm_csa_set(uint32_t);
extern void sdk_config_set_derived_opts(void);
extern void esp_ble_disable_adv_delay(uint32_t);
extern void esp_ble_switch_phy_coded(uint32_t);
extern void esp_ble_dis_privacy_err_report(uint32_t);
extern void esp_ble_enable_scan_forever(uint32_t);
extern void ble_ext_config_init(void);
extern void bt_bb_tx_cca_set(uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t, uint32_t, uint32_t,
                            uint32_t, uint32_t);
extern void bt_bb_set_rx_sense(uint32_t, uint32_t, uint32_t);
extern uint32_t bt_bb_set_max_gain(uint32_t, uint32_t);

uint32_t esp_ble_internal_test_reset(void)
{
    typedef void (*module_fn)(void);
    typedef const uint8_t *(*platform_fn)(void);

    llm_csa_set(0);
    ((module_fn)r_modules_funcs_p[492 / 4])();
    sdk_config_set_derived_opts();
    esp_ble_disable_adv_delay(0);
    esp_ble_switch_phy_coded(0);
    esp_ble_dis_privacy_err_report(1);
    esp_ble_enable_scan_forever(0);
    ble_ext_config_init();

    const uint8_t *config = ((platform_fn)r_plf_funcs_p[240 / 4])();
    if (config[25] == 1)
        bt_bb_tx_cca_set(0, 0, 0, 0, 0, 0, 0, 0, 0, 0);

    bt_bb_set_rx_sense(0, 0, 0);
    return bt_bb_set_max_gain(0, 0);
}
