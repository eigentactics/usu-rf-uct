/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * BLE board workload for the ESP32-C3 controller reconstruction (C3_BLE_WORKLOAD=ON).
 *
 * One source, built against the retail controller, the reconstructed IRAM controller
 * (libbtdm_app.a) or the reconstructed flash-only controller (libbtdm_app_flash.a,
 * CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY). Wi-Fi is never started.
 *
 * The board advertises "C3P-BLE-XXXX" (last two bytes of the BT MAC), accepts one
 * connection and serves a primary service with two characteristics:
 *   token (read):        "c3p:" followed by 8 hex digits chosen at boot and printed
 *                        on the console, so the host proves it read this boot's value;
 *   echo  (read, write): stores whatever the host writes (1..64 bytes); reading it
 *                        returns the stored bytes.
 * After the host has read the token, written the echo value and disconnected, the
 * board prints the completion line. Console markers:
 *   BLE READY name=... addr=... token=...
 *   BLE PASS <step> / BLE FAIL <reason>
 *   === BLE diagnostic finished without test errors ===   (or === BLE diagnostic failed ===)
 * With C3_BLE_HCI_REACH (opt-in), a radio-free HCI command sweep runs after a completed exchange
 * and before the completion line (ble_reach_hci.c; BLE HCI lines).
 * With C3_BLE_ADV_ONLY (opt-in, for a bench with no usable BLE peer), the board advertises for
 * C3_BLE_ADV_ONLY_S seconds, stops, and passes if nothing failed: no host step is expected.
 * It exercises controller init, enable and advertising only (evidence/c3-snowball-01).
 * With C3_ESPNOW_LOCAL (opt-in), the image runs ble_espnow_local.c's ESP-NOW peer-table workload
 * instead and never starts Bluetooth (evidence/c3-snowball-02-reach). With C3_WAPI_LOCAL (opt-in), it
 * runs ble_wapi_local.c's WAPI-PSK station workload the same way (evidence/c3-snowball-04), and with
 * C3_PHY_LOCAL ble_phy_local.c's local PHY workload (evidence/c3-snowball-05). With C3_CERT_LOCAL
 * (opt-in), it runs ble_cert_local.c's cert-test start-up workload (evidence/c3-cert-01).
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#include "esp_bt.h"
#include "esp_mac.h"
#include "esp_random.h"
#include "esp_system.h"
#include "esp_heap_caps.h"
#include "esp_memory_utils.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "host/ble_hs.h"
#include "host/util/util.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "nvs_flash.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"

#ifndef C3_BLE_VARIANT
#define C3_BLE_VARIANT "unknown"
#endif
#ifndef C3_BLE_TIMEOUT_S
#define C3_BLE_TIMEOUT_S 90
#endif
#ifndef C3_BLE_ADV_ONLY_S
#define C3_BLE_ADV_ONLY_S 20
#endif

/* Private UUIDs c33c0001-7c2a-414b-9a8e-0043335000{01,02,03}, little-endian for NimBLE. */
static const ble_uuid128_t svc_uuid =
    BLE_UUID128_INIT(0x01, 0x00, 0x50, 0x33, 0x43, 0x00, 0x8e, 0x9a, 0x4b, 0x41, 0x2a, 0x7c, 0x01, 0x00, 0x3c, 0xc3);
static const ble_uuid128_t token_uuid =
    BLE_UUID128_INIT(0x02, 0x00, 0x50, 0x33, 0x43, 0x00, 0x8e, 0x9a, 0x4b, 0x41, 0x2a, 0x7c, 0x01, 0x00, 0x3c, 0xc3);
static const ble_uuid128_t echo_uuid =
    BLE_UUID128_INIT(0x03, 0x00, 0x50, 0x33, 0x43, 0x00, 0x8e, 0x9a, 0x4b, 0x41, 0x2a, 0x7c, 0x01, 0x00, 0x3c, 0xc3);

static char device_name[16];
static char token[13];
static uint8_t echo_value[64];
static uint16_t echo_len;
static uint8_t own_addr_type;
static volatile int failures;
static volatile bool connected, token_read, echo_written, disconnected, advertising;
static SemaphoreHandle_t done_sem;

