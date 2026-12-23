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
 * 10 dBm fails the run. By default no TX command (Wi-Fi or BLE packets, tones, continuous TX) is
 * issued; the workload idles for a short period and finishes. Two opt-in steps follow the init:
 *   C3_CERT_RX (C3_CERT_STEPS contains rx): Wi-Fi RX test, esp_phy_wifi_rx(1, 1 Mbps), receive-only,
 *     for CERT_LOCAL_RX_MS, then cmdstop (esp_phy_test_start_stop(0)); no RX result is read.
 *   C3_CERT_CFG (C3_CERT_STEPS contains cfg): the cert-test configuration calls that transmit nothing:
 *     esp_phy_tx_contin_en(false), esp_phy_cbw40m_en(false), and esp_phy_get_rx_result() after the RX
 *     tests (its counts describe received frames and are not printed).
 *   C3_CERT_BLERX (C3_CERT_STEPS contains blerx): BLE RX test, esp_phy_ble_rx(1, 0x71764129, 1 Mbps)
 *     (the example's defaults: RF channel index 1), receive-only, for CERT_LOCAL_RX_MS, then cmdstop.
 *   C3_CERT_TX (C3_CERT_STEPS contains tx): one bounded Wi-Fi TX burst, esp_phy_wifi_tx on channel 1
 *     at 1 Mbps with CERT_LOCAL_TX_BACKOFF (0.25 dB units) below the 1 Mbps target power, at most
 *     CERT_LOCAL_TX_PACKETS packets, then cmdstop. The backoff arithmetic is in evidence/c3-cert-01.
 *   C3_CERT_REF (C3_CERT_STEPS is ref; a separate reference image, no cert-test step): Wi-Fi STA
 *     through esp_wifi with esp_wifi_set_max_tx_power(40) (10 dBm, read back) on channel 1, three
 *     active scans of channel 1 (probe requests at 1 Mbps), then stop; the RSSI reference for the
 *     TX burst's power check (evidence/c3-cert-01).
 * Each test runs in its own task, as in the example's console commands; a test that does not return
 * within its limit after cmdstop fails the run.
 *
 * Console markers, compared between images by tools/ble-board-pair.py --adv-only
 * --pass-marker cert_local:
 *   BLE PASS <step>, BLE FAIL <reason>, BLE VALUE <name>=<value>
 *   === BLE diagnostic finished without test errors ===   (or === BLE diagnostic failed ===)
 */
#include <stdint.h>
#include <stdio.h>

#include "esp_phy_cert_test.h"
#include "esp_task.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

#if !CONFIG_ESP_PHY_ENABLE_CERT_TEST
#error "C3_CERT_LOCAL needs CONFIG_ESP_PHY_ENABLE_CERT_TEST=y"
#endif

#define CERT_LOCAL_MAX_TX_QDBM 40 /* 10 dBm in 0.25 dBm units */
#define CERT_LOCAL_IDLE_MS 3000
#define CERT_LOCAL_CHANNEL 1
#define CERT_LOCAL_RX_MS 3000
#define CERT_LOCAL_BLE_CHANNEL 1          /* esp_phy_ble_rx channel index, the example's default */
#define CERT_LOCAL_BLE_SYNCW 0x71764129u  /* the example's default access word */
#define CERT_LOCAL_TX_BACKOFF 48 /* 12 dB: 20 dBm 1 Mbps target - 12 dB = 8 dBm */
#define CERT_LOCAL_TX_PACKETS 5 /* 5 commanded = 10 frames on air (evidence/c3-cert-01) */
#define CERT_LOCAL_TX_LEN 1111 /* a distinctive PSDU length for the count-only power check */
#define CERT_LOCAL_TX_DELAY_US 10000
#define CERT_LOCAL_STOP_MS 5000
#define CERT_TASK_PRIO 2 /* as in examples/phy/cert_test */

/* libphy: the PHY's maximum Wi-Fi TX power (0.25 dBm), as used by esp_wifi_{set,get}_max_tx_power. */
extern void phy_set_most_tpw(int8_t qdbm);
extern int8_t phy_get_most_tpw(void);

static int failures;

#if C3_CERT_RX || C3_CERT_TX || C3_CERT_BLERX
static SemaphoreHandle_t test_done;

__attribute__((unused)) static void cert_blerx_task(void *arg)
{
    (void)arg;
    esp_phy_ble_rx(CERT_LOCAL_BLE_CHANNEL, CERT_LOCAL_BLE_SYNCW, PHY_BLE_RATE_1M);
    xSemaphoreGive(test_done);
    vTaskDelete(NULL);
}

__attribute__((unused)) static void cert_rx_task(void *arg)
{
    (void)arg;
    esp_phy_wifi_rx(CERT_LOCAL_CHANNEL, PHY_RATE_1M);
    xSemaphoreGive(test_done);
    vTaskDelete(NULL);
}

__attribute__((unused)) static void cert_tx_task(void *arg)
{
    (void)arg;
    esp_phy_wifi_tx(CERT_LOCAL_CHANNEL, PHY_RATE_1M, CERT_LOCAL_TX_BACKOFF, CERT_LOCAL_TX_LEN,
                    CERT_LOCAL_TX_DELAY_US, CERT_LOCAL_TX_PACKETS);
    xSemaphoreGive(test_done);
    vTaskDelete(NULL);
}

/* Start one test task, let it run for run_ms, issue cmdstop and wait for the task to return. */
static void cert_test(const char *name, TaskFunction_t task, uint32_t run_ms)
{
    /* Above the test task, so cmdstop is issued on time even if the test busy-polls. */
    vTaskPrioritySet(NULL, CERT_TASK_PRIO + 1);
    esp_phy_test_start_stop(3);
    if (xTaskCreate(task, name, 1024 * 20, NULL, CERT_TASK_PRIO, NULL) != pdPASS) {
        failures++;
        printf("BLE FAIL %s task\n", name);
        return;
    }
    vTaskDelay(pdMS_TO_TICKS(run_ms));
    esp_phy_test_start_stop(0);
    bool returned = xSemaphoreTake(test_done, pdMS_TO_TICKS(CERT_LOCAL_STOP_MS)) == pdTRUE;
    vTaskPrioritySet(NULL, ESP_TASK_MAIN_PRIO);
    if (!returned) {
        failures++;
        printf("BLE FAIL %s did not return after cmdstop\n", name);
        return;
    }
    printf("BLE PASS %s\n", name);
}
#endif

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

#if C3_CERT_REF
#include "esp_event.h"
#include "esp_wifi.h"

static bool ref_step(const char *name, esp_err_t err)
{
    if (err != ESP_OK) {
        failures++;
        printf("BLE FAIL %s rc=0x%x\n", name, err);
        return false;
    }
    printf("BLE PASS %s\n", name);
    return true;
}

static void cert_reference(void)
{
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    int8_t power = 0;
    uint8_t primary = 0;
    wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
    if (ref_step("event_loop", esp_event_loop_create_default()) && ref_step("wifi_init", esp_wifi_init(&init)) &&
        ref_step("wifi_storage", esp_wifi_set_storage(WIFI_STORAGE_RAM)) &&
        ref_step("wifi_mode_sta", esp_wifi_set_mode(WIFI_MODE_STA)) && ref_step("wifi_start", esp_wifi_start()) &&
        ref_step("wifi_max_tx", esp_wifi_set_max_tx_power(CERT_LOCAL_MAX_TX_QDBM)) &&
        ref_step("wifi_channel", esp_wifi_set_channel(CERT_LOCAL_CHANNEL, WIFI_SECOND_CHAN_NONE)) &&
        ref_step("wifi_get_tx", esp_wifi_get_max_tx_power(&power)) &&
        ref_step("wifi_get_channel", esp_wifi_get_channel(&primary, &second))) {
        printf("BLE VALUE ref wifi_max_tx_qdbm=%d wifi_channel=%u\n", power, primary);
        if (power > CERT_LOCAL_MAX_TX_QDBM || primary != CERT_LOCAL_CHANNEL) {
            failures++;
            printf("BLE FAIL radio_rule max_tx_qdbm=%d channel=%u\n", power, primary);
        } else {
            for (int i = 0; i < 3; i++) {
                /* Probe requests only; no scan result is read. */
                wifi_scan_config_t scan = {.channel = CERT_LOCAL_CHANNEL, .scan_type = WIFI_SCAN_TYPE_ACTIVE};
                ref_step("ref_scan", esp_wifi_scan_start(&scan, true));
            }
        }
    }
    esp_wifi_stop();
    esp_wifi_deinit();
}
#endif

void c3_cert_local(void)
{
#if C3_CERT_REF
    cert_reference();
    if (failures == 0) {
        printf("BLE PASS cert_local\n");
        puts("=== BLE diagnostic finished without test errors ===");
    } else {
        puts("=== BLE diagnostic failed ===");
    }
    return;
#endif
    esp_wifi_power_domain_on();
    printf("BLE PASS power_domain_on\n");
    esp_phy_rftest_config(1);
    printf("BLE PASS rftest_config\n");
    esp_phy_rftest_init();
    printf("BLE PASS rftest_init\n");
    phy_set_most_tpw(CERT_LOCAL_MAX_TX_QDBM);
    if (tx_rule("init")) {
#if C3_CERT_RX || C3_CERT_TX || C3_CERT_BLERX
        test_done = xSemaphoreCreateBinary();
#endif
#if C3_CERT_CFG
        esp_phy_tx_contin_en(false);
        printf("BLE PASS tx_contin_off\n");
        esp_phy_cbw40m_en(false);
        printf("BLE PASS cbw20\n");
#endif
#if C3_CERT_RX
        cert_test("wifi_rx", cert_rx_task, CERT_LOCAL_RX_MS);
        tx_rule("rx");
#endif
#if C3_CERT_BLERX
        cert_test("ble_rx", cert_blerx_task, CERT_LOCAL_RX_MS);
        tx_rule("blerx");
#endif
#if C3_CERT_CFG
        {
            esp_phy_rx_result_t result = {0};
            esp_phy_get_rx_result(&result);
            printf("BLE PASS rx_result\n");
        }
#endif
#if C3_CERT_TX
        if (failures == 0 && tx_rule("before_tx")) {
            /* The burst is bounded by its packet count; cmdstop follows in any case. */
            cert_test("wifi_tx_burst", cert_tx_task,
                      CERT_LOCAL_TX_PACKETS * (CERT_LOCAL_TX_DELAY_US / 1000 + 5) + 500);
            tx_rule("tx");
        }
#endif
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
