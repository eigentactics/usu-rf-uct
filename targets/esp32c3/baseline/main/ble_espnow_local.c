/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Opt-in local ESP-NOW peer-table workload (C3_ESPNOW_LOCAL=ON; evidence/c3-snowball-02-reach).
 *
 * Replaces the BLE workload in the same image: Bluetooth is never started. Wi-Fi starts in STA mode,
 * never connects or scans, and is pinned to channel 1 with a 10 dBm TX cap (both read back; any
 * other value fails the run before ESP-NOW starts). ESP-NOW then runs its local peer-table API with
 * a throwaway PMK and LMKs on a locally administered peer address: init, encrypted add, get, modify
 * (new LMK), modify (unencrypted), peer count, delete, deinit. A second, short Wi-Fi session re-inits
 * with wifi_init_config_t.privacy_enhancements set (the public field behind
 * CONFIG_ESP_WIFI_PRIVACY_ENHANCEMENTS_ENABLED), under the same channel/TX gate, and runs esp_now_init
 * and esp_now_deinit only: with privacy enhancements on, esp_now_init has the Wi-Fi task restore the
 * default STA MAC. esp_now_send is never called, so no ESP-NOW frame is transmitted.
 *
 * Reaches esp_now_init's IPC callback wifi_sta_restore_default_mac_wrapper and mt_set_lmk (encrypted
 * add and modify). Console markers, compared between images by tools/ble-board-pair.py --adv-only
 * --pass-marker espnow_local:
 *   BLE PASS <step>, BLE FAIL <reason>, BLE VALUE <name>=<value>
 *   === BLE diagnostic finished without test errors ===   (or === BLE diagnostic failed ===)
 */
#include <stdio.h>
#include <string.h>

#include "esp_event.h"
#include "esp_now.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define ESPNOW_LOCAL_CHANNEL 1
#define ESPNOW_LOCAL_MAX_TX_QDBM 40 /* 10 dBm in 0.25 dBm units */

/* Throwaway keys and a locally administered unicast address (no such device exists). */
static const uint8_t local_pmk[ESP_NOW_KEY_LEN] = "snowball03-pmk0";
static const uint8_t local_lmk_a[ESP_NOW_KEY_LEN] = "snowball03-lmkA";
static const uint8_t local_lmk_b[ESP_NOW_KEY_LEN] = "snowball03-lmkB";
static const uint8_t local_peer[ESP_NOW_ETH_ALEN] = {0x02, 0x53, 0x4e, 0x42, 0x30, 0x33};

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

static void espnow_steps(void)
{
    if (!step("espnow_init", esp_now_init())) {
        return;
    }
    uint32_t version = 0;
    if (step("espnow_version", esp_now_get_version(&version))) {
        printf("BLE VALUE espnow_version=%u\n", (unsigned)version);
    }
    step("espnow_set_pmk", esp_now_set_pmk(local_pmk));

    esp_now_peer_info_t peer = {.channel = ESPNOW_LOCAL_CHANNEL, .ifidx = WIFI_IF_STA, .encrypt = true};
    memcpy(peer.peer_addr, local_peer, sizeof local_peer);
    memcpy(peer.lmk, local_lmk_a, sizeof local_lmk_a);
    step("espnow_add_encrypted", esp_now_add_peer(&peer));

    esp_now_peer_info_t got = {0};
    if (step("espnow_get_peer", esp_now_get_peer(local_peer, &got))) {
        printf("BLE VALUE peer_encrypt=%d peer_channel=%u peer_ifidx=%d\n", got.encrypt, got.channel, got.ifidx);
    }
    memcpy(peer.lmk, local_lmk_b, sizeof local_lmk_b);
    step("espnow_mod_new_lmk", esp_now_mod_peer(&peer));
    esp_now_peer_num_t num = {0};
    if (step("espnow_peer_num", esp_now_get_peer_num(&num))) {
        printf("BLE VALUE peers_total=%d peers_encrypted=%d\n", num.total_num, num.encrypt_num);
    }
    peer.encrypt = false;
    step("espnow_mod_unencrypted", esp_now_mod_peer(&peer));
    if (step("espnow_peer_num_after", esp_now_get_peer_num(&num))) {
        printf("BLE VALUE peers_total=%d peers_encrypted=%d\n", num.total_num, num.encrypt_num);
    }
    printf("BLE VALUE peer_exists=%d\n", esp_now_is_peer_exist(local_peer));
    step("espnow_del_peer", esp_now_del_peer(local_peer));
    printf("BLE VALUE peer_exists_after=%d\n", esp_now_is_peer_exist(local_peer));
    step("espnow_deinit", esp_now_deinit());
}

/* Start Wi-Fi in STA mode and pin channel 1 / 10 dBm, read back; false (and a failure) otherwise. */
static bool wifi_up(bool privacy)
{
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    init.privacy_enhancements = privacy;
    if (!(step(privacy ? "wifi_init_privacy" : "wifi_init", esp_wifi_init(&init)) &&
          step("wifi_storage", esp_wifi_set_storage(WIFI_STORAGE_RAM)) &&
          step("wifi_mode_sta", esp_wifi_set_mode(WIFI_MODE_STA)) &&
          step("wifi_start", esp_wifi_start()))) {
        return false;
    }
    /* Radio rule: channel 1 and at most 10 dBm, read back before anything else runs. */
    int8_t power = 0;
    uint8_t primary = 0;
    wifi_second_chan_t second = WIFI_SECOND_CHAN_NONE;
    bool radio = step("wifi_max_tx", esp_wifi_set_max_tx_power(ESPNOW_LOCAL_MAX_TX_QDBM)) &&
                 step("wifi_channel", esp_wifi_set_channel(ESPNOW_LOCAL_CHANNEL, WIFI_SECOND_CHAN_NONE)) &&
                 step("wifi_get_tx", esp_wifi_get_max_tx_power(&power)) &&
                 step("wifi_get_channel", esp_wifi_get_channel(&primary, &second));
    printf("BLE VALUE privacy=%d wifi_max_tx_qdbm=%d wifi_channel=%u\n", privacy, power, primary);
    if (radio && (power > ESPNOW_LOCAL_MAX_TX_QDBM || primary != ESPNOW_LOCAL_CHANNEL)) {
        failures++;
        printf("BLE FAIL radio_rule max_tx_qdbm=%d channel=%u\n", power, primary);
        return false;
    }
    return radio;
}

static void wifi_down(void)
{
    step("wifi_stop", esp_wifi_stop());
    step("wifi_deinit", esp_wifi_deinit());
}

void c3_espnow_local(void)
{
    if (step("event_loop", esp_event_loop_create_default())) {
        if (wifi_up(false)) {
            espnow_steps();
        }
        wifi_down();
        if (failures == 0 && wifi_up(true)) {
            if (step("espnow_init_privacy", esp_now_init())) {
                step("espnow_deinit_privacy", esp_now_deinit());
            }
        }
        wifi_down();
    }
    if (failures == 0) {
        printf("BLE PASS espnow_local\n");
        puts("=== BLE diagnostic finished without test errors ===");
    } else {
        puts("=== BLE diagnostic failed ===");
    }
}