static void fail(const char *reason, int rc)
{
    failures++;
    printf("BLE FAIL %s rc=%d\n", reason, rc);
}

#if C3_BLE_HCI_REACH
void c3_ble_reach_hci(void);
void c3_ble_hci_fail(const char *reason, int rc)
{
    fail(reason, rc);
}
#endif

static int gatt_access(uint16_t conn_handle, uint16_t attr_handle, struct ble_gatt_access_ctxt *ctxt, void *arg)
{
    const ble_uuid_t *uuid = ctxt->chr->uuid;
    if (ble_uuid_cmp(uuid, &token_uuid.u) == 0 && ctxt->op == BLE_GATT_ACCESS_OP_READ_CHR) {
        int rc = os_mbuf_append(ctxt->om, token, strlen(token));
        if (rc == 0 && !token_read) {
            token_read = true;
            printf("BLE PASS read token=%s\n", token);
        }
        return rc == 0 ? 0 : BLE_ATT_ERR_INSUFFICIENT_RES;
    }
    if (ble_uuid_cmp(uuid, &echo_uuid.u) == 0) {
        if (ctxt->op == BLE_GATT_ACCESS_OP_READ_CHR) {
            int rc = os_mbuf_append(ctxt->om, echo_value, echo_len);
            printf("BLE echo read len=%u\n", echo_len);
            return rc == 0 ? 0 : BLE_ATT_ERR_INSUFFICIENT_RES;
        }
        if (ctxt->op == BLE_GATT_ACCESS_OP_WRITE_CHR) {
            uint16_t len = OS_MBUF_PKTLEN(ctxt->om);
            if (len < 1 || len > sizeof echo_value) {
                return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
            }
            if (ble_hs_mbuf_to_flat(ctxt->om, echo_value, sizeof echo_value, &echo_len) != 0) {
                return BLE_ATT_ERR_UNLIKELY;
            }
            printf("BLE PASS write len=%u value=", echo_len);
            for (int i = 0; i < echo_len; i++) {
                printf("%02x", echo_value[i]);
            }
            printf("\n");
            echo_written = true;
            return 0;
        }
    }
    return BLE_ATT_ERR_UNLIKELY;
}

static const struct ble_gatt_svc_def gatt_services[] = {
    {
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = &svc_uuid.u,
        .characteristics = (struct ble_gatt_chr_def[]) {
            {.uuid = &token_uuid.u, .access_cb = gatt_access, .flags = BLE_GATT_CHR_F_READ},
            {.uuid = &echo_uuid.u, .access_cb = gatt_access, .flags = BLE_GATT_CHR_F_READ | BLE_GATT_CHR_F_WRITE},
            {0},
        },
    },
    {0},
};

static int gap_event(struct ble_gap_event *event, void *arg);

static void advertise(void)
{
    struct ble_hs_adv_fields fields = {0};
    fields.flags = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP;
    fields.name = (uint8_t *)device_name;
    fields.name_len = strlen(device_name);
    fields.name_is_complete = 1;
    int rc = ble_gap_adv_set_fields(&fields);
    if (rc != 0) {
        fail("adv_set_fields", rc);
        xSemaphoreGive(done_sem);
        return;
    }
    struct ble_hs_adv_fields rsp = {0};
    rsp.uuids128 = (ble_uuid128_t *)&svc_uuid;
    rsp.num_uuids128 = 1;
    rsp.uuids128_is_complete = 1;
    rc = ble_gap_adv_rsp_set_fields(&rsp);
    if (rc != 0) {
        fail("adv_rsp_set_fields", rc);
        xSemaphoreGive(done_sem);
        return;
    }
    struct ble_gap_adv_params params = {0};
    params.conn_mode = BLE_GAP_CONN_MODE_UND;
    params.disc_mode = BLE_GAP_DISC_MODE_GEN;
    params.itvl_min = BLE_GAP_ADV_ITVL_MS(50);
    params.itvl_max = BLE_GAP_ADV_ITVL_MS(60);
    rc = ble_gap_adv_start(own_addr_type, NULL, BLE_HS_FOREVER, &params, gap_event, NULL);
    if (rc != 0) {
        fail("adv_start", rc);
        xSemaphoreGive(done_sem);
        return;
    }
    advertising = true;
    printf("BLE PASS advertising\n");
}

