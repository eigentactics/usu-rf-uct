/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Opt-in local cert-test workload (C3_CERT_LOCAL=ON; evidence/c3-cert-01).
 *
 * Replaces the BLE workload in the same image: Bluetooth and Wi-Fi are never started. The image
 * uses the non-default CONFIG_ESP_PHY_ENABLE_CERT_TEST=y, which the baseline sdkconfig.defaults
 * already sets, so librftest.a and libbttestmode.a are linked. The workload runs the start-up of
 * ESP-IDF's examples/phy/cert_test, without its console:
 *   esp_wifi_power_domain_on(); esp_phy_rftest_config(1); esp_phy_rftest_init();
 * then caps the PHY's Wi-Fi TX power at 10 dBm (phy_set_most_tpw, the setter that
 * esp_wifi_set_max_tx_power uses, in 0.25 dBm units) and reads the cap back. Any value above
 * 10 dBm fails the run. No TX command (Wi-Fi or BLE packets, tones, continuous TX) is issued.
 * The workload then idles for a short period and finishes.
 *
 * Console markers, compared between images by tools/ble-board-pair.py --adv-only
 * --pass-marker cert_local:
 *   BLE PASS <step>, BLE FAIL <reason>, BLE VALUE <name>=<value>
 *   === BLE diagnostic finished without test errors ===   (or === BLE diagnostic failed ===)
 */
#include <stdint.h>
#include <stdio.h>

#include "esp_phy_cert_test.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#if !CONFIG_ESP_PHY_ENABLE_CERT_TEST
#error "C3_CERT_LOCAL needs CONFIG_ESP_PHY_ENABLE_CERT_TEST=y"
#endif

#define CERT_LOCAL_MAX_TX_QDBM 40 /* 10 dBm in 0.25 dBm units */
#define CERT_LOCAL_IDLE_MS 3000

/* libphy: the PHY's maximum Wi-Fi TX power (0.25 dBm), as used by esp_wifi_{set,get}_max_tx_power. */
extern void phy_set_most_tpw(int8_t qdbm);
extern int8_t phy_get_most_tpw(void);

static int failures;

static bool tx_rule(const char *when)
{
    int8_t power = phy_get_most_tpw();
    printf("BLE VALUE %s phy_max_tx_qdbm=%d\n", when, power);
    if (power > CERT_LOCAL_MAX_TX_QDBM) {
        failures++;
        printf("BLE FAIL tx_rule max_tx_qdbm=%d\n", power);
        return false;
    }
    printf("BLE PASS tx_rule_%s\n", when);
    return true;
}

void c3_cert_local(void)
{
    esp_wifi_power_domain_on();
    printf("BLE PASS power_domain_on\n");
    esp_phy_rftest_config(1);
    printf("BLE PASS rftest_config\n");
    esp_phy_rftest_init();
    printf("BLE PASS rftest_init\n");
    phy_set_most_tpw(CERT_LOCAL_MAX_TX_QDBM);
    if (tx_rule("init")) {
        vTaskDelay(pdMS_TO_TICKS(CERT_LOCAL_IDLE_MS));
        tx_rule("idle");
    }
    if (failures == 0) {
        printf("BLE PASS cert_local\n");
        puts("=== BLE diagnostic finished without test errors ===");
    } else {
        puts("=== BLE diagnostic failed ===");
    }
}
