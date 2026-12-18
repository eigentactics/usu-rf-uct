/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Opt-in local PHY workload (C3_PHY_LOCAL=ON; evidence/c3-snowball-05).
 *
 * Replaces the BLE workload in the same image: Bluetooth is never started. The image is built with
 * CONFIG_ESP_WIFI_CSI_ENABLED=y (targets/esp32c3/baseline/sdkconfig.phy). Wi-Fi starts in STA mode,
 * pinned to channel 1 with a 10 dBm TX cap (both read back; any other value fails the run first),
 * never connects, and runs, all locally:
 *   - the PHY antenna API: esp_phy_get_ant(), then esp_phy_set_ant() with the same (default)
 *     configuration while the PHY is on; no antenna GPIO is configured;
 *   - the Wi-Fi CSI API: esp_wifi_set_csi_config() with two filter settings, esp_wifi_set_csi()
 *     on and off (no receive callback is registered and nothing is printed from frames);
 *   - one passive scan of channel 1; no scan result is read;
 *   - a 20 s idle period with Wi-Fi on, for the PHY's periodic tracking;
 *   - Wi-Fi stop and deinit, then a second Wi-Fi session with the station's protocol set to
 *     11b/g/n plus LR (Espressif long range) before start, one passive scan, and stop/deinit.
 *
 * Console markers, compared between images by tools/ble-board-pair.py --adv-only
 * --pass-marker phy_local:
 *   BLE PASS <step>, BLE FAIL <reason>, BLE VALUE <name>=<value>
 *   === BLE diagnostic finished without test errors ===   (or === BLE diagnostic failed ===)
 */
#include <stdio.h>
#include <string.h>

#include "esp_event.h"
#include "esp_phy.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#if !CONFIG_ESP_WIFI_CSI_ENABLED
#error "C3_PHY_LOCAL needs CONFIG_ESP_WIFI_CSI_ENABLED=y (targets/esp32c3/baseline/sdkconfig.phy)"
#endif

#define PHY_LOCAL_CHANNEL 1
#define PHY_LOCAL_MAX_TX_QDBM 40 /* 10 dBm in 0.25 dBm units */
#define PHY_LOCAL_IDLE_MS 20000

static int failures;

static bool step(const char *name, esp_err_t err)
{
    if (err != ESP_OK) {
        failures++;
        printf("BLE FAIL %s rc=0x%x\n", name, err);
        return false;
    }
    printf("BLE PASS %s\n", name);
    return true;
}

static bool radio_rule(const char *when)
{
    int8_t power = 0;
    uint8_t primary = 0;
    wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
    bool ok = step("wifi_get_tx", esp_wifi_get_max_tx_power(&power)) &&
              step("wifi_get_channel", esp_wifi_get_channel(&primary, &second));
    printf("BLE VALUE %s wifi_max_tx_qdbm=%d wifi_channel=%u\n", when, power, primary);
    if (ok && (power > PHY_LOCAL_MAX_TX_QDBM || primary != PHY_LOCAL_CHANNEL)) {
        failures++;
        printf("BLE FAIL radio_rule max_tx_qdbm=%d channel=%u\n", power, primary);
        return false;
    }
    return ok;
}

static bool wifi_up(bool long_range)
{
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    return step("wifi_init", esp_wifi_init(&init)) &&
           step("wifi_storage", esp_wifi_set_storage(WIFI_STORAGE_RAM)) &&
           step("wifi_mode_sta", esp_wifi_set_mode(WIFI_MODE_STA)) &&
           (!long_range || step("wifi_protocol_lr", esp_wifi_set_protocol(WIFI_IF_STA, WIFI_PROTOCOL_11B |
                                WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N | WIFI_PROTOCOL_LR))) &&
           step("wifi_start", esp_wifi_start()) &&
           step("wifi_max_tx", esp_wifi_set_max_tx_power(PHY_LOCAL_MAX_TX_QDBM)) &&
           step("wifi_channel", esp_wifi_set_channel(PHY_LOCAL_CHANNEL, WIFI_SECOND_CHAN_NONE)) &&
           radio_rule("start");
}

static void wifi_down(void)
{
    step("wifi_stop", esp_wifi_stop());
    step("wifi_deinit", esp_wifi_deinit());
}

static void phy_steps(void)
{
    esp_phy_ant_config_t ant;
    if (step("phy_get_ant", esp_phy_get_ant(&ant))) {
        printf("BLE VALUE ant rx_mode=%d rx_default=%d tx_mode=%d ant0=%d ant1=%d\n", ant.rx_ant_mode,
               ant.rx_ant_default, ant.tx_ant_mode, ant.enabled_ant0, ant.enabled_ant1);
        step("phy_set_ant", esp_phy_set_ant(&ant));
    }

    wifi_csi_config_t csi = {
        .lltf_en = true, .htltf_en = true, .stbc_htltf2_en = true, .ltf_merge_en = true,
        .channel_filter_en = true, .manu_scale = false, .shift = 0,
    };
    step("csi_config", esp_wifi_set_csi_config(&csi));
    csi.channel_filter_en = false;
    csi.manu_scale = true;
    csi.shift = 4;
    step("csi_config_nofilter", esp_wifi_set_csi_config(&csi));
    step("csi_on", esp_wifi_set_csi(true));
    step("csi_off", esp_wifi_set_csi(false));

    wifi_scan_config_t scan = {.channel = PHY_LOCAL_CHANNEL, .scan_type = WIFI_SCAN_TYPE_PASSIVE};
    scan.scan_time.passive = 300;
    step("scan", esp_wifi_scan_start(&scan, true)); /* no result is read: nothing about other devices */
    radio_rule("scan");
    vTaskDelay(pdMS_TO_TICKS(PHY_LOCAL_IDLE_MS));
    radio_rule("idle");
}

void c3_phy_local(void)
{
    if (step("event_loop", esp_event_loop_create_default())) {
        if (wifi_up(false)) {
            phy_steps();
        }
        wifi_down();
        if (failures == 0 && wifi_up(true)) {
            /* The second session enables 802.11 LR (Espressif long range) for the station. */
            step("lr_scan", esp_wifi_scan_start(&(wifi_scan_config_t){.channel = PHY_LOCAL_CHANNEL,
                                                 .scan_type = WIFI_SCAN_TYPE_PASSIVE}, true));
            vTaskDelay(pdMS_TO_TICKS(2000));
        }
        wifi_down();
    }
    if (failures == 0) {
        printf("BLE PASS phy_local\n");
        puts("=== BLE diagnostic finished without test errors ===");
    } else {
        puts("=== BLE diagnostic failed ===");
    }
}
