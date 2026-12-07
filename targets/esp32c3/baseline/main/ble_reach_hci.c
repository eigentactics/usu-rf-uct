/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
/*
 * Opt-in HCI command sweep for the BLE board workload (C3_BLE_HCI_REACH=ON; see ble_diagnostic.c).
 *
 * After the GATT exchange, the board's own NimBLE host sends the controller HCI commands that the
 * GATT workload never uses: reads, configuration that is never followed by an enable, LE Encrypt,
 * and the controller's P-256 commands (NimBLE does Secure Connections crypto on the host, so the
 * controller's ECC code runs only through LE Read Local P-256 Public Key and LE Generate DHKey).
 *
 * The P-256 commands run only with C3_BLE_HCI_P256 as well: the ROM-override build's
 * r_bigHexInversion256 hangs on them (reported 2026-12-07), and the rest of the sweep must not wait on it.
 *
 * Nothing here makes the radio transmit or receive: no command enables advertising, scanning,
 * periodic sync, connection creation or a test mode. Addresses are fixed static-random test values
 * that are never put on the air.
 *
 * Every command prints one line, compared between images (tools/ble-board-pair.py, "hci"):
 *   BLE HCI <name> rc=0x<rc> [values]
 * rc is NimBLE's code: 0, or 0x200 + the controller's HCI status. A command that finds the
 * controller in the wrong state (no pending connection to cancel, no such sync) still reaches its
 * handler and returns that state's HCI status, which both images must agree on. A host-side
 * failure (no acknowledgement, a malformed one) prints BLE FAIL.
 *
 * Response lengths must be exact: NimBLE resets the host if a successful command's response
 * parameters differ from the length asked for.
 */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "host/ble_hs.h"
#include "nimble/hci_common.h"

/* NimBLE host (host/src/ble_hs_hci_priv.h): send one command and wait for its acknowledgement. */
int ble_hs_hci_cmd_tx(uint16_t opcode, const void *cmd, uint8_t cmd_len, void *rsp, uint8_t rsp_len);

void c3_ble_hci_fail(const char *reason, int rc);

#define LE(ocf) BLE_HCI_OP(BLE_HCI_OGF_LE, (ocf))

static int hci(const char *name, uint16_t opcode, const void *cmd, uint8_t cmd_len, void *rsp, uint8_t rsp_len,
               const char *values)
{
    int rc = ble_hs_hci_cmd_tx(opcode, cmd, cmd_len, rsp, rsp_len);
    if (rc != 0 && (rc < BLE_HS_ERR_HCI_BASE || rc >= BLE_HS_ERR_HCI_BASE + 0x100)) {
        c3_ble_hci_fail(name, rc);
    }
    printf("BLE HCI %s rc=0x%x%s%s\n", name, rc, values ? " " : "", values ? values : "");
    return rc;
}

static void hex(char *out, size_t size, const uint8_t *bytes, size_t n, bool reverse)
{
    size_t at = 0;
    for (size_t i = 0; i < n && at + 3 <= size; i++) {
        at += snprintf(out + at, size - at, "%02x", bytes[reverse ? n - 1 - i : i]);
    }
}

/* Fixed static-random test addresses (two top bits set), little-endian as HCI sends them; never used on air. */
static const uint8_t test_addr[6] = {0x01, 0x00, 0x00, 0x00, 0x00, 0xc0};
static const uint8_t test_addr2[6] = {0x02, 0x00, 0x00, 0x00, 0x00, 0xc0};

/* The Core specification's P-256 debug public key (Vol 3, Part H, 2.3.5.6.1), X then Y, most significant first. */
static const char debug_pub_x[] = "20b003d2f297be2c5e2c83a7e9f9a5b9eff49111acf4fddbcc0301480e359de6";
static const char debug_pub_y[] = "dc809c49652aeb6d63329abf5a52155c766345c28fed3024741c8ed01589d28b";

static uint8_t hex_byte(const char *p)
{
    uint8_t v = 0;
    for (int i = 0; i < 2; i++) {
        char c = p[i];
        v = (uint8_t)(v << 4 | (c <= '9' ? c - '0' : (c | 0x20) - 'a' + 10));
    }
    return v;
}

