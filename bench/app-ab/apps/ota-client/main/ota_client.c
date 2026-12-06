/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* OTA client: an ordinary esp_https_ota workload for retail/ours A/B runs (round 5).
 *
 * Partition table: two OTA slots (partitions.csv). On every boot the app reports the running
 * slot and its own image hash, joins CONFIG_APP_WIFI_SSID and, until it has done
 * CONFIG_APP_OTA_CYCLES cycles (a counter in NVS), downloads
 * https://CONFIG_APP_HOST_IP:CONFIG_APP_OTA_PORT/fw.bin (tls_server.py --firmware, certificate
 * checked against the test CA) into the other slot with esp_https_ota_begin/perform/finish
 * (which checks the image header, segments and appended SHA-256), reports the written slot's
 * SHA-256, makes it the boot slot and restarts into it. The host serves the image that was
 * flashed, so each cycle reboots into a fresh copy of the same firmware.
 * Serial: "APP ota boot ...", "APP ota written ...", "APP ota failed ...", "APP ota done ...".
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "app_common.h"
#include "esp_app_desc.h"
#include "esp_https_ota.h"
#include "esp_ota_ops.h"
#include "esp_partition.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"

static void hex(const uint8_t *data, size_t n, char *out)
{
    for (size_t i = 0; i < n; i++) {
        sprintf(out + 2 * i, "%02x", data[i]);
    }
}

static int32_t counter(const char *key, int32_t add)
{
    nvs_handle_t nvs;
    int32_t value = 0;
    if (nvs_open("ota_ab", NVS_READWRITE, &nvs) == ESP_OK) {
        nvs_get_i32(nvs, key, &value);
        if (add) {
            value += add;
            nvs_set_i32(nvs, key, value);
            nvs_commit(nvs);
        }
        nvs_close(nvs);
    }
    return value;
}

static void run_ota(int32_t cycle)
{
    char url[64];
    snprintf(url, sizeof url, "https://%s:%d/fw.bin", CONFIG_APP_HOST_IP, CONFIG_APP_OTA_PORT);
    esp_http_client_config_t http = {
        .url = url,
        .cert_pem = app_ca_pem,
        .timeout_ms = 20000,
        .keep_alive_enable = true,
        .buffer_size = 2048,
    };
    esp_https_ota_config_t config = {.http_config = &http};
    const esp_partition_t *target = esp_ota_get_next_update_partition(NULL);
    printf("APP ota begin cycle=%" PRId32 " target=%s url=%s\n", cycle, target ? target->label : "?", url);
    int64_t start = esp_timer_get_time();
    esp_https_ota_handle_t handle = NULL;
    esp_err_t err = esp_https_ota_begin(&config, &handle);
    int64_t begun = esp_timer_get_time();
    int size = handle ? esp_https_ota_get_image_size(handle) : -1;
    if (err == ESP_OK) {
        do {
            err = esp_https_ota_perform(handle);
        } while (err == ESP_ERR_HTTPS_OTA_IN_PROGRESS);
    }
    int read = handle ? esp_https_ota_get_image_len_read(handle) : -1;
    bool complete = handle && esp_https_ota_is_complete_data_received(handle);
    int64_t downloaded = esp_timer_get_time();
    esp_err_t finish = ESP_FAIL;
    if (err == ESP_OK && complete) {
        finish = esp_https_ota_finish(handle); /* validates the image, sets the boot partition */
    } else if (handle) {
        esp_https_ota_abort(handle);
    }
    int64_t end = esp_timer_get_time();
    if (err != ESP_OK || finish != ESP_OK) {
        counter("fail", 1);
        printf("APP ota failed cycle=%" PRId32 " err=0x%x finish=0x%x size=%d read=%d complete=%d ms=%lld\n", cycle,
               err, finish, size, read, complete, (end - start) / 1000);
        return;
    }
    uint8_t sha[32];
    char sha_hex[65];
    esp_partition_get_sha256(target, sha);
    hex(sha, sizeof sha, sha_hex);
    const esp_partition_t *boot = esp_ota_get_boot_partition();
    printf("APP ota written cycle=%" PRId32 " partition=%s boot=%s bytes=%d size=%d sha=%s begin_ms=%lld "
           "download_ms=%lld finish_ms=%lld kib_s=%lld min_heap=%lu\n", cycle, target->label,
           boot ? boot->label : "?", read, size, sha_hex, (begun - start) / 1000, (downloaded - start) / 1000,
           (end - downloaded) / 1000, downloaded > start ? (int64_t)read * 1000000 / 1024 / (downloaded - start) : 0,
           (unsigned long)esp_get_minimum_free_heap_size());
    counter("cycles", 1);
    fflush(stdout);
    vTaskDelay(pdMS_TO_TICKS(200));
    esp_restart();
}

void app_main(void)
{
    const esp_partition_t *running = esp_ota_get_running_partition();
    uint8_t sha[32];
    char sha_hex[65];
    esp_partition_get_sha256(running, sha);
    hex(sha, sizeof sha, sha_hex);
    app_wifi_init(false);
    int32_t cycles = counter("cycles", 0), fails = counter("fail", 0);
    printf("APP ota boot running=%s sha=%s elf=%s cycles=%" PRId32 " fails=%" PRId32 " reset=%d uptime_ms=%lld\n",
           running->label, sha_hex, esp_app_get_elf_sha256_str(), cycles, fails, esp_reset_reason(),
           esp_timer_get_time() / 1000);
    app_wifi_start();
    app_status_start(5000, NULL);
    while (cycles < CONFIG_APP_OTA_CYCLES && fails < 3) {
        app_wifi_wait_ip(-1);
        run_ota(cycles + 1);
        fails = counter("fail", 0);
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
    printf("APP ota done cycles=%" PRId32 " fails=%" PRId32 " running=%s\n", cycles, fails, running->label);
}
