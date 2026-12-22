/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * VHCI board rounds for the C3 BLE controller (C3_BLE_WORKLOAD=ON with C3_BLE_VHCI=<round>).
 *
 * The app talks to the controller only through the public VHCI interface in esp_bt.h
 * (esp_vhci_host_register_callback, esp_vhci_host_check_send_available, esp_vhci_host_send_packet),
 * with the default host (Bluedroid) linked but never started: the BT domain ruling of 2026-12-21
 * (ESP-IDF's default sdkconfig plus CONFIG_BT_ENABLED=y). Linking the host is what makes bt.c turn
 * on the ESP vendor HCI commands. Wi-Fi is never started. The rounds (evidence/c3-snowball-08/libbtdm_app,
 * README "Proposed rounds" and rounds.json) are:
 *
 *   sweep       every LE (and LE-relevant BR/EDR-group) HCI command the C3 controller supports, with
 *               valid parameters, plus each connection-scoped command on a handle that does not exist,
 *               the ESP vendor commands bt.c enables, and two unknown opcodes. Nothing transmits:
 *               no enable is ever sent with enable=1. Then esp_bt_controller_disable/deinit.
 *   dtm         Direct Test Mode: LE Receiver/Transmitter Test v1 and v2 (enhanced) and Test End,
 *               standard payloads (PRBS9, 11110000, 10101010), every PHY the C3 has, on RF channels
 *               39 (2480 MHz) and 12 (2426 MHz) only, 150 ms per test.
 *   extadv      advertiser side, legacy PDUs only: legacy advertising commands, then the extended
 *               advertising commands with legacy (non-connectable, non-scannable) properties, two sets,
 *               duration and max-events terminations, data updates while enabled.
 *   peradv      advertiser side, extended (AUX) PDUs and periodic advertising. HELD-ADJACENT: runs
 *               bodies on the coordinator's held list; build only, run only after a ruling.
 *   conn-central / conn-peripheral
 *               one connection with the peer C3 (which runs the other role's image built with
 *               C3_BLE_VHCI_PEER=ON and loops). Version and feature exchange (both directions),
 *               channel map, RSSI and TX power reads, data length, PHY (2M, coded, 1M),
 *               connection update, peripheral-requested parameter update (first rejected, then
 *               accepted), ACL data with host flow control, encryption with a throwaway LTK (first
 *               attempt rejected by the peripheral), key refresh, LE ping, disconnect.
 *
 * Radio: every BLE TX power type is set to the configured default level (check-ble-workload.sh,
 * C3_BLE_TX_DBM, never above 0 dBm) and read back; a higher reading fails the round before any
 * command is sent. Addresses are fixed static-random test values; the connection rounds use directed
 * advertising to the peer's test address and an initiator that names only that address, so neither
 * board scans, accepts scan requests or connects to anything else.
 *
 * Console markers (tools/ble-board-pair.py --adv-only --pass-marker vhci_<round>):
 *   === BLE diagnostic start variant=... ===
 *   BLE HCI <step> st=0x..[ ev=0x..]    deterministic: compared line by line between images
 *   BLE VALUE <name>=<value>            deterministic values, compared
 *   BLE INFO ...                        board- or timing-dependent (packet counts), not compared
 *   BLE PASS vhci_<round> / BLE FAIL <reason>
 *   === BLE diagnostic finished without test errors ===   (or === BLE diagnostic failed ===)
 * A peer image (C3_BLE_VHCI_PEER) never prints the completion line: it repeats its role until reset.
 */
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>

#include "esp_bt.h"
#include "esp_heap_caps.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "sdkconfig.h"

#ifndef C3_BLE_VARIANT
#define C3_BLE_VARIANT "unknown"
#endif
#ifndef C3_BLE_VHCI_ROUND
#error "C3_BLE_VHCI_ROUND must name the round (main/CMakeLists.txt sets it from C3_BLE_VHCI)"
#endif
#ifndef C3_BLE_VHCI_PEER
#define C3_BLE_VHCI_PEER 0
#endif
#if !CONFIG_BT_ENABLED || CONFIG_BT_NIMBLE_ENABLED
#error "the VHCI rounds need CONFIG_BT_ENABLED and no NimBLE (sdkconfig.ble-vhci)"
#endif
/* The bench caps BLE TX at 0 dBm: ESP_PWR_LVL_N0 is index 8. */
#if CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_EFF > 8
#error "BLE default TX power above 0 dBm"
#endif

#define ROUND_SWEEP 1
#define ROUND_DTM 2
#define ROUND_EXTADV 3
#define ROUND_PERADV 4
#define ROUND_CONN_CENTRAL 5
#define ROUND_CONN_PERIPHERAL 6

/* ------------------------------------------------------------------------------------------ */
/* HCI opcodes (Core 5.x Vol 4 Part E, section 7) */
#define OP(ogf, ocf) ((uint16_t)(((ogf) << 10) | (ocf)))
#define LE(ocf) OP(0x08, (ocf))
#define VS(ocf) OP(0x3f, (ocf))

#define OP_DISCONNECT OP(0x01, 0x0006)
#define OP_RD_REM_VER OP(0x01, 0x001d)
#define OP_SET_EVT_MASK OP(0x03, 0x0001)
#define OP_RESET OP(0x03, 0x0003)
#define OP_RD_TX_PWR_LVL OP(0x03, 0x002d)
#define OP_SET_C2H_FC OP(0x03, 0x0031)
#define OP_HOST_BUF_SIZE OP(0x03, 0x0033)
#define OP_HOST_NB_CMP OP(0x03, 0x0035)
#define OP_SET_EVT_MASK_PAGE2 OP(0x03, 0x0063)
#define OP_RD_LE_HOST_SUPP OP(0x03, 0x006c)
#define OP_WR_LE_HOST_SUPP OP(0x03, 0x006d)
#define OP_RD_AUTH_PAYL_TO OP(0x03, 0x007b)
#define OP_WR_AUTH_PAYL_TO OP(0x03, 0x007c)
#define OP_RD_LOCAL_VER OP(0x04, 0x0001)
#define OP_RD_LOCAL_CMDS OP(0x04, 0x0002)
#define OP_RD_LOCAL_FEATS OP(0x04, 0x0003)
#define OP_RD_BUF_SIZE OP(0x04, 0x0005)
#define OP_RD_BD_ADDR OP(0x04, 0x0009)
#define OP_RD_RSSI OP(0x05, 0x0005)

/* HCI event codes */
#define EV_DISC_CMP 0x05
#define EV_ENC_CHANGE 0x08
#define EV_RD_REM_VER_CMP 0x0c
#define EV_CMD_CMP 0x0e
#define EV_CMD_STAT 0x0f
#define EV_NB_CMP_PKTS 0x13
#define EV_KEY_REFRESH_CMP 0x30
#define EV_LE_META 0x3e
#define EV_AUTH_PAYL_TO_EXP 0x57
/* LE meta subevents */
#define LE_CON_CMP 0x01
#define LE_CON_UPD_CMP 0x03
#define LE_RD_REM_FEATS_CMP 0x04
#define LE_LTK_REQ 0x05
#define LE_REM_CON_PARAM_REQ 0x06
#define LE_DATA_LEN_CHG 0x07
#define LE_ENH_CON_CMP 0x0a
#define LE_PHY_UPD_CMP 0x0c
#define LE_ADV_SET_TERM 0x12
#define LE_CH_SEL_ALGO 0x14

/* ------------------------------------------------------------------------------------------ */
/* Transport: the VHCI callback copies each controller packet into a queue the round task drains. */
#define PKT_MAX 264
typedef struct {
    uint16_t len;
    uint8_t data[PKT_MAX];
} pkt_t;

static QueueHandle_t rx_queue;
static volatile uint32_t rx_dropped;
static int failures;

static void fail(const char *what, int value)
{
    failures++;
    printf("BLE FAIL %s %d\n", what, value);
}

static void vhci_send_available(void)
{
}

static pkt_t vhci_rx_buf;  /* the callback runs only in the controller's task */

static int vhci_recv(uint8_t *data, uint16_t len)
{
    pkt_t *pkt = &vhci_rx_buf;
    if (len > PKT_MAX) {
        rx_dropped++;
        return 0;
    }
    pkt->len = len;
    memcpy(pkt->data, data, len);
    if (xQueueSend(rx_queue, pkt, 0) != pdTRUE) {
        rx_dropped++;
    }
    return 0;
}

static esp_vhci_host_callback_t vhci_callbacks = {vhci_send_available, vhci_recv};

static void send_raw(const uint8_t *packet, uint16_t len)
{
    int spins = 0;
    while (!esp_vhci_host_check_send_available()) {
        vTaskDelay(1);
        if (++spins == 2000) {
            fail("vhci_send_unavailable", len);
            return;
        }
    }
    esp_vhci_host_send_packet((uint8_t *)packet, len);
}

/* ------------------------------------------------------------------------------------------ */
/* Link state the event pump keeps; the round logic reads it between commands. */
static struct {
    uint16_t handle;
    bool connected;
    uint8_t role;
    uint32_t events[0x60];
    uint32_t le_events[0x20];
    uint32_t acl_rx, acl_tx_done;
    /* last status of each awaited event kind */
    uint8_t last_status[0x60];
    uint8_t last_le_status[0x20];
    bool rem_param_req_pending;
    uint8_t rem_param_req[14];
    bool ltk_req_pending;
    uint8_t ltk_req_rand[8];
    uint8_t ltk_req_ediv[2];
    uint8_t adv_term_handle;
} link;

/* Received ACL messages (4-character tag plus payload), oldest first: several can arrive in one drain. */
typedef struct {
    char tag[5];
    uint8_t len;
    uint8_t data[32];
} acl_msg_t;
static acl_msg_t acl_ring[8];
static unsigned acl_head, acl_tail;

static bool acl_pop(acl_msg_t *msg)
{
    if (acl_tail == acl_head) {
        return false;
    }
    *msg = acl_ring[acl_tail++ % 8];
    return true;
}

static uint16_t rd16(const uint8_t *p)
{
    return (uint16_t)(p[0] | p[1] << 8);
}

static void wr16(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static bool host_flow_control;

/* Host Number Of Completed Packets: one handle, one packet. The controller acknowledges it only on error. */
static void send_hnocp(uint16_t handle)
{
    uint8_t packet[9] = {0x01, (uint8_t)OP_HOST_NB_CMP, (uint8_t)(OP_HOST_NB_CMP >> 8), 5, 1, 0, 0, 1, 0};
    wr16(packet + 5, handle);
    send_raw(packet, sizeof packet);
}

/* Handle one controller packet. Returns the command-complete/status opcode it carried (0 otherwise),
 * with *status and the return parameters copied out. */
static uint16_t pump_one(const pkt_t *pkt, uint8_t *status, uint8_t *ret, uint8_t ret_size, uint8_t *ret_len)
{
    const uint8_t *d = pkt->data;
    if (pkt->len < 3) {
        return 0;
    }
    if (d[0] == 0x02) {  /* ACL data: handle(2) length(2) L2CAP length(2) CID(2) payload */
        link.acl_rx++;
        uint16_t handle = rd16(d + 1) & 0x0fff;
        if (pkt->len >= 13 && acl_head - acl_tail < 8) {
            acl_msg_t *msg = &acl_ring[acl_head++ % 8];
            memcpy(msg->tag, d + 9, 4);
            msg->tag[4] = 0;
            uint16_t n = pkt->len - 13;
            if (n > sizeof msg->data) {
                n = sizeof msg->data;
            }
            memcpy(msg->data, d + 13, n);
            msg->len = (uint8_t)n;
        }
        if (host_flow_control) {
            send_hnocp(handle);
        }
        return 0;
    }
    if (d[0] != 0x04) {
        return 0;
    }
    uint8_t code = d[1];
    const uint8_t *p = d + 3;
    uint8_t plen = d[2];
    if (code < 0x60) {
        link.events[code]++;
    }
    switch (code) {
    case EV_CMD_CMP:
        if (plen >= 4) {
            *status = p[3];
            if (ret) {
                uint8_t n = plen - 3 > ret_size ? ret_size : plen - 3;
                memcpy(ret, p + 3, n);
                *ret_len = n;
            }
            return rd16(p + 1);
        }
        break;
    case EV_CMD_STAT:
        if (plen >= 4) {
            *status = p[0];
            return rd16(p + 2);
        }
        break;
    case EV_DISC_CMP:
        link.last_status[code] = p[0];
        link.connected = false;
        break;
    case EV_ENC_CHANGE:
    case EV_RD_REM_VER_CMP:
    case EV_KEY_REFRESH_CMP:
    case EV_AUTH_PAYL_TO_EXP:
        link.last_status[code] = p[0];
        break;
    case EV_NB_CMP_PKTS:
        if (plen >= 5) {
            link.acl_tx_done += rd16(p + 3);
        }
        break;
    case EV_LE_META: {
        uint8_t sub = p[0];
        if (sub < 0x20) {
            link.le_events[sub]++;
            link.last_le_status[sub] = p[1];
        }
        switch (sub) {
        case LE_CON_CMP:
        case LE_ENH_CON_CMP:
            if (p[1] == 0) {
                link.handle = rd16(p + 2);
                link.role = p[4];
                link.connected = true;
            }
            break;
        case LE_LTK_REQ:
            memcpy(link.ltk_req_rand, p + 3, 8);
            memcpy(link.ltk_req_ediv, p + 11, 2);
            link.ltk_req_pending = true;
            break;
        case LE_REM_CON_PARAM_REQ:
            memcpy(link.rem_param_req, p + 1, 10);
            link.rem_param_req_pending = true;
            break;
        case LE_ADV_SET_TERM:
            link.adv_term_handle = p[2];
            break;
        default:
            break;
        }
        break;
    }
    default:
        break;
    }
    return 0;
}

/* Drain the queue for up to ms milliseconds (0: only what is queued). */
static void pump(uint32_t ms)
{
    pkt_t pkt;
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(ms);
    do {
        TickType_t now = xTaskGetTickCount();
        TickType_t wait = (TickType_t)(end - now);
        if ((int32_t)wait < 0) {
            wait = 0;
        }
        if (xQueueReceive(rx_queue, &pkt, wait) != pdTRUE) {
            return;
        }
        uint8_t st;
        pump_one(&pkt, &st, NULL, 0, NULL);
    } while ((int32_t)(end - xTaskGetTickCount()) > 0 || uxQueueMessagesWaiting(rx_queue));
}

/* Send one command and wait for its Command Complete or Command Status. Returns the status, or -1
 * when no acknowledgement came. Prints "BLE HCI <name> st=0x.." unless name is NULL. */
static int cmd_ret(const char *name, uint16_t opcode, const uint8_t *params, uint8_t len, uint8_t *ret,
                   uint8_t ret_size)
{
    uint8_t packet[4 + 255];
    packet[0] = 0x01;
    wr16(packet + 1, opcode);
    packet[3] = len;
    if (len) {
        memcpy(packet + 4, params, len);
    }
    send_raw(packet, (uint16_t)(4 + len));
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(3000);
    pkt_t pkt;
    while ((int32_t)(end - xTaskGetTickCount()) > 0) {
        if (xQueueReceive(rx_queue, &pkt, pdMS_TO_TICKS(50)) != pdTRUE) {
            continue;
        }
        uint8_t st = 0, n = 0;
        if (pump_one(&pkt, &st, ret, ret_size, &n) == opcode) {
            if (name) {
                printf("BLE HCI %s st=0x%02x\n", name, st);
            }
            return st;
        }
    }
    if (name) {
        printf("BLE HCI %s st=none\n", name);
    }
    fail(name ? name : "hci_no_ack", opcode);
    return -1;
}

static int cmd(const char *name, uint16_t opcode, const uint8_t *params, uint8_t len)
{
    return cmd_ret(name, opcode, params, len, NULL, 0);
}

/* Wait for an LE meta subevent count to grow past `before`; print its status. */
static bool await_le(const char *name, uint8_t sub, uint32_t before, uint32_t ms)
{
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(ms);
    while (link.le_events[sub] == before && (int32_t)(end - xTaskGetTickCount()) > 0) {
        pump(20);
    }
    if (link.le_events[sub] == before) {
        printf("BLE HCI %s ev=none\n", name);
        return false;
    }
    printf("BLE HCI %s ev=0x%02x\n", name, link.last_le_status[sub]);
    return true;
}

static bool await_ev(const char *name, uint8_t code, uint32_t before, uint32_t ms)
{
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(ms);
    while (link.events[code] == before && (int32_t)(end - xTaskGetTickCount()) > 0) {
        pump(20);
    }
    if (link.events[code] == before) {
        printf("BLE HCI %s ev=none\n", name);
        return false;
    }
    printf("BLE HCI %s ev=0x%02x\n", name, link.last_status[code]);
    return true;
}

/* ------------------------------------------------------------------------------------------ */
/* Fixed static-random test addresses (top two bits set), least significant octet first. */
static const uint8_t addr_central[6] = {0x01, 0x00, 0x00, 0x00, 0x50, 0xc3};    /* C3:50:00:00:00:01 */
static const uint8_t addr_peripheral[6] = {0x02, 0x00, 0x00, 0x00, 0x50, 0xc3}; /* C3:50:00:00:00:02 */
static const uint8_t addr_nobody[6] = {0x99, 0x00, 0x00, 0x00, 0x50, 0xc3};     /* C3:50:00:00:00:99 */
static const uint8_t addr_set1[6] = {0x03, 0x00, 0x00, 0x00, 0x50, 0xc3};       /* C3:50:00:00:00:03 */

/* Flags (LE General Discoverable not set: 0x04 BR/EDR not supported) and the complete local name. */
static const uint8_t adv_data[] = {0x02, 0x01, 0x04, 0x09, 0x09, 'C', '3', 'P', '-', 'V', 'H', 'C', 'I'};
static const uint8_t adv_data2[] = {0x02, 0x01, 0x04, 0x09, 0x09, 'C', '3', 'P', '-', 'V', 'H', 'C', '2'};

static void base_setup(void)
{
    cmd("reset", OP_RESET, NULL, 0);
    /* Event mask page 1: every event; LE: every subevent through Channel Selection Algorithm (bit 19). */
    const uint8_t mask[8] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0x3f};
    cmd("set_evt_mask", OP_SET_EVT_MASK, mask, 8);
    const uint8_t le_mask[8] = {0xff, 0xff, 0x0f, 0x00, 0x00, 0x00, 0x00, 0x00};
    cmd("le_set_evt_mask", LE(0x0001), le_mask, 8);
    /* Page 2: Authenticated Payload Timeout Expired (bit 23). */
    const uint8_t mask2[8] = {0x00, 0x00, 0x80, 0x00, 0x00, 0x00, 0x00, 0x00};
    cmd("set_evt_mask_page2", OP_SET_EVT_MASK_PAGE2, mask2, 8);
}

/* Every BLE TX power type to the configured default level, then read back; fail above 0 dBm. */
static bool cap_tx_power(void)
{
    const esp_power_level_t level = (esp_power_level_t)CONFIG_BT_CTRL_DFT_TX_POWER_LEVEL_EFF;
    bool ok = true;
    for (int type = ESP_BLE_PWR_TYPE_CONN_HDL0; type <= ESP_BLE_PWR_TYPE_DEFAULT; type++) {
        esp_err_t err = esp_ble_tx_power_set((esp_ble_power_type_t)type, level);
        esp_power_level_t got = esp_ble_tx_power_get((esp_ble_power_type_t)type);
        printf("BLE VALUE tx_power_type%d set=0x%x get=%d\n", type, (unsigned)err, (int)got);
        if (got != ESP_PWR_LVL_INVALID && got > ESP_PWR_LVL_N0) {
            fail("tx_power_cap", type);
            ok = false;
        }
    }
    esp_power_level_t dft = esp_ble_tx_power_get(ESP_BLE_PWR_TYPE_DEFAULT);
    if (dft == ESP_PWR_LVL_INVALID || dft > ESP_PWR_LVL_N0) {
        fail("tx_power_default", (int)dft);
        ok = false;
    }
    return ok;
}

/* ------------------------------------------------------------------------------------------ */
/* Round 1: sweep */
static int supported_bits;

static void sweep_info(void)
{
    uint8_t r[72];
    cmd("rd_local_ver", OP_RD_LOCAL_VER, NULL, 0);
    if (cmd_ret("rd_local_cmds", OP_RD_LOCAL_CMDS, NULL, 0, r, sizeof r) == 0) {
        supported_bits = 0;
        for (int i = 1; i < 65; i++) {
            supported_bits += __builtin_popcount(r[i]);
        }
        printf("BLE VALUE supported_command_bits=%d\n", supported_bits);
    }
    cmd("rd_local_feats", OP_RD_LOCAL_FEATS, NULL, 0);
    cmd("rd_buf_size", OP_RD_BUF_SIZE, NULL, 0);
    cmd("rd_bd_addr", OP_RD_BD_ADDR, NULL, 0);
    cmd("rd_le_host_supp", OP_RD_LE_HOST_SUPP, NULL, 0);
    const uint8_t host_supp[2] = {0x01, 0x00};
    cmd("wr_le_host_supp", OP_WR_LE_HOST_SUPP, host_supp, 2);
    cmd("le_rd_buf_size", LE(0x0002), NULL, 0);
    cmd("le_rd_local_feats", LE(0x0003), NULL, 0);
    cmd("le_rd_supp_states", LE(0x001c), NULL, 0);
    cmd("le_rand", LE(0x0018), NULL, 0);
    /* LE Encrypt, FIPS-197 AES-128 vector; key and data least significant octet first */
    uint8_t enc[32], out[17];
    for (int i = 0; i < 16; i++) {
        enc[15 - i] = (uint8_t)i;
        enc[31 - i] = (uint8_t)(0x11 * i);
    }
    static const uint8_t expect[16] = {0x69, 0xc4, 0xe0, 0xd8, 0x6a, 0x7b, 0x04, 0x30,
                                       0xd8, 0xcd, 0xb7, 0x80, 0x70, 0xb4, 0xc5, 0x5a};
    if (cmd_ret("le_encrypt", LE(0x0017), enc, 32, out, sizeof out) == 0) {
        bool match = true;
        for (int i = 0; i < 16; i++) {
            match &= out[1 + i] == expect[15 - i];
        }
        printf("BLE VALUE le_encrypt_fips197=%d\n", match);
    }
    cmd("le_rd_adv_ch_tx_pw", LE(0x0007), NULL, 0);
    cmd("le_rd_tx_pwr", LE(0x004b), NULL, 0);
    uint8_t path[5];
    if (cmd_ret("le_rd_rf_path_comp", LE(0x004c), NULL, 0, path, sizeof path) == 0) {
        cmd("le_wr_rf_path_comp", LE(0x004d), path + 1, 4);  /* the values just read: no change */
    }
    cmd("le_rd_max_data_len", LE(0x002f), NULL, 0);
    uint8_t sugg[5];
    if (cmd_ret("le_rd_sugg_dft_data_len", LE(0x0023), NULL, 0, sugg, sizeof sugg) == 0) {
        const uint8_t big[4] = {0xfb, 0x00, 0x48, 0x08};  /* 251 octets, 2120 us */
        cmd("le_wr_sugg_dft_data_len", LE(0x0024), big, 4);
        cmd("le_wr_sugg_dft_data_len_restore", LE(0x0024), sugg + 1, 4);
    }
}

static void sweep_lists(void)
{
    uint8_t a[7];
    cmd("le_set_rand_addr", LE(0x0005), addr_nobody, 6);
    cmd("le_rd_wl_size", LE(0x000f), NULL, 0);
    cmd("le_clear_wl", LE(0x0010), NULL, 0);
    a[0] = 0x01;
    memcpy(a + 1, addr_nobody, 6);
    cmd("le_add_wl_random", LE(0x0011), a, 7);
    a[0] = 0x00;
    cmd("le_add_wl_public", LE(0x0011), a, 7);
    cmd("le_rmv_wl_public", LE(0x0012), a, 7);
    a[0] = 0x01;
    cmd("le_rmv_wl_random", LE(0x0012), a, 7);
    cmd("le_rmv_wl_absent", LE(0x0012), a, 7);
    cmd("le_clear_wl_again", LE(0x0010), NULL, 0);
    /* Resolving list: one entry with test IRKs (fixed patterns, not keys of any device). */
    uint8_t rl[39];
    rl[0] = 0x01;
    memcpy(rl + 1, addr_nobody, 6);
    memset(rl + 7, 0x5a, 16);   /* peer IRK */
    memset(rl + 23, 0xa5, 16);  /* local IRK */
    cmd("le_rd_rslv_list_size", LE(0x002a), NULL, 0);
    cmd("le_add_dev_to_rslv_list", LE(0x0027), rl, 39);
    cmd("le_rd_peer_rslv_addr", LE(0x002b), rl, 7);
    cmd("le_rd_loc_rslv_addr", LE(0x002c), rl, 7);
    uint8_t pm[8];
    memcpy(pm, rl, 7);
    pm[7] = 0x01;  /* device privacy mode */
    cmd("le_set_privacy_mode", LE(0x004e), pm, 8);
    const uint8_t to[2] = {0x84, 0x03};  /* 900 s, the default */
    cmd("le_set_rslv_priv_addr_to", LE(0x002e), to, 2);
    const uint8_t on = 1, off = 0;
    cmd("le_set_addr_resol_en_on", LE(0x002d), &on, 1);
    cmd("le_set_addr_resol_en_off", LE(0x002d), &off, 1);
    cmd("le_rmv_dev_from_rslv_list", LE(0x0028), rl, 7);
    cmd("le_rmv_dev_from_rslv_list_absent", LE(0x0028), rl, 7);
    cmd("le_clear_rslv_list", LE(0x0029), NULL, 0);
}

static void sweep_config(void)
{
    const uint8_t chmap[5] = {0xff, 0xff, 0xff, 0xff, 0x1f};
    cmd("le_set_host_ch_class", LE(0x0014), chmap, 5);
    const uint8_t dft_phy[3] = {0x00, 0x03, 0x03};  /* 1M and 2M both ways */
    cmd("le_set_dft_phy", LE(0x0031), dft_phy, 3);
    const uint8_t dft_phy_1m[3] = {0x00, 0x01, 0x01};
    cmd("le_set_dft_phy_1m", LE(0x0031), dft_phy_1m, 3);
    const uint8_t dft_phy_bad[3] = {0x00, 0x00, 0x01};  /* no TX PHY preference given but none allowed: invalid */
    cmd("le_set_dft_phy_invalid", LE(0x0031), dft_phy_bad, 3);
    const uint8_t buf[7] = {0xfb, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00};  /* ACL 251 x 8, no SCO */
    cmd("host_buf_size", OP_HOST_BUF_SIZE, buf, 7);
    const uint8_t fc_on = 0x01, fc_off = 0x00;
    cmd("set_c2h_flow_ctrl_acl", OP_SET_C2H_FC, &fc_on, 1);
    /* The Host Number Of Completed Packets step for a handle that does not exist is dropped entirely: it ends in a
     * retail controller assert (coordinator ruling 2026-12-22, board round 1). */
    cmd("set_c2h_flow_ctrl_off", OP_SET_C2H_FC, &fc_off, 1);
}

/* Legacy advertising and scanning configuration, never enabled. */
static void sweep_legacy_adv_scan(void)
{
    uint8_t p[15] = {0};
    wr16(p, 0x00a0);
    wr16(p + 2, 0x00a0);  /* 100 ms */
    p[4] = 0x03;          /* ADV_NONCONN_IND */
    p[5] = 0x01;          /* own address random */
    p[13] = 0x07;         /* channels 37-39 */
    cmd("le_set_adv_param", LE(0x0006), p, 15);
    uint8_t d[32] = {sizeof adv_data};
    memcpy(d + 1, adv_data, sizeof adv_data);
    cmd("le_set_adv_data", LE(0x0008), d, 32);
    cmd("le_set_scan_rsp_data", LE(0x0009), d, 32);
    const uint8_t off = 0;
    cmd("le_set_adv_en_off", LE(0x000a), &off, 1);
    const uint8_t scan[7] = {0x00, 0x10, 0x00, 0x10, 0x00, 0x01, 0x00};  /* passive, 10 ms/10 ms, random */
    cmd("le_set_scan_param", LE(0x000b), scan, 7);
    const uint8_t scan_off[2] = {0x00, 0x00};
    cmd("le_set_scan_en_off", LE(0x000c), scan_off, 2);
    cmd("le_create_con_cancel_idle", LE(0x000e), NULL, 0);
}

/* Connection-scoped commands on a handle that does not exist (0x0e80): each handler's
 * unknown-connection branch. */
static void sweep_no_link(void)
{
    uint8_t h[32] = {0x80, 0x0e};
    cmd("disconnect_nolink", OP_DISCONNECT, (const uint8_t[]){0x80, 0x0e, 0x13}, 3);
    cmd("rd_rem_ver_nolink", OP_RD_REM_VER, h, 2);
    cmd("le_rd_rem_feats_nolink", LE(0x0016), h, 2);
    cmd("le_rd_chnl_map_nolink", LE(0x0015), h, 2);
    cmd("le_rd_phy_nolink", LE(0x0030), h, 2);
    cmd("rd_rssi_nolink", OP_RD_RSSI, h, 2);
    uint8_t txp[3] = {0x80, 0x0e, 0x00};
    cmd("rd_tx_pwr_lvl_nolink", OP_RD_TX_PWR_LVL, txp, 3);
    cmd("rd_auth_payl_to_nolink", OP_RD_AUTH_PAYL_TO, h, 2);
    uint8_t apt[4] = {0x80, 0x0e, 0xb8, 0x0b};
    cmd("wr_auth_payl_to_nolink", OP_WR_AUTH_PAYL_TO, apt, 4);
    uint8_t cu[14] = {0x80, 0x0e, 0x18, 0x00, 0x28, 0x00, 0x00, 0x00, 0xc8, 0x00, 0x00, 0x00, 0x00, 0x00};
    cmd("le_con_upd_nolink", LE(0x0013), cu, 14);
    uint8_t dl[6] = {0x80, 0x0e, 0xfb, 0x00, 0x48, 0x08};
    cmd("le_set_data_len_nolink", LE(0x0022), dl, 6);
    uint8_t phy[7] = {0x80, 0x0e, 0x00, 0x02, 0x02, 0x00, 0x00};
    cmd("le_set_phy_nolink", LE(0x0032), phy, 7);
    uint8_t enc[28] = {0x80, 0x0e};
    cmd("le_start_enc_nolink", LE(0x0019), enc, 28);
    uint8_t key_reply[18] = {0x80, 0x0e};
    cmd("le_ltk_req_reply_nolink", LE(0x001a), key_reply, 18);
    cmd("le_ltk_req_neg_reply_nolink", LE(0x001b), h, 2);
    cmd("le_rem_con_param_req_reply_nolink", LE(0x0020), cu, 14);
    uint8_t neg[3] = {0x80, 0x0e, 0x3b};
    cmd("le_rem_con_param_req_neg_reply_nolink", LE(0x0021), neg, 3);
}

/* Extended advertising configuration, never enabled, after a reset so the extended interface is chosen. */
static void sweep_ext_adv(void)
{
    cmd("le_rd_max_adv_data_len", LE(0x003a), NULL, 0);
    cmd("le_rd_nb_supp_adv_sets", LE(0x003b), NULL, 0);
    uint8_t p[25] = {0};
    p[0] = 0;
    wr16(p + 1, 0x0010);  /* legacy, non-connectable, non-scannable */
    p[3] = 0xa0;
    p[6] = 0xa0;          /* 100 ms */
    p[9] = 0x07;
    p[10] = 0x01;         /* own address random */
    p[19] = 0x7f;         /* no TX power preference */
    p[20] = 0x01;
    p[22] = 0x01;
    cmd("le_set_ext_adv_param_legacy", LE(0x0036), p, 25);
    uint8_t ra[7] = {0};
    memcpy(ra + 1, addr_set1, 6);
    cmd("le_set_adv_set_rand_addr", LE(0x0035), ra, 7);
    uint8_t d[4 + sizeof adv_data] = {0x00, 0x03, 0x01, sizeof adv_data};
    memcpy(d + 4, adv_data, sizeof adv_data);
    cmd("le_set_ext_adv_data", LE(0x0037), d, sizeof d);
    /* The periodic-advertising commands on a legacy set are dropped as a block (a retail fault on this path;
     * coordinator ruling 2026-12-22, consistent with the no-peradv BLE ruling). */
    const uint8_t ext_off[2] = {0x00, 0x00};  /* disable all sets */
    cmd("le_set_ext_adv_en_off_all", LE(0x0039), ext_off, 2);
    const uint8_t unknown_set[1] = {0x05};
    cmd("le_rmv_adv_set_unknown", LE(0x003c), unknown_set, 1);
    cmd("le_rmv_adv_set", LE(0x003c), p, 1);
    cmd("le_clear_adv_sets", LE(0x003d), NULL, 0);
    /* a legacy command once the extended interface is in use: Command Disallowed */
    cmd("le_rd_adv_ch_tx_pw_after_ext", LE(0x0007), NULL, 0);
}

static void sweep_vendor(void)
{
    /* Duplicate-scan exceptional list (OCF 0x108): add, remove, clean, type 0 = advertiser address. */
    uint8_t exc[11] = {0x00, 0x00, 0x00, 0x00, 0x00};
    memcpy(exc + 5, addr_nobody, 6);
    cmd("vs_dup_exc_list_add", VS(0x0108), exc, 11);
    exc[0] = 0x01;
    cmd("vs_dup_exc_list_remove", VS(0x0108), exc, 11);
    exc[0] = 0x02;
    cmd("vs_dup_exc_list_clean", VS(0x0108), exc, 11);
    /* Advertising report flow control (OCF 0x109 enable/num/threshold, 0x10a update) */
    const uint8_t fc[5] = {0x01, 0x64, 0x00, 0x14, 0x00};
    cmd("vs_adv_flow_ctrl_on", VS(0x0109), fc, 5);
    /* ESP-IDF's host sends this one without waiting for a completion (btsnd_hcic_ble_update_adv_report_flow_control:
     * HCI_CMD_MSG_F_SRC_NOACK) and the controller sends none, so it is sent raw here and the queue drained. */
    const uint8_t upd_pkt[6] = {0x01, (uint8_t)VS(0x010a), (uint8_t)(VS(0x010a) >> 8), 2, 0x0a, 0x00};
    send_raw(upd_pkt, sizeof upd_pkt);
    pump(100);
    printf("BLE HCI vs_adv_flow_ctrl_update sent_noack\n");
    const uint8_t fc_off[5] = {0x00, 0x64, 0x00, 0x14, 0x00};
    cmd("vs_adv_flow_ctrl_off", VS(0x0109), fc_off, 5);
    cmd("vs_clear_legacy_adv", VS(0x010c), NULL, 0);
    const uint8_t csa2 = 0x01;
    cmd("vs_csa2_select", VS(0x0112), &csa2, 1);
    /* Opcodes the controller does not implement: an unused LE OCF and an unused vendor OCF. */
    cmd("le_unknown_ocf", LE(0x007f), NULL, 0);
    cmd("vs_unknown_ocf", VS(0x017f), NULL, 0);
}

static void round_sweep(void)
{
    base_setup();
    sweep_info();
    sweep_lists();
    sweep_config();
    sweep_legacy_adv_scan();
    sweep_no_link();
    cmd("reset_before_ext", OP_RESET, NULL, 0);
    sweep_ext_adv();
    cmd("reset_before_vendor", OP_RESET, NULL, 0);
    sweep_vendor();
    cmd("reset_final", OP_RESET, NULL, 0);
    pump(200);
    /* Lifecycle: the public disable and deinit. */
    esp_err_t err = esp_bt_controller_disable();
    printf("BLE HCI controller_disable st=0x%x\n", (unsigned)err);
    err = esp_bt_controller_deinit();
    printf("BLE HCI controller_deinit st=0x%x\n", (unsigned)err);
    printf("BLE VALUE controller_status=%d\n", (int)esp_bt_controller_get_status());
}

/* ------------------------------------------------------------------------------------------ */
/* Round 2: DTM. RF channel N is 2402 + 2N MHz: 39 is 2480 MHz (above Wi-Fi channel 11's band) and
 * 12 is 2426 MHz (in the gap between Wi-Fi channels 1 and 6). */
static const uint8_t dtm_channels[] = {39, 12};

static void dtm_end(const char *name)
{
    uint8_t r[4] = {0};
    char step[48];
    snprintf(step, sizeof step, "%s_end", name);
    if (cmd_ret(step, LE(0x001f), NULL, 0, r, sizeof r) == 0) {
        printf("BLE INFO %s packets=%u\n", name, (unsigned)rd16(r + 1));
    }
}

static void dtm_run(const char *name, uint16_t opcode, const uint8_t *p, uint8_t len, uint32_t ms)
{
    if (cmd(name, opcode, p, len) == 0) {
        vTaskDelay(pdMS_TO_TICKS(ms));
        dtm_end(name);
    }
}

static void round_dtm(void)
{
    base_setup();
    char name[48];
    cmd("le_test_end_idle", LE(0x001f), NULL, 0);
    for (size_t c = 0; c < sizeof dtm_channels; c++) {
        uint8_t ch = dtm_channels[c];
        snprintf(name, sizeof name, "le_rx_test_ch%u", ch);
        dtm_run(name, LE(0x001d), &ch, 1, 150);
        for (uint8_t payload = 0; payload < 3; payload++) {
            uint8_t tx[3] = {ch, 37, payload};
            snprintf(name, sizeof name, "le_tx_test_ch%u_pl%u", ch, payload);
            dtm_run(name, LE(0x001e), tx, 3, 150);
        }
        for (uint8_t phy = 1; phy <= 3; phy++) {
            uint8_t rx[3] = {ch, phy, 0x00};
            snprintf(name, sizeof name, "le_enh_rx_test_ch%u_phy%u", ch, phy);
            dtm_run(name, LE(0x0033), rx, 3, 150);
        }
        for (uint8_t phy = 1; phy <= 4; phy++) {
            uint8_t tx[4] = {ch, 37, (uint8_t)(phy == 1 ? 0x00 : phy == 2 ? 0x01 : 0x02), phy};
            snprintf(name, sizeof name, "le_enh_tx_test_ch%u_phy%u", ch, phy);
            dtm_run(name, LE(0x0034), tx, 4, 150);
        }
    }
    /* Invalid parameters: RF channel 40, PHY 5 and a payload length over 255 is impossible, so 0x08 payload type */
    uint8_t bad_ch = 40;
    cmd("le_rx_test_bad_channel", LE(0x001d), &bad_ch, 1);
    const uint8_t bad_phy[3] = {39, 0x05, 0x00};
    cmd("le_enh_rx_test_bad_phy", LE(0x0033), bad_phy, 3);
    const uint8_t bad_payload[3] = {39, 37, 0x08};
    cmd("le_tx_test_bad_payload", LE(0x001e), bad_payload, 3);
    cmd("le_test_end_after_invalid", LE(0x001f), NULL, 0);  /* ends a test if one was accepted */
    /* A second test while one runs: Command Disallowed, then end the first. */
    uint8_t ch = 39;
    if (cmd("le_rx_test_busy_first", LE(0x001d), &ch, 1) == 0) {
        cmd("le_rx_test_busy_second", LE(0x001d), &ch, 1);
        vTaskDelay(pdMS_TO_TICKS(50));
        dtm_end("le_rx_test_busy_first");
    }
    cmd("reset_final", OP_RESET, NULL, 0);
}

/* ------------------------------------------------------------------------------------------ */
/* Round 3: advertising with legacy PDUs (legacy commands, then extended commands with legacy properties). */
static void round_extadv(void)
{
    base_setup();
    const uint8_t on = 1, off = 0;
    cmd("le_set_rand_addr", LE(0x0005), addr_peripheral, 6);
    cmd("le_rd_adv_ch_tx_pw", LE(0x0007), NULL, 0);
    uint8_t p[15] = {0};
    wr16(p, 0x00a0);
    wr16(p + 2, 0x00a0);
    p[4] = 0x03;  /* ADV_NONCONN_IND: no scan requests, no connections */
    p[5] = 0x01;
    p[13] = 0x07;
    cmd("le_set_adv_param", LE(0x0006), p, 15);
    uint8_t d[32] = {sizeof adv_data};
    memcpy(d + 1, adv_data, sizeof adv_data);
    cmd("le_set_adv_data", LE(0x0008), d, 32);
    cmd("le_set_scan_rsp_data", LE(0x0009), d, 32);
    cmd("le_set_adv_en_on", LE(0x000a), &on, 1);
    vTaskDelay(pdMS_TO_TICKS(500));
    d[0] = sizeof adv_data2;
    memcpy(d + 1, adv_data2, sizeof adv_data2);
    cmd("le_set_adv_data_while_on", LE(0x0008), d, 32);
    cmd("le_set_scan_rsp_data_while_on", LE(0x0009), d, 32);
    cmd("le_set_adv_param_while_on", LE(0x0006), p, 15);  /* Command Disallowed while advertising */
    vTaskDelay(pdMS_TO_TICKS(500));
    cmd("le_set_adv_en_off", LE(0x000a), &off, 1);
    cmd("le_set_adv_en_off_again", LE(0x000a), &off, 1);

    cmd("reset_before_ext", OP_RESET, NULL, 0);
    base_setup();
    cmd("le_rd_nb_supp_adv_sets", LE(0x003b), NULL, 0);
    for (uint8_t set = 0; set < 2; set++) {
        uint8_t e[25] = {0};
        e[0] = set;
        wr16(e + 1, 0x0010);  /* legacy, non-connectable, non-scannable */
        e[3] = set ? 0xf0 : 0xa0;
        e[6] = set ? 0xf0 : 0xa0;  /* 100 ms and 150 ms */
        e[9] = 0x07;
        e[10] = 0x01;
        e[19] = 0x7f;
        e[20] = 0x01;
        e[22] = 0x01;
        char name[40];
        snprintf(name, sizeof name, "le_set_ext_adv_param_set%u", set);
        cmd(name, LE(0x0036), e, 25);
        uint8_t ra[7] = {set};
        memcpy(ra + 1, set ? addr_set1 : addr_peripheral, 6);
        snprintf(name, sizeof name, "le_set_adv_set_rand_addr_set%u", set);
        cmd(name, LE(0x0035), ra, 7);
        uint8_t ed[4 + sizeof adv_data] = {set, 0x03, 0x01, sizeof adv_data};
        memcpy(ed + 4, set ? adv_data2 : adv_data, sizeof adv_data);
        snprintf(name, sizeof name, "le_set_ext_adv_data_set%u", set);
        cmd(name, LE(0x0037), ed, sizeof ed);
    }
    /* Both sets: set 0 without a limit, set 1 for 1 s (duration in 10 ms units). */
    const uint8_t en2[10] = {0x01, 0x02, 0x00, 0x00, 0x00, 0x00, 0x01, 0x64, 0x00, 0x00};
    uint32_t term = link.le_events[LE_ADV_SET_TERM];
    cmd("le_set_ext_adv_en_two_sets", LE(0x0039), en2, 10);
    await_le("adv_set_term_duration", LE_ADV_SET_TERM, term, 3000);
    printf("BLE VALUE adv_set_term_handle=%u\n", link.adv_term_handle);
    /* Data update while set 0 advertises. */
    uint8_t ed[4 + sizeof adv_data2] = {0x00, 0x03, 0x01, sizeof adv_data2};
    memcpy(ed + 4, adv_data2, sizeof adv_data2);
    cmd("le_set_ext_adv_data_while_on", LE(0x0037), ed, sizeof ed);
    vTaskDelay(pdMS_TO_TICKS(300));
    const uint8_t off_all[2] = {0x00, 0x00};
    cmd("le_set_ext_adv_en_off_all", LE(0x0039), off_all, 2);
    /* Set 1 again, limited to 5 advertising events. */
    const uint8_t en_events[6] = {0x01, 0x01, 0x01, 0x00, 0x00, 0x05};
    term = link.le_events[LE_ADV_SET_TERM];
    cmd("le_set_ext_adv_en_max_events", LE(0x0039), en_events, 6);
    await_le("adv_set_term_max_events", LE_ADV_SET_TERM, term, 3000);
    const uint8_t rm1 = 0x01;
    cmd("le_rmv_adv_set1", LE(0x003c), &rm1, 1);
    cmd("le_clear_adv_sets", LE(0x003d), NULL, 0);
    cmd("le_set_adv_en_after_ext", LE(0x000a), &off, 1);  /* legacy after extended: Command Disallowed */
    cmd("reset_final", OP_RESET, NULL, 0);
}

/* ------------------------------------------------------------------------------------------ */
/* Round 3b (held-adjacent, run only after a ruling): extended (AUX) and periodic advertising. */
static void round_peradv(void)
{
    base_setup();
    uint8_t e[25] = {0};
    e[0] = 0;
    wr16(e + 1, 0x0000);  /* extended, non-connectable, non-scannable */
    e[3] = 0xa0;
    e[6] = 0xa0;
    e[9] = 0x07;
    e[10] = 0x01;
    e[19] = 0x7f;
    e[20] = 0x01;  /* primary 1M */
    e[22] = 0x02;  /* secondary 2M */
    e[23] = 0x01;  /* SID 1 */
    cmd("le_set_ext_adv_param_ext", LE(0x0036), e, 25);
    uint8_t ra[7] = {0};
    memcpy(ra + 1, addr_peripheral, 6);
    cmd("le_set_adv_set_rand_addr", LE(0x0035), ra, 7);
    /* 3 fragments of 60 octets: manufacturer-specific AD (company 0xFFFF, the test value) */
    uint8_t frag[4 + 60];
    for (uint8_t op = 0; op < 3; op++) {
        frag[0] = 0;
        frag[1] = op == 0 ? 0x01 : op == 1 ? 0x00 : 0x02;  /* first, intermediate, last */
        frag[2] = 0x01;
        frag[3] = 60;
        memset(frag + 4, 0x30 + op, 60);
        frag[4] = 59;
        frag[5] = 0xff;
        frag[6] = 0xff;
        frag[7] = 0xff;
        char name[40];
        snprintf(name, sizeof name, "le_set_ext_adv_data_frag%u", op);
        cmd(name, LE(0x0037), frag, sizeof frag);
    }
    const uint8_t per[7] = {0x00, 0x50, 0x00, 0x50, 0x00, 0x00, 0x00};  /* 100 ms */
    cmd("le_set_per_adv_param", LE(0x003e), per, 7);
    uint8_t pd[3 + 20] = {0x00, 0x03, 20};
    memset(pd + 3, 0x50, 20);
    pd[3] = 19;
    pd[4] = 0xff;
    pd[5] = 0xff;
    pd[6] = 0xff;
    cmd("le_set_per_adv_data", LE(0x003f), pd, sizeof pd);
    const uint8_t per_on[2] = {0x01, 0x00};
    cmd("le_set_per_adv_en_on", LE(0x0040), per_on, 2);
    const uint8_t ext_on[6] = {0x01, 0x01, 0x00, 0x00, 0x00, 0x00};
    cmd("le_set_ext_adv_en_on", LE(0x0039), ext_on, 6);
    vTaskDelay(pdMS_TO_TICKS(1000));
    pd[6] = 0xfe;
    cmd("le_set_per_adv_data_while_on", LE(0x003f), pd, sizeof pd);
    frag[1] = 0x03;
    frag[3] = 30;
    frag[4] = 29;
    cmd("le_set_ext_adv_data_while_on", LE(0x0037), frag, 4 + 30);
    vTaskDelay(pdMS_TO_TICKS(1000));
    const uint8_t per_off[2] = {0x00, 0x00};
    cmd("le_set_per_adv_en_off", LE(0x0040), per_off, 2);
    const uint8_t off_all[2] = {0x00, 0x00};
    cmd("le_set_ext_adv_en_off_all", LE(0x0039), off_all, 2);
    cmd("le_clear_adv_sets", LE(0x003d), NULL, 0);
    cmd("reset_final", OP_RESET, NULL, 0);
}

/* ------------------------------------------------------------------------------------------ */
/* Rounds 4: the connection with the peer C3. */
static uint16_t acl_max_len = 27;

static void acl_send(const char *tag, const uint8_t *payload, uint8_t n)
{
    uint8_t packet[5 + 4 + 4 + 32];
    packet[0] = 0x02;
    wr16(packet + 1, (uint16_t)(link.handle | 0x2000));  /* PB: first automatically flushable */
    wr16(packet + 3, (uint16_t)(4 + 4 + n));
    wr16(packet + 5, (uint16_t)(4 + n));                 /* L2CAP length */
    wr16(packet + 7, 0x0040);                            /* the two test hosts' own channel */
    memcpy(packet + 9, tag, 4);
    if (n) {
        memcpy(packet + 13, payload, n);
    }
    uint32_t done = link.acl_tx_done;
    send_raw(packet, (uint16_t)(13 + n));
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(2000);
    while (link.acl_tx_done == done && link.connected && (int32_t)(end - xTaskGetTickCount()) > 0) {
        pump(20);
    }
    printf("BLE HCI acl_tx_%s done=%d\n", tag, link.acl_tx_done != done);
}

/* Wait for an ACL message with this tag, running `service` (parameter or key requests) meanwhile;
 * messages with other tags go to `other` (may be NULL). */
static bool acl_wait(const char *tag, uint32_t ms, void (*service)(void), void (*other)(const acl_msg_t *))
{
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(ms);
    acl_msg_t msg;
    while (link.connected && (int32_t)(end - xTaskGetTickCount()) > 0) {
        if (service) {
            service();
        }
        while (acl_pop(&msg)) {
            if (strcmp(msg.tag, tag) == 0) {
                printf("BLE HCI acl_rx_%s ok\n", tag);
                return true;
            }
            if (other) {
                other(&msg);
            }
        }
        pump(20);
    }
    printf("BLE HCI acl_rx_%s none\n", tag);
    return false;
}

/* Data channel maps. Channel k is 2404 + 2k MHz for k 0-10 and 2428 + 2(k - 11) MHz for k 11-36.
 * The connection never uses 22-34 (2450-2474 MHz, Wi-Fi channel 11, the production mesh); the
 * partial map also drops 0-10 (2404-2424 MHz, under Wi-Fi channel 1). */
static const uint8_t chmap_no_ch11[5] = {0xff, 0xff, 0x3f, 0x00, 0x18};
static const uint8_t chmap_partial[5] = {0x00, 0xf8, 0x3f, 0x00, 0x18};

static void conn_common_setup(const uint8_t *own)
{
    base_setup();
    uint8_t r[8];
    if (cmd_ret("le_rd_buf_size", LE(0x0002), NULL, 0, r, sizeof r) == 0 && rd16(r + 1)) {
        acl_max_len = rd16(r + 1);
    }
    cmd("le_set_rand_addr", LE(0x0005), own, 6);
    const uint8_t buf[7] = {0xfb, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00};
    cmd("host_buf_size", OP_HOST_BUF_SIZE, buf, 7);
    const uint8_t fc_on = 0x01;
    if (cmd("set_c2h_flow_ctrl_acl", OP_SET_C2H_FC, &fc_on, 1) == 0) {
        host_flow_control = true;
    }
    const uint8_t dft_phy[3] = {0x00, 0x07, 0x07};  /* 1M, 2M and coded */
    cmd("le_set_dft_phy", LE(0x0031), dft_phy, 3);
    /* The central's classification sets the new connection's channel map. */
    cmd("le_set_host_ch_class_no_ch11", LE(0x0014), chmap_no_ch11, 5);
}

/* Link-level reads both roles make. */
static void conn_reads(void)
{
    uint8_t h[3];
    wr16(h, link.handle);
    cmd("le_rd_chnl_map", LE(0x0015), h, 2);
    cmd("rd_rssi", OP_RD_RSSI, h, 2);
    h[2] = 0x00;
    cmd("rd_tx_pwr_lvl_current", OP_RD_TX_PWR_LVL, h, 3);
    h[2] = 0x01;
    cmd("rd_tx_pwr_lvl_max", OP_RD_TX_PWR_LVL, h, 3);
    cmd("le_rd_phy", LE(0x0030), h, 2);
    cmd("rd_auth_payl_to", OP_RD_AUTH_PAYL_TO, h, 2);
}

static void set_phy(const char *name, uint8_t phys, uint16_t options)
{
    uint8_t p[7];
    wr16(p, link.handle);
    p[2] = 0x00;
    p[3] = phys;
    p[4] = phys;
    wr16(p + 5, options);
    uint32_t before = link.le_events[LE_PHY_UPD_CMP];
    if (cmd(name, LE(0x0032), p, 7) == 0) {
        await_le(name, LE_PHY_UPD_CMP, before, 3000);
    }
}

static void set_data_len(const char *name, uint16_t octets, uint16_t time_us)
{
    uint8_t p[6];
    wr16(p, link.handle);
    wr16(p + 2, octets);
    wr16(p + 4, time_us);
    uint32_t before = link.le_events[LE_DATA_LEN_CHG];
    if (cmd(name, LE(0x0022), p, 6) == 0) {
        await_le(name, LE_DATA_LEN_CHG, before, 3000);
    }
}

static void read_remote(const char *who)
{
    char name[40];
    uint8_t h[2];
    wr16(h, link.handle);
    uint32_t before = link.le_events[LE_RD_REM_FEATS_CMP];
    snprintf(name, sizeof name, "le_rd_rem_feats_%s", who);
    if (cmd(name, LE(0x0016), h, 2) == 0) {
        await_le(name, LE_RD_REM_FEATS_CMP, before, 3000);
    }
    before = link.events[EV_RD_REM_VER_CMP];
    snprintf(name, sizeof name, "rd_rem_ver_%s", who);
    if (cmd(name, OP_RD_REM_VER, h, 2) == 0) {
        await_ev(name, EV_RD_REM_VER_CMP, before, 3000);
    }
}

/* Throwaway LTK, EDIV and Rand, drawn from the central's controller (LE Rand) each run and
 * sent to the peripheral in the clear over the test link; never stored. */
static uint8_t ltk[16], ediv_rand[10];

static void central_draw_key(void)
{
    uint8_t r[9];
    for (int i = 0; i < 4; i++) {
        if (cmd_ret(NULL, LE(0x0018), NULL, 0, r, sizeof r) != 0) {
            fail("le_rand", i);
            return;
        }
        if (i < 2) {
            memcpy(ltk + 8 * i, r + 1, 8);
        } else if (i == 2) {
            memcpy(ediv_rand + 2, r + 1, 8);
        } else {
            memcpy(ediv_rand, r + 1, 2);
        }
    }
}

static void central_start_enc(const char *name, uint8_t awaited_code)
{
    uint8_t p[28];
    wr16(p, link.handle);
    memcpy(p + 2, ediv_rand + 2, 8);  /* Rand */
    memcpy(p + 10, ediv_rand, 2);     /* EDIV */
    memcpy(p + 12, ltk, 16);
    uint32_t before = link.events[awaited_code];
    if (cmd(name, LE(0x0019), p, 28) == 0) {
        await_ev(name, awaited_code, before, 5000);
    }
}

/* Central: answer the peripheral's connection parameter requests, the first one negatively. */
static int param_requests;

static void central_service(void)
{
    if (!link.rem_param_req_pending) {
        return;
    }
    link.rem_param_req_pending = false;
    param_requests++;
    if (param_requests == 1) {
        uint8_t neg[3];
        memcpy(neg, link.rem_param_req, 2);
        neg[2] = 0x3b;  /* Unacceptable Connection Parameters */
        cmd("le_rem_con_param_req_neg_reply", LE(0x0021), neg, 3);
    } else {
        uint8_t rep[14];
        memcpy(rep, link.rem_param_req, 10);  /* handle, interval min/max, latency, timeout as asked */
        memset(rep + 10, 0, 4);
        cmd("le_rem_con_param_req_reply", LE(0x0020), rep, 14);
    }
}

static bool central_connect(bool extended)
{
    uint32_t before = link.le_events[LE_CON_CMP] + link.le_events[LE_ENH_CON_CMP];
    if (extended) {
        /* LE Extended Create Connection on 1M only. */
        uint8_t p[10 + 16] = {0};
        p[0] = 0x00;  /* no filter accept list */
        p[1] = 0x01;  /* own random */
        p[2] = 0x01;  /* peer random */
        memcpy(p + 3, addr_peripheral, 6);
        p[9] = 0x01;  /* 1M */
        wr16(p + 10, 0x0060);
        wr16(p + 12, 0x0030);
        wr16(p + 14, 0x0018);
        wr16(p + 16, 0x0018);  /* 30 ms */
        wr16(p + 18, 0x0000);
        wr16(p + 20, 0x00c8);  /* 2 s */
        if (cmd("le_ext_create_con", LE(0x0043), p, sizeof p) != 0) {
            return false;
        }
    } else {
        uint8_t p[25] = {0};
        wr16(p, 0x0060);
        wr16(p + 2, 0x0030);
        p[4] = 0x00;
        p[5] = 0x01;
        memcpy(p + 6, addr_peripheral, 6);
        p[12] = 0x01;
        wr16(p + 13, 0x0018);
        wr16(p + 15, 0x0018);
        wr16(p + 17, 0x0000);
        wr16(p + 19, 0x00c8);
        if (cmd("le_create_con", LE(0x000d), p, 25) != 0) {
            return false;
        }
    }
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(C3_BLE_VHCI_PEER ? 3600000 : 60000);
    while (link.le_events[LE_CON_CMP] + link.le_events[LE_ENH_CON_CMP] == before &&
           (int32_t)(end - xTaskGetTickCount()) > 0) {
        pump(50);
    }
    if (!link.connected) {
        cmd("le_create_con_cancel", LE(0x000e), NULL, 0);
        pump(200);
        printf("BLE HCI connect ev=none\n");
        return false;
    }
    printf("BLE HCI connect ev=0x00 role=%u\n", link.role);
    return true;
}

static void central_session(int cycle)
{
    /* A create-connection to an address nobody uses, cancelled: Connection Complete with 0x02. */
    if (cycle == 0) {
        uint8_t p[25] = {0};
        wr16(p, 0x0060);
        wr16(p + 2, 0x0030);
        p[5] = 0x01;
        memcpy(p + 6, addr_nobody, 6);
        p[12] = 0x01;
        wr16(p + 13, 0x0018);
        wr16(p + 15, 0x0018);
        wr16(p + 19, 0x00c8);
        uint32_t before = link.le_events[LE_CON_CMP] + link.le_events[LE_ENH_CON_CMP];
        if (cmd("le_create_con_nobody", LE(0x000d), p, 25) == 0) {
            vTaskDelay(pdMS_TO_TICKS(200));
            cmd("le_create_con_cancel", LE(0x000e), NULL, 0);
            TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(2000);
            while (link.le_events[LE_CON_CMP] + link.le_events[LE_ENH_CON_CMP] == before &&
                   (int32_t)(end - xTaskGetTickCount()) > 0) {
                pump(20);
            }
            printf("BLE HCI le_create_con_cancelled ev=0x%02x\n",
                   link.le_events[LE_ENH_CON_CMP] ? link.last_le_status[LE_ENH_CON_CMP] : link.last_le_status[LE_CON_CMP]);
        }
    }
    if (!central_connect(cycle % 2 == 1)) {
        return;
    }
    /* Let the peripheral's own feature exchange run first (peripheral-initiated). */
    vTaskDelay(pdMS_TO_TICKS(1000));
    pump(0);
    read_remote("central");
    conn_reads();
    set_data_len("le_set_data_len_central", 251, 2120);
    set_phy("le_set_phy_2m", 0x02, 0);
    set_phy("le_set_phy_coded_s8", 0x04, 2);
    set_phy("le_set_phy_1m", 0x01, 0);
    uint8_t cu[14];
    wr16(cu, link.handle);
    wr16(cu + 2, 0x0028);
    wr16(cu + 4, 0x0028);  /* 50 ms */
    wr16(cu + 6, 0x0000);
    wr16(cu + 8, 0x0190);  /* 4 s */
    wr16(cu + 10, 0x0000);
    wr16(cu + 12, 0x0000);
    uint32_t before = link.le_events[LE_CON_UPD_CMP];
    if (cmd("le_con_upd_central", LE(0x0013), cu, 14) == 0) {
        await_le("le_con_upd_central", LE_CON_UPD_CMP, before, 5000);
    }
    /* Channel map update: data channels 0-10 dropped as well, then back. */
    cmd("le_set_host_ch_class_partial", LE(0x0014), chmap_partial, 5);
    vTaskDelay(pdMS_TO_TICKS(3000));
    pump(0);
    conn_reads();
    cmd("le_set_host_ch_class_restore", LE(0x0014), chmap_no_ch11, 5);
    vTaskDelay(pdMS_TO_TICKS(2000));
    pump(0);
    /* Hand the turn to the peripheral, answering its parameter requests until it is done. */
    central_draw_key();
    acl_send("KEY_", ltk, 16);
    acl_send("EDRN", ediv_rand, 10);
    acl_send("TURN", NULL, 0);
    acl_wait("DONE", 30000, central_service, NULL);
    printf("BLE VALUE param_requests=%d\n", param_requests);
    /* Encryption: the peripheral rejects the first LTK request, accepts the second; then a key refresh. */
    central_start_enc("le_start_enc_rejected", EV_ENC_CHANGE);
    if (link.connected) {
        central_start_enc("le_start_enc", EV_ENC_CHANGE);
    }
    if (link.connected) {
        central_start_enc("le_start_enc_refresh", EV_KEY_REFRESH_CMP);
    }
    if (link.connected) {
        /* LE ping: authenticated payload timeout 1 s on a quiet link. */
        uint8_t apt[4];
        wr16(apt, link.handle);
        wr16(apt + 2, 0x0064);
        cmd("wr_auth_payl_to", OP_WR_AUTH_PAYL_TO, apt, 4);
        vTaskDelay(pdMS_TO_TICKS(3500));
        pump(0);
        conn_reads();
        acl_send("ENCD", NULL, 0);
        acl_wait("BYE_", 10000, NULL, NULL);
        uint8_t disc[3];
        wr16(disc, link.handle);
        disc[2] = 0x13;
        before = link.events[EV_DISC_CMP];
        if (cmd("disconnect", OP_DISCONNECT, disc, 3) == 0) {
            await_ev("disconnect", EV_DISC_CMP, before, 5000);
        }
    }
    printf("BLE INFO acl_rx=%" PRIu32 " acl_tx_done=%" PRIu32 " le_ping_like_events=%" PRIu32 "\n", link.acl_rx,
           link.acl_tx_done, link.events[EV_AUTH_PAYL_TO_EXP]);
}

static int ltk_requests;
static bool have_key;
static uint8_t peer_ltk[16], peer_ediv_rand[10];

static bool have_ltk;

static void peripheral_key(const acl_msg_t *msg)
{
    if (strcmp(msg->tag, "KEY_") == 0 && msg->len >= 16) {
        memcpy(peer_ltk, msg->data, 16);
        have_ltk = true;
    } else if (strcmp(msg->tag, "EDRN") == 0 && msg->len >= 10 && have_ltk) {
        memcpy(peer_ediv_rand, msg->data, 10);
        have_key = true;
    }
}

static void peripheral_service(void)
{
    if (!link.ltk_req_pending) {
        return;
    }
    link.ltk_req_pending = false;
    ltk_requests++;
    uint8_t h[18];
    wr16(h, link.handle);
    bool match = have_key && memcmp(link.ltk_req_rand, peer_ediv_rand + 2, 8) == 0 &&
                 memcmp(link.ltk_req_ediv, peer_ediv_rand, 2) == 0;
    if (ltk_requests == 1 || !match) {
        cmd("le_ltk_req_neg_reply", LE(0x001b), h, 2);
    } else {
        memcpy(h + 2, peer_ltk, 16);
        cmd("le_ltk_req_reply", LE(0x001a), h, 18);
    }
}

static void peripheral_advertise(void)
{
    /* Low-duty directed advertising (ADV_DIRECT_IND) to the central's test address only. */
    uint8_t p[15] = {0};
    wr16(p, 0x00a0);
    wr16(p + 2, 0x00a0);
    p[4] = 0x04;
    p[5] = 0x01;
    p[6] = 0x01;
    memcpy(p + 7, addr_central, 6);
    p[13] = 0x07;
    cmd("le_set_adv_param_direct", LE(0x0006), p, 15);
    const uint8_t on = 1;
    cmd("le_set_adv_en_direct", LE(0x000a), &on, 1);
}

static void peripheral_session(void)
{
    ltk_requests = 0;
    have_key = false;
    have_ltk = false;
    peripheral_advertise();
    TickType_t end = xTaskGetTickCount() + pdMS_TO_TICKS(C3_BLE_VHCI_PEER ? 3600000 : 60000);
    while (!link.connected && (int32_t)(end - xTaskGetTickCount()) > 0) {
        pump(50);
    }
    if (!link.connected) {
        const uint8_t off = 0;
        cmd("le_set_adv_en_off", LE(0x000a), &off, 1);
        printf("BLE HCI connect ev=none\n");
        return;
    }
    printf("BLE HCI connect ev=0x00 role=%u\n", link.role);
    /* Peripheral-initiated feature exchange first, before the central's. */
    vTaskDelay(pdMS_TO_TICKS(200));
    read_remote("peripheral");
    /* Wait for the turn (the central's procedures run meanwhile). */
    bool turn = acl_wait("TURN", 40000, peripheral_service, peripheral_key);
    if (turn) {
        conn_reads();
        /* Connection parameter request: the central rejects the first, accepts the second. */
        for (int attempt = 0; attempt < 2 && link.connected; attempt++) {
            uint8_t cu[14];
            wr16(cu, link.handle);
            wr16(cu + 2, 0x0020);
            wr16(cu + 4, 0x0030);  /* 40-60 ms */
            wr16(cu + 6, 0x0000);
            wr16(cu + 8, 0x0190);
            wr16(cu + 10, 0x0000);
            wr16(cu + 12, 0x0000);
            uint32_t before = link.le_events[LE_CON_UPD_CMP];
            const char *name = attempt ? "le_con_upd_peripheral_accepted" : "le_con_upd_peripheral_rejected";
            if (cmd(name, LE(0x0013), cu, 14) == 0) {
                await_le(name, LE_CON_UPD_CMP, before, 8000);
            }
        }
        set_phy("le_set_phy_2m_peripheral", 0x02, 0);
        set_data_len("le_set_data_len_peripheral", 200, 1712);
        acl_send("DONE", NULL, 0);
    }
    /* Serve the central's encryption attempts until it says ENCD, then enable LE ping here too. */
    bool encd = acl_wait("ENCD", 40000, peripheral_service, peripheral_key);
    printf("BLE VALUE ltk_requests=%d\n", ltk_requests);
    if (encd && link.connected) {
        uint8_t apt[4];
        wr16(apt, link.handle);
        wr16(apt + 2, 0x0064);
        cmd("wr_auth_payl_to_peripheral", OP_WR_AUTH_PAYL_TO, apt, 4);
        vTaskDelay(pdMS_TO_TICKS(2500));
        pump(0);
        acl_send("BYE_", NULL, 0);
    }
    uint32_t before = link.events[EV_DISC_CMP];
    if (link.connected) {
        await_ev("disconnected_by_central", EV_DISC_CMP, before, 15000);
    }
    printf("BLE INFO acl_rx=%" PRIu32 " acl_tx_done=%" PRIu32 "\n", link.acl_rx, link.acl_tx_done);
}

static void reset_link(void)
{
    memset(&link, 0, sizeof link);
    acl_head = acl_tail = 0;
    host_flow_control = false;
    param_requests = 0;
}

static void round_conn(bool central)
{
    for (int cycle = 0;; cycle++) {
        reset_link();
        conn_common_setup(central ? addr_central : addr_peripheral);
        if (central) {
            central_session(cycle);
        } else {
            peripheral_session();
        }
        cmd("reset_end", OP_RESET, NULL, 0);
        pump(100);
        /* The measured board runs two sessions (central: legacy, then extended create connection). */
        if (!C3_BLE_VHCI_PEER && cycle == 1) {
            break;
        }
        if (C3_BLE_VHCI_PEER) {
            printf("BLE INFO peer cycle=%d failures=%d\n", cycle, failures);
            failures = 0;
            vTaskDelay(pdMS_TO_TICKS(1000));
        }
    }
}

/* ------------------------------------------------------------------------------------------ */
static const char *round_name(int round)
{
    switch (round) {
    case ROUND_SWEEP: return "sweep";
    case ROUND_DTM: return "dtm";
    case ROUND_EXTADV: return "extadv";
    case ROUND_PERADV: return "peradv";
    case ROUND_CONN_CENTRAL: return "conn_central";
    case ROUND_CONN_PERIPHERAL: return "conn_peripheral";
    default: return "unknown";
    }
}

static void round_task(void *arg)
{
    const int round = C3_BLE_VHCI_ROUND;
    if (cap_tx_power()) {
        esp_vhci_host_register_callback(&vhci_callbacks);
        switch (round) {
        case ROUND_SWEEP: round_sweep(); break;
        case ROUND_DTM: round_dtm(); break;
        case ROUND_EXTADV: round_extadv(); break;
        case ROUND_PERADV: round_peradv(); break;
        case ROUND_CONN_CENTRAL: round_conn(true); break;
        case ROUND_CONN_PERIPHERAL: round_conn(false); break;
        default: fail("unknown_round", round); break;
        }
    }
    if (rx_dropped) {
        fail("vhci_rx_dropped", (int)rx_dropped);
    }
    printf("BLE heap internal_free=%u\n", (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL));
    if (failures == 0) {
        printf("BLE PASS vhci_%s\n", round_name(round));
        printf("=== BLE diagnostic finished without test errors ===\n");
    } else {
        printf("=== BLE diagnostic failed ===\n");
    }
    vTaskDelete(NULL);
}

void app_main(void)
{
    printf("=== BLE diagnostic start variant=%s round=%s peer=%d ===\n", C3_BLE_VARIANT,
           round_name(C3_BLE_VHCI_ROUND), C3_BLE_VHCI_PEER);
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        err = nvs_flash_init();
    }
    if (err != ESP_OK) {
        fail("nvs_flash_init", err);
    }
    rx_queue = xQueueCreate(24, sizeof(pkt_t));
    esp_bt_controller_config_t cfg = BT_CONTROLLER_INIT_CONFIG_DEFAULT();
    err = esp_bt_controller_init(&cfg);
    if (err == ESP_OK) {
        err = esp_bt_controller_enable(ESP_BT_MODE_BLE);
    }
    if (err != ESP_OK || rx_queue == NULL) {
        fail("controller_start", err);
        printf("=== BLE diagnostic failed ===\n");
        return;
    }
    printf("BLE PASS controller_init status=%d\n", (int)esp_bt_controller_get_status());
    xTaskCreate(round_task, "vhci_round", 8192, NULL, 5, NULL);
}