static void reads(void)
{
    char v[96];
    uint8_t r[16];

    if (hci("le_rd_supp_states", LE(BLE_HCI_OCF_LE_RD_SUPP_STATES), NULL, 0, r, 8, NULL) == 0) {
        hex(v, sizeof v, r, 8, true);
        printf("BLE HCI le_rd_supp_states states=%s\n", v);
    }
    if (hci("le_rd_transmit_power", LE(BLE_HCI_OCF_LE_RD_TRANSMIT_POWER), NULL, 0, r, 2, NULL) == 0) {
        printf("BLE HCI le_rd_transmit_power min=%d max=%d\n", (int8_t)r[0], (int8_t)r[1]);
    }
    uint8_t path[4];
    if (hci("le_rd_rf_path_compensation", LE(BLE_HCI_OCF_LE_RD_RF_PATH_COMPENSATION), NULL, 0, path, 4, NULL) == 0) {
        printf("BLE HCI le_rd_rf_path_compensation tx=%d rx=%d\n", (int16_t)(path[0] | path[1] << 8),
               (int16_t)(path[2] | path[3] << 8));
        /* write the values just read back: no change */
        hci("le_wr_rf_path_compensation", LE(BLE_HCI_OCF_LE_WR_RF_PATH_COMPENSATION), path, 4, NULL, 0, NULL);
    }
    if (hci("le_rd_adv_chan_txpwr", LE(BLE_HCI_OCF_LE_RD_ADV_CHAN_TXPWR), NULL, 0, r, 1, NULL) == 0) {
        printf("BLE HCI le_rd_adv_chan_txpwr dbm=%d\n", (int8_t)r[0]);
    }
    if (hci("le_rd_white_list_size", LE(BLE_HCI_OCF_LE_RD_WHITE_LIST_SIZE), NULL, 0, r, 1, NULL) == 0) {
        printf("BLE HCI le_rd_white_list_size size=%u\n", r[0]);
    }
    if (hci("le_rd_resolv_list_size", LE(BLE_HCI_OCF_LE_RD_RESOLV_LIST_SIZE), NULL, 0, r, 1, NULL) == 0) {
        printf("BLE HCI le_rd_resolv_list_size size=%u\n", r[0]);
    }
    if (hci("le_rd_max_data_len", LE(BLE_HCI_OCF_LE_RD_MAX_DATA_LEN), NULL, 0, r, 8, NULL) == 0) {
        hex(v, sizeof v, r, 8, false);
        printf("BLE HCI le_rd_max_data_len raw=%s\n", v);
    }
    uint8_t sugg[4];
    if (hci("le_rd_sugg_def_data_len", LE(BLE_HCI_OCF_LE_RD_SUGG_DEF_DATA_LEN), NULL, 0, sugg, 4, NULL) == 0) {
        hex(v, sizeof v, sugg, 4, false);
        printf("BLE HCI le_rd_sugg_def_data_len raw=%s\n", v);
        hci("le_wr_sugg_def_data_len", LE(BLE_HCI_OCF_LE_WR_SUGG_DEF_DATA_LEN), sugg, 4, NULL, 0, NULL);
    }
    if (hci("le_rd_num_of_adv_sets", LE(BLE_HCI_OCF_LE_RD_NUM_OF_ADV_SETS), NULL, 0, r, 1, NULL) == 0) {
        printf("BLE HCI le_rd_num_of_adv_sets n=%u\n", r[0]);
    }
    if (hci("le_rd_max_adv_data_len", LE(BLE_HCI_OCF_LE_RD_MAX_ADV_DATA_LEN), NULL, 0, r, 2, NULL) == 0) {
        printf("BLE HCI le_rd_max_adv_data_len len=%u\n", r[0] | r[1] << 8);
    }
    if (hci("le_rd_periodic_adv_list_size", LE(BLE_HCI_OCF_LE_RD_PERIODIC_ADV_LIST_SIZE), NULL, 0, r, 1, NULL) == 0) {
        printf("BLE HCI le_rd_periodic_adv_list_size size=%u\n", r[0]);
    }
    uint8_t ident[7] = {0};
    memcpy(ident + 1, test_addr, 6);
    hci("le_rd_local_resolv_addr", LE(BLE_HCI_OCF_LE_RD_LOCAL_RESOLV_ADDR), ident, 7, r, 6, NULL);
    hci("le_rd_peer_resolv_addr", LE(BLE_HCI_OCF_LE_RD_PEER_RESOLV_ADDR), ident, 7, r, 6, NULL);
}