static int gap_event(struct ble_gap_event *event, void *arg)
{
    switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (event->connect.status != 0) {
            printf("BLE connect attempt failed status=%d; advertising again\n", event->connect.status);
            advertise();
            return 0;
        }
        if (!connected) {
            struct ble_gap_conn_desc desc;
            connected = true;
            if (ble_gap_conn_find(event->connect.conn_handle, &desc) == 0) {
                printf("BLE PASS connected handle=%u peer=%02x:%02x:%02x:%02x:%02x:%02x itvl=%u\n",
                       event->connect.conn_handle, desc.peer_id_addr.val[5], desc.peer_id_addr.val[4],
                       desc.peer_id_addr.val[3], desc.peer_id_addr.val[2], desc.peer_id_addr.val[1],
                       desc.peer_id_addr.val[0], desc.conn_itvl);
            } else {
                printf("BLE PASS connected handle=%u\n", event->connect.conn_handle);
            }
        }
        return 0;
    case BLE_GAP_EVENT_DISCONNECT:
        printf("BLE disconnect reason=0x%x token_read=%d echo_written=%d\n", event->disconnect.reason,
               token_read, echo_written);
        if (token_read && echo_written) {
            printf("BLE PASS disconnected\n");
            disconnected = true;
            xSemaphoreGive(done_sem);
        } else {
            /* The host checker may retry; keep advertising until the deadline. */
            advertise();
        }
        return 0;
    case BLE_GAP_EVENT_MTU:
        printf("BLE mtu=%u\n", event->mtu.value);
        return 0;
    case BLE_GAP_EVENT_ADV_COMPLETE:
        if (!disconnected) {
            advertise();
        }
        return 0;
    default:
        return 0;
    }
}

static void on_reset(int reason)
{
    fail("host_reset", reason);
}

static void on_sync(void)
{
    int rc = ble_hs_util_ensure_addr(0);
    if (rc != 0) {
        fail("ensure_addr", rc);
        xSemaphoreGive(done_sem);
        return;
    }
    rc = ble_hs_id_infer_auto(0, &own_addr_type);
    if (rc != 0) {
        fail("infer_auto", rc);
        xSemaphoreGive(done_sem);
        return;
    }
    uint8_t addr[6] = {0};
    ble_hs_id_copy_addr(own_addr_type, addr, NULL);
    printf("BLE PASS host_synced\n");
    printf("BLE READY name=%s addr=%02x:%02x:%02x:%02x:%02x:%02x type=%u token=%s\n", device_name, addr[5],
           addr[4], addr[3], addr[2], addr[1], addr[0], own_addr_type, token);
    advertise();
}

/*
 * The ROM controller's function-table pointers (ROM .bss, esp32c3.rom.ld). The retail
 * IRAM controller calls through them; the retail flash-only controller never does.
 * Print each pointer and its first entries so a run shows what a call would reach.
 */
static void probe_rom_tables(const char *when)
{
    extern void **r_modules_funcs_p, **r_ip_funcs_p, **r_plf_funcs_p;
    void ***tables[] = {&r_modules_funcs_p, &r_ip_funcs_p, &r_plf_funcs_p};
    const char *names[] = {"r_modules_funcs_p", "r_ip_funcs_p", "r_plf_funcs_p"};
    for (int i = 0; i < 3; i++) {
        void **table = *tables[i];
        printf("BLE probe %s %s@%p=%p", when, names[i], (void *)tables[i], (void *)table);
        if (esp_ptr_in_dram(table) || esp_ptr_in_drom(table)) {
            printf(" [0]=%p [160]=%p", table[0], i == 0 ? table[160] : NULL);
        }
        printf("\n");
    }
}

static void host_task(void *param)
{
    nimble_port_run();
    nimble_port_freertos_deinit();
}

