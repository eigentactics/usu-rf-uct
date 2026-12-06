/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 *
 * BLE central peer for the BLE board workload (targets/esp32c3/baseline/main/ble_diagnostic.c).
 * It does what tools/ble_host_check.py does with a host adapter, on a second C3 running stock
 * ESP-IDF NimBLE. Driven over USB serial by tools/ble_peer_check.py, one command per line:
 *
 *   CHECK <addr aa:bb:cc:dd:ee:ff> <addr type 0|1> <token c3p:xxxxxxxx>
 *
 * It never scans. It connects directly to <addr>, and only if <addr> is in C3_PEER_ALLOW (the bench's
 * own boards, given at build time). Then it discovers the workload service, reads the token and
 * checks it against <token>, writes 16 random bytes to the echo characteristic, reads them back,
 * verifies, and disconnects. Output:
 *
 *   PEER READY allow=<n>
 *   PEER STEP connected|found|read|write|verify|disconnected
 *   PEER RESULT pass token=... written=<hex> echoed=<hex>
 *   PEER RESULT fail step=<step> rc=<n> [detail]
 *
 * TX power is the controller default, 0 dBm (sdkconfig.defaults).
 */
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "esp_random.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "host/ble_hs.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"

/* c33c0001-7c2a-414b-9a8e-0043335000{01,02,03}, little-endian for NimBLE. */
static const ble_uuid128_t svc_uuid =
    BLE_UUID128_INIT(0x01, 0x00, 0x50, 0x33, 0x43, 0x00, 0x8e, 0x9a, 0x4b, 0x41, 0x2a, 0x7c, 0x01, 0x00, 0x3c, 0xc3);
static const ble_uuid128_t token_uuid =
    BLE_UUID128_INIT(0x02, 0x00, 0x50, 0x33, 0x43, 0x00, 0x8e, 0x9a, 0x4b, 0x41, 0x2a, 0x7c, 0x01, 0x00, 0x3c, 0xc3);
static const ble_uuid128_t echo_uuid =
    BLE_UUID128_INIT(0x03, 0x00, 0x50, 0x33, 0x43, 0x00, 0x8e, 0x9a, 0x4b, 0x41, 0x2a, 0x7c, 0x01, 0x00, 0x3c, 0xc3);

static SemaphoreHandle_t done;
static volatile int status;
static uint16_t conn_handle = BLE_HS_CONN_HANDLE_NONE;
static uint16_t svc_start, svc_end, token_handle, echo_handle;
static uint8_t read_buf[64];
static uint16_t read_len;
static volatile bool synced;

static void finish(int rc)
{
    status = rc;
    xSemaphoreGive(done);
}

static bool wait(unsigned ms)
{
    return xSemaphoreTake(done, pdMS_TO_TICKS(ms)) == pdTRUE;
}

static int gap_event(struct ble_gap_event *event, void *arg)
{
    (void)arg;
    switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (event->connect.status == 0) {
            conn_handle = event->connect.conn_handle;
        }
        finish(event->connect.status);
        break;
    case BLE_GAP_EVENT_DISCONNECT:
        conn_handle = BLE_HS_CONN_HANDLE_NONE;
        finish(0);
        break;
    default:
        break;
    }
    return 0;
}

static int on_svc(uint16_t conn, const struct ble_gatt_error *error, const struct ble_gatt_svc *svc, void *arg)
{
    (void)conn; (void)arg;
    if (error->status == 0 && svc) {
        svc_start = svc->start_handle;
        svc_end = svc->end_handle;
    } else {
        finish(error->status == BLE_HS_EDONE ? (svc_start ? 0 : BLE_HS_ENOENT) : error->status);
    }
    return 0;
}

