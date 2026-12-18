/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* BLE load beside Wi-Fi for the coex-station app (bench/app-ab/apps/coex-station).
 *
 * CONFIG_APP_BLE_ADV:  connectable undirected advertising every 100 ms (no duration limit).
 * CONFIG_APP_BLE_SCAN: passive scanning, 100 ms interval and 50 ms window (50% duty),
 *                      no duplicate filter, forever.
 * CONFIG_APP_BLE_NONE: the controller and host run, but the radio stays idle.
 *
 * Every CONFIG_APP_BLE_COUNTER_PERIOD_MS the board prints its own counters, so no host BLE
 * observer is needed:
 *   APP ble mode=... uptime_ms=... adv_txed=... scan_rxed=... disc=... uniq=... adv_starts=...
 *       adv_done=... conns=... disc_done=... isr_err=... host_resets=...
 * adv_txed and scan_rxed are the controller's own counters (esp_ble_qa_get_adv_txed_cnt,
 * esp_ble_qa_get_scan_rxed_cnt, kept once ble_ll_qa_test_enable sets the QA flag); disc, uniq
 * and the rest are counted here from NimBLE GAP events.
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#include "sdkconfig.h"

#if CONFIG_BT_ENABLED
#include "esp_mac.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "host/ble_hs.h"
#include "host/util/util.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "services/gap/ble_svc_gap.h"

#if CONFIG_APP_BLE_ADV
#define MODE "adv"
#elif CONFIG_APP_BLE_SCAN
#define MODE "scan"
#else
#define MODE "none"
#endif

/* Controller counters exported by libbtdm_app.a (retail and reconstructed alike). */
extern uint32_t esp_ble_qa_get_adv_txed_cnt(void);
extern uint32_t esp_ble_qa_get_scan_rxed_cnt(void);
extern uint32_t esp_get_ble_isr_err_counter(uint32_t index);
/* Sets the controller's QA flag: without it the controller keeps no advertising TX count
 * (adv_txed stays 0). The flag gates accounting only: it zeroes the count at advertising start,
 * and the scan count it also enables counts reports from one preferred address, which this app
 * never sets (so scan_rxed stays 0 and disc counts the scan side). */
extern uint32_t ble_ll_qa_test_enable(void *enable);

static uint8_t own_addr_type;
static char device_name[16];
static volatile unsigned s_disc, s_adv_starts, s_adv_done, s_conns, s_disc_done, s_host_resets, s_errors;
static volatile bool s_synced;
#define MAX_PEERS 128
static ble_addr_t s_peers[MAX_PEERS];
static unsigned s_npeers;

static int gap_event(struct ble_gap_event *event, void *arg);

static void note_peer(const ble_addr_t *addr)
{
    for (unsigned i = 0; i < s_npeers; i++) {
        if (ble_addr_cmp(&s_peers[i], addr) == 0) {
            return;
        }
    }
    if (s_npeers < MAX_PEERS) {
        s_peers[s_npeers++] = *addr;
    }
}

static void start_radio(void)
{
#if CONFIG_APP_BLE_ADV
    struct ble_hs_adv_fields fields = {0};
    fields.flags = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP;
    fields.name = (uint8_t *)device_name;
    fields.name_len = strlen(device_name);
    fields.name_is_complete = 1;
    int rc = ble_gap_adv_set_fields(&fields);
    if (rc == 0) {
        struct ble_gap_adv_params params = {0};
        params.conn_mode = BLE_GAP_CONN_MODE_UND;
        params.disc_mode = BLE_GAP_DISC_MODE_GEN;
        params.itvl_min = BLE_GAP_ADV_ITVL_MS(100);
        params.itvl_max = BLE_GAP_ADV_ITVL_MS(100);
        rc = ble_gap_adv_start(own_addr_type, NULL, BLE_HS_FOREVER, &params, gap_event, NULL);
    }
    if (rc == 0) {
        s_adv_starts++;
    } else {
        s_errors++;
        printf("APP ble error adv_start rc=%d\n", rc);
    }
#elif CONFIG_APP_BLE_SCAN
    struct ble_gap_disc_params params = {0};
    params.itvl = BLE_GAP_SCAN_ITVL_MS(100);
    params.window = BLE_GAP_SCAN_WIN_MS(50);
    params.passive = 1;
    params.filter_duplicates = 0;
    int rc = ble_gap_disc(own_addr_type, BLE_HS_FOREVER, &params, gap_event, NULL);
    if (rc != 0) {
        s_errors++;
        printf("APP ble error disc rc=%d\n", rc);
    }
#endif
}