void app_main(void)
{
    printf("=== BLE diagnostic start variant=%s ===\n", C3_BLE_VARIANT);
    done_sem = xSemaphoreCreateBinary();
    uint8_t mac[6];
    esp_read_mac(mac, ESP_MAC_BT);
    snprintf(device_name, sizeof device_name, "C3P-BLE-%02X%02X", mac[4], mac[5]);
    snprintf(token, sizeof token, "c3p:%08" PRIx32, esp_random());

    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        err = nvs_flash_init();
    }
    if (err != ESP_OK) {
        fail("nvs_flash_init", err);
    }
#if C3_ESPNOW_LOCAL
    extern void c3_espnow_local(void);
    c3_espnow_local();
    return;
#endif
#if C3_WAPI_LOCAL
    extern void c3_wapi_local(void);
    c3_wapi_local();
    return;
#endif
#if C3_PHY_LOCAL
    extern void c3_phy_local(void);
    c3_phy_local();
    return;
#endif
#if C3_CERT_LOCAL
    extern void c3_cert_local(void);
    c3_cert_local();
    return;
#endif
    extern const char *btdm_controller_get_compile_version(void);
    printf("BLE controller compile_version=%s flash_only=%d\n", btdm_controller_get_compile_version(),
#if CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY
           1
#else
           0
#endif
    );
    probe_rom_tables("before init");
    err = nimble_port_init();
    if (err != ESP_OK) {
        fail("nimble_port_init", err);
        printf("=== BLE diagnostic failed ===\n");
        return;
    }
    printf("BLE PASS controller_init status=%d\n", esp_bt_controller_get_status());
    probe_rom_tables("after init");
    ble_hs_cfg.reset_cb = on_reset;
    ble_hs_cfg.sync_cb = on_sync;
    ble_svc_gap_init();
    ble_svc_gatt_init();
    int rc = ble_gatts_count_cfg(gatt_services);
    if (rc == 0) {
        rc = ble_gatts_add_svcs(gatt_services);
    }
    if (rc != 0) {
        fail("gatts_add_svcs", rc);
    }
    rc = ble_svc_gap_device_name_set(device_name);
    if (rc != 0) {
        fail("device_name_set", rc);
    }
    nimble_port_freertos_init(host_task);

#if C3_BLE_ADV_ONLY
    /* Advertise-only: wait for advertising to start, hold it, stop it; no host step is expected. */
    TickType_t waited = 0;
    while (!advertising && failures == 0 && waited < pdMS_TO_TICKS(C3_BLE_TIMEOUT_S * 1000)) {
        vTaskDelay(pdMS_TO_TICKS(100));
        waited += pdMS_TO_TICKS(100);
    }
    if (!advertising) {
        fail("adv_only_not_advertising", C3_BLE_TIMEOUT_S);
    } else {
        vTaskDelay(pdMS_TO_TICKS(C3_BLE_ADV_ONLY_S * 1000));
        int stop_rc = ble_gap_adv_stop();
        if (stop_rc != 0 && !connected) {
            fail("adv_only_adv_stop", stop_rc);
        } else {
            printf("BLE PASS adv_only seconds=%d\n", C3_BLE_ADV_ONLY_S);
        }
    }
    printf("BLE heap internal_free=%u\n", (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL));
    printf(failures == 0 ? "=== BLE diagnostic finished without test errors ===\n" : "=== BLE diagnostic failed ===\n");
    return;
#endif
    TickType_t deadline = pdMS_TO_TICKS(C3_BLE_TIMEOUT_S * 1000);
    if (xSemaphoreTake(done_sem, deadline) != pdTRUE) {
        fail("timeout", C3_BLE_TIMEOUT_S);
        printf("BLE state connected=%d token_read=%d echo_written=%d\n", connected, token_read, echo_written);
    }
#if C3_BLE_HCI_REACH
    if (failures == 0 && connected && token_read && echo_written && disconnected) {
        c3_ble_reach_hci();
    }
#endif
    printf("BLE heap internal_free=%u\n", (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL));
    if (failures == 0 && connected && token_read && echo_written && disconnected) {
        printf("=== BLE diagnostic finished without test errors ===\n");
    } else {
        printf("=== BLE diagnostic failed ===\n");
    }
    ble_gap_adv_stop();
}