static int on_chr(uint16_t conn, const struct ble_gatt_error *error, const struct ble_gatt_chr *chr, void *arg)
{
    (void)conn; (void)arg;
    if (error->status == 0 && chr) {
        if (ble_uuid_cmp(&chr->uuid.u, &token_uuid.u) == 0) {
            token_handle = chr->val_handle;
        } else if (ble_uuid_cmp(&chr->uuid.u, &echo_uuid.u) == 0) {
            echo_handle = chr->val_handle;
        }
    } else {
        finish(error->status == BLE_HS_EDONE ? ((token_handle && echo_handle) ? 0 : BLE_HS_ENOENT) : error->status);
    }
    return 0;
}

static int on_read(uint16_t conn, const struct ble_gatt_error *error, struct ble_gatt_attr *attr, void *arg)
{
    (void)conn; (void)arg;
    read_len = 0;
    if (error->status == 0 && attr) {
        ble_hs_mbuf_to_flat(attr->om, read_buf, sizeof read_buf, &read_len);
    }
    finish(error->status);
    return 0;
}

static int on_write(uint16_t conn, const struct ble_gatt_error *error, struct ble_gatt_attr *attr, void *arg)
{
    (void)conn; (void)attr; (void)arg;
    finish(error->status);
    return 0;
}

static bool parse_addr(const char *text, uint8_t out[6])
{
    unsigned b[6];
    if (sscanf(text, "%2x:%2x:%2x:%2x:%2x:%2x", &b[0], &b[1], &b[2], &b[3], &b[4], &b[5]) != 6) {
        return false;
    }
    for (int i = 0; i < 6; i++) {
        out[i] = (uint8_t)b[i];
    }
    return true;
}

static bool allowed(const char *addr)
{
    char compact[13] = {0};
    for (int i = 0, j = 0; addr[i] && j < 12; i++) {
        if (addr[i] != ':') {
            compact[j++] = (char)tolower((unsigned char)addr[i]);
        }
    }
    char list[] = C3_PEER_ALLOW;
    for (char *save = NULL, *item = strtok_r(list, ",", &save); item; item = strtok_r(NULL, ",", &save)) {
        for (char *p = item; *p; p++) {
            *p = (char)tolower((unsigned char)*p);
        }
        if (strcmp(item, compact) == 0) {
            return true;
        }
    }
    return false;
}

static void hex(const uint8_t *data, size_t len, char *out)
{
    for (size_t i = 0; i < len; i++) {
        sprintf(out + 2 * i, "%02x", data[i]);
    }
    out[2 * len] = 0;
}

#define FAIL(step, rc, ...) do { printf("PEER RESULT fail step=%s rc=%d ", step, (int)(rc)); \
        printf(__VA_ARGS__); printf("\n"); goto out; } while (0)