static void config(void)
{
    uint8_t addr[7];
    hci("le_set_rand_addr", LE(BLE_HCI_OCF_LE_SET_RAND_ADDR), test_addr, 6, NULL, 0, NULL);
    const uint8_t chmap[5] = {0xff, 0xff, 0xff, 0xff, 0x1f};
    hci("le_set_host_chan_class", LE(BLE_HCI_OCF_LE_SET_HOST_CHAN_CLASS), chmap, 5, NULL, 0, NULL);
    const uint8_t dft_phy[3] = {0x00, 0x01, 0x01};  /* prefer 1M both ways */
    hci("le_set_default_phy", LE(BLE_HCI_OCF_LE_SET_DEFAULT_PHY), dft_phy, 3, NULL, 0, NULL);
    const uint8_t rpa_tmo[2] = {0x84, 0x03};  /* 900 s, the default */
    hci("le_set_rpa_tmo", LE(BLE_HCI_OCF_LE_SET_RPA_TMO), rpa_tmo, 2, NULL, 0, NULL);
    addr[0] = 1;  /* random */
    memcpy(addr + 1, test_addr, 6);
    hci("le_add_white_list", LE(BLE_HCI_OCF_LE_ADD_WHITE_LIST), addr, 7, NULL, 0, NULL);
    hci("le_rmv_white_list", LE(BLE_HCI_OCF_LE_RMV_WHITE_LIST), addr, 7, NULL, 0, NULL);
    hci("le_clear_white_list", LE(BLE_HCI_OCF_LE_CLEAR_WHITE_LIST), NULL, 0, NULL, 0, NULL);
    hci("le_rmv_resolv_list", LE(BLE_HCI_OCF_LE_RMV_RESOLV_LIST), addr, 7, NULL, 0, NULL);
    /* legacy and extended scan parameters, never enabled */
    const uint8_t scan[7] = {0x00, 0x10, 0x00, 0x10, 0x00, 0x00, 0x00};
    hci("le_set_scan_params", LE(BLE_HCI_OCF_LE_SET_SCAN_PARAMS), scan, 7, NULL, 0, NULL);
    const uint8_t ext_scan[8] = {0x00, 0x00, 0x01, 0x00, 0x10, 0x00, 0x10, 0x00};
    hci("le_set_ext_scan_param", LE(BLE_HCI_OCF_LE_SET_EXT_SCAN_PARAM), ext_scan, 8, NULL, 0, NULL);
    /* an extended (non-connectable, non-scannable) and a periodic advertising set at 0 dBm, never enabled */
    uint8_t p[25] = {0};
    p[0] = 0;                               /* handle */
    p[3] = 0xa0; p[6] = 0xa0;               /* intervals 100 ms */
    p[9] = 0x07;                            /* channels 37-39 */
    p[10] = 0;                              /* own address public */
    p[19] = 0;                              /* TX power 0 dBm requested */
    p[20] = 0x01; p[22] = 0x01;             /* primary and secondary PHY 1M */
    uint8_t selected = 0x7f;
    if (hci("le_set_ext_adv_param", LE(BLE_HCI_OCF_LE_SET_EXT_ADV_PARAM), p, 25, &selected, 1, NULL) == 0) {
        printf("BLE HCI le_set_ext_adv_param selected_dbm=%d\n", (int8_t)selected);
    }
    uint8_t set_addr[7] = {0};
    memcpy(set_addr + 1, test_addr2, 6);
    hci("le_set_adv_set_rnd_addr", LE(BLE_HCI_OCF_LE_SET_ADV_SET_RND_ADDR), set_addr, 7, NULL, 0, NULL);
    const uint8_t data[7] = {0x00, 0x03, 0x01, 0x03, 0x02, 0x01, 0x06};  /* flags AD only */
    hci("le_set_ext_adv_data", LE(BLE_HCI_OCF_LE_SET_EXT_ADV_DATA), data, 7, NULL, 0, NULL);
    hci("le_set_ext_scan_rsp_data", LE(BLE_HCI_OCF_LE_SET_EXT_SCAN_RSP_DATA), data, 7, NULL, 0, NULL);
    const uint8_t per[7] = {0x00, 0x50, 0x00, 0x50, 0x00, 0x00, 0x00};  /* 100 ms, no TX power field */
    hci("le_set_periodic_adv_params", LE(BLE_HCI_OCF_LE_SET_PERIODIC_ADV_PARAMS), per, 7, NULL, 0, NULL);
    const uint8_t per_data[5] = {0x00, 0x03, 0x02, 0x01, 0x06};
    hci("le_set_periodic_adv_data", LE(BLE_HCI_OCF_LE_SET_PERIODIC_ADV_DATA), per_data, 5, NULL, 0, NULL);
    hci("le_remove_adv_set", LE(BLE_HCI_OCF_LE_REMOVE_ADV_SET), p, 1, NULL, 0, NULL);
    hci("le_clear_adv_sets", LE(BLE_HCI_OCF_LE_CLEAR_ADV_SETS), NULL, 0, NULL, 0, NULL);
    /* periodic advertiser list, with a test address */
    uint8_t entry[8] = {0x01};
    memcpy(entry + 1, test_addr, 6);
    entry[7] = 0;  /* SID */
    hci("le_add_dev_to_periodic_adv_list", LE(BLE_HCI_OCF_LE_ADD_DEV_TO_PERIODIC_ADV_LIST), entry, 8, NULL, 0, NULL);
    hci("le_rem_dev_from_periodic_adv_list", LE(BLE_HCI_OCF_LE_REM_DEV_FROM_PERIODIC_ADV_LIST), entry, 8, NULL, 0, NULL);
    hci("le_clear_periodic_adv_list", LE(BLE_HCI_OCF_LE_CLEAR_PERIODIC_ADV_LIST), NULL, 0, NULL, 0, NULL);
    /* cancels and terminations with nothing pending: each handler returns its state's HCI status */
    hci("le_create_conn_cancel", LE(BLE_HCI_OCF_LE_CREATE_CONN_CANCEL), NULL, 0, NULL, 0, NULL);
    hci("le_periodic_adv_create_sync_cancel", LE(BLE_HCI_OCF_LE_PERIODIC_ADV_CREATE_SYNC_CANCEL), NULL, 0, NULL, 0, NULL);
    const uint8_t sync_handle[2] = {0x01, 0x00};
    hci("le_periodic_adv_term_sync", LE(BLE_HCI_OCF_LE_PERIODIC_ADV_TERM_SYNC), sync_handle, 2, NULL, 0, NULL);
}

