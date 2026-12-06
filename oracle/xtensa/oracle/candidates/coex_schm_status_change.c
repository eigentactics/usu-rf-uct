/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04), to validate a fixture of the S3 grading
 * harness; not a worker submission.  This is the project's C3 reconstruction
 * (baseline/main/rate_helpers/coex_schm_status_change.c) with one change for the ESP32-S3 body: with
 * external coexistence on and Wi-Fi neither scanning nor connecting, bit 1 of the external status
 * selects coex_schm_external_coex_wifi_default_rxonly.  Unchanged, the C3 source fails that case. */
#include <stdint.h>
#include "../../../../baseline/main/rate_helpers/coexist/coexist.h"   /* the C3 reconstruction's declarations */

extern const uint8_t coex_schm_all_default[];
extern const uint8_t coex_schm_external_coex_wifi_scan[];
extern const uint8_t coex_schm_external_coex_wifi_connecting[];
extern const uint8_t coex_schm_external_coex_wifi_default[];
extern const uint8_t coex_schm_external_coex_wifi_default_rxonly[];   /* ESP32-S3 only */

#define BT_SCHEMES(X, w)                \
    X(bt_idle_wifi_##w)                 \
    X(bt_a2dp_paused_wifi_##w)          \
    X(bt_a2dp_wifi_##w)                 \
    X(bt_sniff_sco_wifi_##w)            \
    X(bt_conn_wifi_##w)                 \
    X(bt_piscan_wifi_##w)               \
    X(bt_default_wifi_##w)              \
    X(bt_page_wifi_##w)                 \
    X(bt_inq_wifi_##w)

#define MESH_SCHEMES(X, m, w)                        \
    X(ble_mesh_##m##_wifi_##w)                       \
    X(ble_mesh_##m##_bt_a2dp_paused_wifi_##w)         \
    X(ble_mesh_##m##_bt_a2dp_wifi_##w)                \
    X(ble_mesh_##m##_bt_sniff_sco_wifi_##w)           \
    X(ble_mesh_##m##_bt_conn_wifi_##w)                \
    X(ble_mesh_##m##_bt_piscan_wifi_##w)              \
    X(ble_mesh_##m##_bt_default_wifi_##w)

#define BLE_SCHEMES(X, w)                   \
    X(ble_default_bt_idle_wifi_##w)         \
    X(ble_default_bt_a2dp_wifi_##w)         \
    X(ble_default_bt_default_wifi_##w)

#define WIFI_ROWS(M, X) \
    M(X, scan)         \
    M(X, connecting)   \
    M(X, conn)

#define MESH_ROWS(M, X, m) \
    M(X, m, scan)         \
    M(X, m, connecting)   \
    M(X, m, conn)

#define DECLARE(name) extern const uint8_t coex_schm_##name[];
WIFI_ROWS(BT_SCHEMES, DECLARE)
MESH_ROWS(MESH_SCHEMES, DECLARE, config)
MESH_ROWS(MESH_SCHEMES, DECLARE, traffic)
MESH_ROWS(MESH_SCHEMES, DECLARE, standby)
WIFI_ROWS(BLE_SCHEMES, DECLARE)
#undef DECLARE

enum wifi_mode {
    WIFI_SCAN,
    WIFI_CONNECTING,
    WIFI_CONN
};

enum bt_mode {
    BT_IDLE,
    BT_A2DP_PAUSED,
    BT_A2DP,
    BT_SNIFF_SCO,
    BT_CONN,
    BT_PISCAN,
    BT_DEFAULT,
    BT_PAGE,
    BT_INQ
};

enum mesh_mode {
    MESH_CONFIG,
    MESH_TRAFFIC,
    MESH_STANDBY
};

#define ADDRESS(name) coex_schm_##name,
#define BT_ROW(X, w) { BT_SCHEMES(X, w) },
#define MESH_ROW(X, m, w) { MESH_SCHEMES(X, m, w) },
#define BLE_ROW(X, w) { BLE_SCHEMES(X, w) },

static const uint8_t *const bt_schemes[3][9] = {
    WIFI_ROWS(BT_ROW, ADDRESS)
};

static const uint8_t *const mesh_schemes[3][3][7] = {
    [MESH_CONFIG]  = { MESH_ROWS(MESH_ROW, ADDRESS, config) },
    [MESH_TRAFFIC] = { MESH_ROWS(MESH_ROW, ADDRESS, traffic) },
    [MESH_STANDBY] = { MESH_ROWS(MESH_ROW, ADDRESS, standby) }
};

static const uint8_t *const ble_schemes[3][3] = {
    WIFI_ROWS(BLE_ROW, ADDRESS)
};

#undef BLE_ROW
#undef MESH_ROW
#undef BT_ROW
#undef ADDRESS
#undef MESH_ROWS
#undef WIFI_ROWS
#undef BLE_SCHEMES
#undef MESH_SCHEMES
#undef BT_SCHEMES

static inline uint16_t read_status(const uint16_t *status)
{
    return *(const volatile uint16_t *)status;
}

static inline void write_scheme(const uint8_t *scheme)
{
    /* Stored as a plain word, as retail does. */
    *(volatile uint32_t *)(void *)&coex_schm_env.scheme = (uint32_t)(uintptr_t)scheme;
}

static inline enum bt_mode select_bt_mode(uint16_t bt, int use_page_inq,
                                          enum wifi_mode wifi)
{
    if (bt == 0)
        return BT_IDLE;

    /* Only the non-mesh connecting case gives A2DP priority over page/inq. */
    if (use_page_inq && (wifi != WIFI_CONNECTING || !(bt & 0x30u))) {
        if (bt & 0x40u)
            return BT_PAGE;
        if (bt & 0x02u)
            return BT_INQ;
    }

    if (bt & ESP_COEX_BT_ST_A2DP_PAUSED)
        return BT_A2DP_PAUSED;
    if (bt & ESP_COEX_BT_ST_A2DP_STREAMING)
        return BT_A2DP;
    if (bt & 0x88u)
        return BT_SNIFF_SCO;
    if (bt & 0x04u)
        return BT_CONN;
    if (bt & 0x01u)
        return BT_PISCAN;
    return BT_DEFAULT;
}

int coex_schm_status_change(void)
{
    const uint16_t external_status = read_status(&coex_schm_env.external_coex_status);
    const uint16_t wifi = read_status(&coex_schm_env.wifi_status);

    write_scheme(coex_schm_all_default);

    const uint16_t ble = read_status(&coex_schm_env.ble_status);
    const uint16_t bt = read_status(&coex_schm_env.bt_status);
    const uint16_t i154 = read_status(&coex_schm_env.i154_status);
    enum wifi_mode mode;
    enum mesh_mode mesh;

    if (external_status & 1u) {
        if (wifi & 1u)
            write_scheme(coex_schm_external_coex_wifi_scan);
        else if (wifi & 2u)
            write_scheme(coex_schm_external_coex_wifi_connecting);
        else if (external_status & 2u)
            write_scheme(coex_schm_external_coex_wifi_default_rxonly);
        else
            write_scheme(coex_schm_external_coex_wifi_default);
        return ble;
    }

    if (wifi & 1u)
        mode = WIFI_SCAN;
    else if (wifi & 2u)
        mode = WIFI_CONNECTING;
    else if (wifi & 4u)
        mode = WIFI_CONN;
    else
        return (ble == 0 && i154 == 0) || (ble & 0x38u) ||
                       (ble & 0x3au) == 2u
                   ? ble
                   : (uint32_t)(ble | bt);

    if (ble == 0 && i154 == 0) {
        write_scheme(bt_schemes[mode][select_bt_mode(bt, 1, mode)]);
        return ble;
    }

    if (ble & ESP_COEX_BLE_ST_MESH_CONFIG)
        mesh = MESH_CONFIG;
    else if ((ble & ESP_COEX_BLE_ST_MESH_TRAFFIC) || (ble & 0x3au) == 2u)
        mesh = MESH_TRAFFIC;
    else if (ble & ESP_COEX_BLE_ST_MESH_STANDBY)
        mesh = MESH_STANDBY;
    else {
        const unsigned column =
            bt == 0 ? 0u : (bt & ESP_COEX_BT_ST_A2DP_STREAMING) ? 1u : 2u;
        write_scheme(ble_schemes[mode][column]);
        return (uint32_t)(ble | bt);
    }

    write_scheme(mesh_schemes[mesh][mode][select_bt_mode(bt, 0, mode)]);
    return ble;
}