static void check(const char *addr_text, int addr_type, const char *token)
{
    ble_addr_t peer = {.type = (uint8_t)addr_type};
    uint8_t mac[6];
    if (!parse_addr(addr_text, mac) || (addr_type != 0 && addr_type != 1)) {
        printf("PEER RESULT fail step=parse rc=0 bad address\n");
        return;
    }
    if (!allowed(addr_text)) {
        printf("PEER RESULT fail step=allow rc=0 address not on the bench allowlist\n");
        return;
    }
    for (int i = 0; i < 6; i++) {
        peer.val[i] = mac[5 - i];  /* NimBLE stores addresses little-endian */
    }
    svc_start = svc_end = token_handle = echo_handle = 0;
    xSemaphoreTake(done, 0);
    uint8_t own_type;
    int rc = ble_hs_id_infer_auto(0, &own_type);
    if (rc) {
        FAIL("own_addr", rc, "%s", "");
    }
    rc = ble_gap_connect(own_type, &peer, 15000, NULL, gap_event, NULL);
    if (rc || !wait(20000) || status) {
        FAIL("connect", rc ? rc : status, "%s", "");
    }
    puts("PEER STEP connected");
    rc = ble_gattc_disc_svc_by_uuid(conn_handle, &svc_uuid.u, on_svc, NULL);
    if (rc || !wait(10000) || status) {
        FAIL("service", rc ? rc : status, "%s", "");
    }
    rc = ble_gattc_disc_all_chrs(conn_handle, svc_start, svc_end, on_chr, NULL);
    if (rc || !wait(10000) || status) {
        FAIL("characteristics", rc ? rc : status, "%s", "");
    }
    puts("PEER STEP found");
    rc = ble_gattc_read(conn_handle, token_handle, on_read, NULL);
    if (rc || !wait(10000) || status) {
        FAIL("read", rc ? rc : status, "%s", "");
    }
    char got[sizeof read_buf + 1];
    memcpy(got, read_buf, read_len);
    got[read_len] = 0;
    if (strcmp(got, token) != 0) {
        FAIL("token", 0, "token=%s expected=%s", got, token);
    }
    puts("PEER STEP read");
    uint8_t value[16];
    esp_fill_random(value, sizeof value);
    rc = ble_gattc_write_flat(conn_handle, echo_handle, value, sizeof value, on_write, NULL);
    if (rc || !wait(10000) || status) {
        FAIL("write", rc ? rc : status, "%s", "");
    }
    puts("PEER STEP write");
    rc = ble_gattc_read(conn_handle, echo_handle, on_read, NULL);
    if (rc || !wait(10000) || status) {
        FAIL("echo_read", rc ? rc : status, "%s", "");
    }
    char written[33], echoed[2 * sizeof read_buf + 1];
    hex(value, sizeof value, written);
    hex(read_buf, read_len, echoed);
    if (read_len != sizeof value || memcmp(read_buf, value, sizeof value) != 0) {
        FAIL("verify", 0, "written=%s echoed=%s", written, echoed);
    }
    puts("PEER STEP verify");
    ble_gap_terminate(conn_handle, BLE_ERR_REM_USER_CONN_TERM);
    if (!wait(10000)) {
        FAIL("disconnect", 0, "%s", "");
    }
    puts("PEER STEP disconnected");
    printf("PEER RESULT pass token=%s written=%s echoed=%s\n", got, written, echoed);
    return;
out:
    if (conn_handle != BLE_HS_CONN_HANDLE_NONE) {
        ble_gap_terminate(conn_handle, BLE_ERR_REM_USER_CONN_TERM);
        wait(5000);
    } else {
        ble_gap_conn_cancel();
    }
}

static void on_sync(void)
{
    synced = true;
}

static void host_task(void *param)
{
    (void)param;
    nimble_port_run();
    nimble_port_freertos_deinit();
}

void app_main(void)
{
    done = xSemaphoreCreateBinary();
    usb_serial_jtag_driver_config_t usb = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
    usb_serial_jtag_vfs_use_driver();
    setvbuf(stdout, NULL, _IONBF, 0);
    ESP_ERROR_CHECK(nimble_port_init());
    ble_hs_cfg.sync_cb = on_sync;
    nimble_port_freertos_init(host_task);
    while (!synced) {
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    unsigned count = 0;
    for (const char *p = C3_PEER_ALLOW; *p; p++) {
        count += *p == ',';
    }
    printf("PEER READY allow=%u\n", C3_PEER_ALLOW[0] ? count + 1 : 0);
    char line[160];
    size_t len = 0;
    for (;;) {
        uint8_t c;
        if (usb_serial_jtag_read_bytes(&c, 1, portMAX_DELAY) != 1) {
            continue;
        }
        if (c != '\n' && c != '\r') {
            if (len < sizeof line - 1) {
                line[len++] = (char)c;
            }
            continue;
        }
        line[len] = 0;
        len = 0;
        char addr[32], token[32];
        int type;
        if (sscanf(line, "CHECK %31s %d %31s", addr, &type, token) == 3) {
            check(addr, type, token);
        } else if (line[0]) {
            puts("PEER ERROR unknown command");
        }
        fflush(stdout);
    }
}