static int gap_event(struct ble_gap_event *event, void *arg)
{
    switch (event->type) {
    case BLE_GAP_EVENT_DISC:
        s_disc++;
        note_peer(&event->disc.addr);
        return 0;
    case BLE_GAP_EVENT_DISC_COMPLETE:
        s_disc_done++;
        start_radio();
        return 0;
    case BLE_GAP_EVENT_ADV_COMPLETE:
        s_adv_done++;
        start_radio();
        return 0;
    case BLE_GAP_EVENT_CONNECT:
        if (event->connect.status == 0) {
            /* Not expected without a peer; count it and drop the link so advertising goes on. */
            s_conns++;
            ble_gap_terminate(event->connect.conn_handle, BLE_ERR_REM_USER_CONN_TERM);
        } else {
            start_radio();
        }
        return 0;
    case BLE_GAP_EVENT_DISCONNECT:
        start_radio();
        return 0;
    default:
        return 0;
    }
}

static void on_reset(int reason)
{
    s_host_resets++;
    printf("APP ble host reset reason=%d\n", reason);
}

static void on_sync(void)
{
    if (ble_hs_util_ensure_addr(0) != 0 || ble_hs_id_infer_auto(0, &own_addr_type) != 0) {
        s_errors++;
        printf("APP ble error addr\n");
        return;
    }
    uint8_t addr[6] = {0};
    ble_hs_id_copy_addr(own_addr_type, addr, NULL);
    printf("APP ble ready mode=%s name=%s addr=%02x:%02x:%02x:%02x:%02x:%02x uptime_ms=%lld\n", MODE, device_name,
           addr[5], addr[4], addr[3], addr[2], addr[1], addr[0], esp_timer_get_time() / 1000);
    ble_ll_qa_test_enable((void *)1);
    s_synced = true;
    start_radio();
}

static void host_task(void *param)
{
    nimble_port_run();
    nimble_port_freertos_deinit();
}

static volatile bool s_stopped;

static void counter_task(void *param)
{
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(CONFIG_APP_BLE_COUNTER_PERIOD_MS));
        if (s_stopped) {
            vTaskDelete(NULL);
        }
        uint32_t isr_err = 0;
        for (uint32_t i = 0; i <= 22; i++) {
            isr_err += esp_get_ble_isr_err_counter(i);
        }
        printf("APP ble mode=%s uptime_ms=%lld adv_txed=%" PRIu32 " scan_rxed=%" PRIu32 " disc=%u uniq=%u adv_starts=%u "
               "adv_done=%u conns=%u disc_done=%u isr_err=%" PRIu32 " host_resets=%u errors=%u synced=%d\n",
               MODE, esp_timer_get_time() / 1000, esp_ble_qa_get_adv_txed_cnt(), esp_ble_qa_get_scan_rxed_cnt(), s_disc,
               s_npeers, s_adv_starts, s_adv_done, s_conns, s_disc_done, isr_err, s_host_resets, s_errors, s_synced);
    }
}

void ble_load_start(void)
{
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_BT);
    snprintf(device_name, sizeof device_name, "C3P-COEX-%02X%02X", mac[4], mac[5]);
    esp_err_t err = nimble_port_init();
    if (err != ESP_OK) {
        printf("APP ble error nimble_port_init err=%d\n", err);
        return;
    }
    ble_hs_cfg.reset_cb = on_reset;
    ble_hs_cfg.sync_cb = on_sync;
    ble_svc_gap_init();
    ble_svc_gap_device_name_set(device_name);
    nimble_port_freertos_init(host_task);
    xTaskCreate(counter_task, "app_ble_cnt", 3072, NULL, 3, NULL);
    printf("APP ble start mode=%s\n", MODE);
}

#if CONFIG_APP_COEX_TEARDOWN
/* Teardown (GET /teardown): stop the host task, then nimble_port_deinit(), which also disables and
 * deinitialises the controller. Returns the number of failed steps. */
int ble_load_stop(void)
{
    s_stopped = true;
    int errors = 0;
    int rc = nimble_port_stop();
    printf("APP teardown ble nimble_port_stop rc=%d\n", rc);
    errors += rc != 0;
    esp_err_t err = nimble_port_deinit();
    printf("APP teardown ble nimble_port_deinit err=%d\n", err);
    errors += err != ESP_OK;
    return errors;
}
#endif

#else /* !CONFIG_BT_ENABLED: Wi-Fi only (the external-coexistence round) */

void ble_load_start(void)
{
    printf("APP ble start mode=off\n");
}

int ble_load_stop(void)
{
    return 0;
}

#endif