static void crypto(void)
{
    char v[96];
    /* LE Encrypt, FIPS-197 AES-128 vector; HCI carries key and data least significant octet first */
    uint8_t cmd[32], out[16];
    for (int i = 0; i < 16; i++) {
        cmd[15 - i] = (uint8_t)i;                    /* key 000102..0f */
        cmd[31 - i] = (uint8_t)(0x11 * i);           /* plaintext 00112233..ff */
    }
    if (hci("le_encrypt", LE(BLE_HCI_OCF_LE_ENCRYPT), cmd, 32, out, 16, NULL) == 0) {
        hex(v, sizeof v, out, 16, true);
        printf("BLE HCI le_encrypt ciphertext=%s expect=69c4e0d86a7b0430d8cdb78070b4c55a\n", v);
    }
#if C3_BLE_HCI_P256
    /* the controller's P-256: its own key pair, then a DHKey against the specification's debug key */
    hci("le_rd_p256_pubkey", LE(BLE_HCI_OCF_LE_RD_P256_PUBKEY), NULL, 0, NULL, 0, NULL);
    vTaskDelay(pdMS_TO_TICKS(3000));
    uint8_t key[64];
    for (int i = 0; i < 32; i++) {  /* HCI: least significant octet first */
        key[i] = hex_byte(debug_pub_x + 2 * (31 - i));
        key[32 + i] = hex_byte(debug_pub_y + 2 * (31 - i));
    }
    hci("le_gen_dhkey", LE(BLE_HCI_OCF_LE_GEN_DHKEY), key, 64, NULL, 0, NULL);
    vTaskDelay(pdMS_TO_TICKS(3000));
#else
    (void)debug_pub_x;
    (void)debug_pub_y;
    (void)hex_byte;
#endif
}

void c3_ble_reach_hci(void)
{
    printf("BLE HCI sweep start\n");
    reads();
    config();
    crypto();
    printf("BLE HCI sweep done\n");
}
