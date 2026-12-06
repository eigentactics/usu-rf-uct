/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* BLE soak app for evidence/ble-soak-01 (coordinator-authored).
 *
 * One NimBLE image (BLE 5 extended advertising, periodic advertising and sync, central and
 * peripheral), driven line by line over the USB-Serial-JTAG console by tools/ble-soak.py.
 * Its GAP/GATT code follows ESP-IDF v6.1.1's own examples: throughput_app/gatt
 * (bleprph_throughput, blecent_throughput: MTU, DLE, write-without-response and notify
 * streams), ble_periodic_adv and ble_periodic_sync (instance, SID, sync create and re-sync on
 * loss), ble_multi_conn (several links from one central, one advertising set per link) and
 * blecent (scan, connect, discover). The same image runs on the DUT (retail, removed or
 * removed-romov) and on the retail peer; only the commands differ.
 *
 * Every result is one console line starting "SOAK ". Commands:
 *   adv on|off [N]          connectable advertising sets (legacy PDUs, 40 ms), N = 1..2;
 *                           set k advertises the name C3S-XXXX-k from its own random address
 *   beacon on|off [N]       N (1..2) scannable non-connectable legacy sets at 30 ms, names
 *                           C3B-XXXX-k, each with a scan response
 *   pa on|off [ITVL_MS]     extended non-connectable set 4 (SID 5) + periodic advertising with a
 *                           300-byte payload (AUX_SYNC_IND + AUX_CHAIN_IND): "C3SP", u32 0,
 *                           pattern. Set once: the controller refuses a fragmented data update
 *                           while the train runs (NimBLE rc=3), so the payload stays fixed
 *   sync on|off             find a periodic train from another C3S board (SID 5), sync to it
 *                           and re-sync after every loss
 *   scan active|passive|off continuous extended scan, 100% duty, duplicates not filtered
 *   tput NAME SECS          central: connect, MTU 247, DLE 251, 2M, then repeat
 *                           {5 s write-no-rsp, 5 s notify, 50 indications, 50 reads, 50 writes}
 *   cycles NAME N           central: N x {scan, connect, MTU, discover, read, disconnect}
 *   multi SECS NAME...      central: keep links to every NAME, round-robin reads, SECS per
 *                           session, then disconnect all; repeat until stop
 *   stop                    end the running central command
 *   reboot                  esp_restart() (the driver resets the peer between segments)
 *   stat                    print the stat line now
 */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "esp_heap_caps.h"
#include "esp_mac.h"
#include "esp_random.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "host/ble_hs.h"
#include "host/util/util.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "nvs_flash.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"

extern uint32_t esp_get_ble_isr_err_counter(uint32_t index);

#define MAX_LINKS 4
#define ADV_SETS 2           /* connectable: instances 0, 1 */
#define BEACON_BASE 2        /* beacons: instances 2..3 */
#define BEACON_SETS 2
#define PA_INSTANCE 4
#define PA_SID 5
#define PA_LEN 300
#define NLAT 64

static const ble_uuid128_t svc_uuid =
    BLE_UUID128_INIT(0x01, 0x50, 0x33, 0x43, 0x00, 0x00, 0x2a, 0x7c, 0x4b, 0x41, 0x2a, 0x7c, 0x00, 0x50, 0x3c, 0xc3);
static const ble_uuid128_t data_uuid =
    BLE_UUID128_INIT(0x02, 0x50, 0x33, 0x43, 0x00, 0x00, 0x2a, 0x7c, 0x4b, 0x41, 0x2a, 0x7c, 0x00, 0x50, 0x3c, 0xc3);
static const ble_uuid128_t ctrl_uuid =
    BLE_UUID128_INIT(0x03, 0x50, 0x33, 0x43, 0x00, 0x00, 0x2a, 0x7c, 0x4b, 0x41, 0x2a, 0x7c, 0x00, 0x50, 0x3c, 0xc3);
static const ble_uuid128_t ind_uuid =
    BLE_UUID128_INIT(0x04, 0x50, 0x33, 0x43, 0x00, 0x00, 0x2a, 0x7c, 0x4b, 0x41, 0x2a, 0x7c, 0x00, 0x50, 0x3c, 0xc3);
static const ble_uuid128_t tok_uuid =
    BLE_UUID128_INIT(0x05, 0x50, 0x33, 0x43, 0x00, 0x00, 0x2a, 0x7c, 0x4b, 0x41, 0x2a, 0x7c, 0x00, 0x50, 0x3c, 0xc3);

static uint16_t h_data, h_ctrl, h_ind, h_tok;
static char base_name[12];
static uint8_t own_addr_type;
static volatile bool synced, stop_req;
static QueueHandle_t cmd_q;
static SemaphoreHandle_t ev_sem;  /* central procedures signal completion */
static volatile int ev_status;

static inline uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }
static inline int64_t now_us(void) { return esp_timer_get_time(); }

/* ---- counters --------------------------------------------------------------------------- */
static volatile uint32_t c_conn, c_disc, c_conn_fail, c_adv_restart, c_host_reset, c_gap_err;
static volatile uint32_t c_mtu_evt, c_notify_tx_fail;

static uint32_t isr_err_sum(void)
{
    uint32_t s = 0;
    for (uint32_t i = 0; i < 23; i++) s += esp_get_ble_isr_err_counter(i);
    return s;
}

static int count_links(void);
static volatile uint32_t c_wr_enomem;
static void print_stat(void)
{
    printf("SOAK stat up_ms=%" PRIu32 " heap=%u minheap=%u largest=%u conn=%" PRIu32 " disc=%" PRIu32
           " conn_fail=%" PRIu32 " links=%d adv_restart=%" PRIu32 " host_reset=%" PRIu32 " gap_err=%" PRIu32
           " isr_err=%" PRIu32 " ntf_fail=%" PRIu32 " wr_enomem=%" PRIu32 "\n",
           now_ms(), (unsigned)esp_get_free_heap_size(), (unsigned)esp_get_minimum_free_heap_size(),
           (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_8BIT), c_conn, c_disc, c_conn_fail,
           count_links(), c_adv_restart, c_host_reset, c_gap_err, isr_err_sum(),
           c_notify_tx_fail, c_wr_enomem);
}

static int cmp_u32(const void *a, const void *b)
{
    uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b;
    return x < y ? -1 : x > y;
}

static void print_lat(const char *op, uint16_t conn, uint32_t *v, int n, int fail)
{
    if (n > 0) qsort(v, n, sizeof(*v), cmp_u32);
    printf("SOAK lat op=%s h=%u n=%d fail=%d p50_us=%" PRIu32 " p90_us=%" PRIu32 " max_us=%" PRIu32 "\n", op,
           conn, n, fail, n ? v[n / 2] : 0, n ? v[(n * 9) / 10] : 0, n ? v[n - 1] : 0);
}

/* ---- server side ------------------------------------------------------------------------ */
struct srv_link {
    bool used;
    uint16_t h;
    uint64_t rx_bytes;
    uint32_t rx_pkts, rx_gaps, rx_bad, rx_next;
    bool sub_data, sub_ind;
};
static struct srv_link srv[MAX_LINKS];
static QueueHandle_t srv_q;   /* server jobs: notify stream, indications */
struct srv_job { uint16_t h; char op; uint32_t arg; };
static volatile uint16_t ind_wait_h = 0xffff;
static SemaphoreHandle_t ind_sem;
static volatile int ind_status;
static uint32_t tok_val;

static struct srv_link *srv_find(uint16_t h, bool make)
{
    for (int i = 0; i < MAX_LINKS; i++)
        if (srv[i].used && srv[i].h == h) return &srv[i];
    if (!make) return NULL;
    for (int i = 0; i < MAX_LINKS; i++)
        if (!srv[i].used) {
            memset(&srv[i], 0, sizeof(srv[i]));
            srv[i].used = true;
            srv[i].h = h;
            return &srv[i];
        }
    return NULL;
}

static void fill_pattern(uint8_t *b, int len, uint32_t seq)
{
    memcpy(b, &seq, 4);
    for (int i = 4; i < len; i++) b[i] = (uint8_t)(seq + i);
}

static bool check_pattern(const uint8_t *b, int len, uint32_t *seq)
{
    if (len < 4) return false;
    memcpy(seq, b, 4);
    for (int i = 4; i < len; i++)
        if (b[i] != (uint8_t)(*seq + i)) return false;
    return true;
}

static int gatt_access(uint16_t conn, uint16_t attr, struct ble_gatt_access_ctxt *ctxt, void *arg)
{
    static uint8_t buf[512];
    uint16_t len = 0;
    if (ctxt->op == BLE_GATT_ACCESS_OP_READ_CHR) {
        if (attr == h_tok) {
            /* MTU-sized read: the token, then the pattern. */
            int n = ble_att_mtu(conn) - 1;
            if (n > 244) n = 244;
            if (n < 8) n = 8;
            fill_pattern(buf, n, tok_val);
            return os_mbuf_append(ctxt->om, buf, n) == 0 ? 0 : BLE_ATT_ERR_INSUFFICIENT_RES;
        }
        return os_mbuf_append(ctxt->om, "c3s", 3) == 0 ? 0 : BLE_ATT_ERR_INSUFFICIENT_RES;
    }
    if (ctxt->op != BLE_GATT_ACCESS_OP_WRITE_CHR) return BLE_ATT_ERR_UNLIKELY;
    if (ble_hs_mbuf_to_flat(ctxt->om, buf, sizeof(buf), &len) != 0) return BLE_ATT_ERR_INVALID_ATTR_VALUE_LEN;
    struct srv_link *l = srv_find(conn, true);
    if (!l) return BLE_ATT_ERR_INSUFFICIENT_RES;
    if (attr == h_data) {
        uint32_t seq;
        l->rx_pkts++;
        l->rx_bytes += len;
        if (!check_pattern(buf, len, &seq)) {
            l->rx_bad++;
        } else {
            /* rx_next == 0 means "first write of a phase"; a write with response (seq 0xffffffff)
             * only checks the pattern. */
            if (seq != 0xffffffffu) {
                if (l->rx_next && seq != l->rx_next) l->rx_gaps += (seq > l->rx_next) ? seq - l->rx_next : 1;
                l->rx_next = seq + 1;
            }
        }
        return 0;
    }
    if (attr == h_ctrl && len >= 1) {
        uint32_t arg32 = 0;
        if (len >= 5) memcpy(&arg32, buf + 1, 4);
        switch (buf[0]) {
        case 'W':  /* start of a client write stream */
            l->rx_bytes = 0; l->rx_pkts = l->rx_gaps = l->rx_bad = l->rx_next = 0;
            return 0;
        case 'w':  /* end of it: report what arrived */
            printf("SOAK srv_wrx h=%u bytes=%" PRIu64 " pkts=%" PRIu32 " gaps=%" PRIu32 " bad=%" PRIu32 "\n", conn,
                   l->rx_bytes, l->rx_pkts, l->rx_gaps, l->rx_bad);
            return 0;
        case 'N': case 'I': {
            struct srv_job j = {.h = conn, .op = (char)buf[0], .arg = arg32};
            return xQueueSend(srv_q, &j, 0) == pdTRUE ? 0 : BLE_ATT_ERR_INSUFFICIENT_RES;
        }
        default:
            return BLE_ATT_ERR_UNLIKELY;
        }
    }
    return BLE_ATT_ERR_UNLIKELY;
}

static const struct ble_gatt_svc_def gatt_svcs[] = {
    {
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = &svc_uuid.u,
        .characteristics = (struct ble_gatt_chr_def[]){
            {.uuid = &data_uuid.u, .access_cb = gatt_access, .val_handle = &h_data,
             .flags = BLE_GATT_CHR_F_WRITE_NO_RSP | BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_NOTIFY},
            {.uuid = &ctrl_uuid.u, .access_cb = gatt_access, .val_handle = &h_ctrl, .flags = BLE_GATT_CHR_F_WRITE},
            {.uuid = &ind_uuid.u, .access_cb = gatt_access, .val_handle = &h_ind,
             .flags = BLE_GATT_CHR_F_READ | BLE_GATT_CHR_F_INDICATE},
            {.uuid = &tok_uuid.u, .access_cb = gatt_access, .val_handle = &h_tok, .flags = BLE_GATT_CHR_F_READ},
            {0},
        },
    },
    {0},
};

/* Server jobs run here, off the host task. */
static void srv_task(void *p)
{
    static uint8_t buf[256];
    static uint32_t lat[NLAT];
    struct srv_job j;
    for (;;) {
        xQueueReceive(srv_q, &j, portMAX_DELAY);
        if (j.op == 'N') {
            /* Notify stream for arg ms, then one 4-byte end marker (seq 0xffffffff). */
            int n = ble_att_mtu(j.h) - 3;
            if (n > 244) n = 244;
            uint32_t seq = 1, enomem = 0, fail = 0;
            uint64_t bytes = 0;
            int64_t end = now_us() + (int64_t)j.arg * 1000;
            while (now_us() < end && ble_gap_conn_find(j.h, NULL) == 0) {
                fill_pattern(buf, n, seq);
                struct os_mbuf *om = ble_hs_mbuf_from_flat(buf, n);
                if (!om) { enomem++; vTaskDelay(1); continue; }
                int rc = ble_gatts_notify_custom(j.h, h_data, om);
                if (rc == 0) { seq++; bytes += n; }
                else if (rc == BLE_HS_ENOMEM || rc == BLE_HS_ENOMEM_EVT) { enomem++; vTaskDelay(1); }
                else { fail++; c_notify_tx_fail++; vTaskDelay(2); }
            }
            uint32_t endm = 0xffffffffu;
            for (int tries = 0; tries < 200; tries++) {
                struct os_mbuf *om = ble_hs_mbuf_from_flat(&endm, 4);
                if (om && ble_gatts_notify_custom(j.h, h_data, om) == 0) break;
                vTaskDelay(5);
            }
            printf("SOAK srv_ntx h=%u pkts=%" PRIu32 " bytes=%" PRIu64 " enomem=%" PRIu32 " fail=%" PRIu32 "\n", j.h,
                   seq - 1, bytes, enomem, fail);
        } else if (j.op == 'I') {
            int nl = 0, fail = 0;
            for (uint32_t i = 0; i < j.arg && i < 1000; i++) {
                if (ble_gap_conn_find(j.h, NULL) != 0) { fail++; break; }
                uint8_t v[8];
                fill_pattern(v, sizeof(v), i);
                struct os_mbuf *om = ble_hs_mbuf_from_flat(v, sizeof(v));
                xSemaphoreTake(ind_sem, 0);
                ind_wait_h = j.h;
                int64_t t0 = now_us();
                if (!om || ble_gatts_indicate_custom(j.h, h_ind, om) != 0) { fail++; vTaskDelay(10); continue; }
                if (xSemaphoreTake(ind_sem, pdMS_TO_TICKS(5000)) != pdTRUE || ind_status != BLE_HS_EDONE) { fail++; continue; }
                if (nl < NLAT) lat[nl++] = (uint32_t)(now_us() - t0);
            }
            ind_wait_h = 0xffff;
            print_lat("indicate", j.h, lat, nl, fail);
        }
    }
}

/* ---- advertising ------------------------------------------------------------------------ */
static bool adv_on[ADV_SETS], beacon_on[BEACON_SETS], pa_on;
static int adv_gap_event(struct ble_gap_event *event, void *arg);

static int set_name_data(uint8_t inst, const char *name, bool conn, bool scan_rsp)
{
    struct ble_hs_adv_fields f = {0};
    if (conn) f.flags = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP;
    if (!scan_rsp) {
        f.name = (uint8_t *)name;
        f.name_len = strlen(name);
        f.name_is_complete = 1;
    } else {
        static const uint8_t mfg[] = {0xe5, 0x02, 'C', '3', 'S', 'R', 0, 1, 2, 3, 4, 5, 6, 7, 8, 9};
        f.mfg_data = mfg;
        f.mfg_data_len = sizeof(mfg);
    }
    struct os_mbuf *om = os_msys_get_pkthdr(BLE_HS_ADV_MAX_SZ, 0);
    if (!om) return BLE_HS_ENOMEM;
    int rc = ble_hs_adv_set_fields_mbuf(&f, om);
    if (rc) { os_mbuf_free_chain(om); return rc; }
    return scan_rsp ? ble_gap_ext_adv_rsp_set_data(inst, om) : ble_gap_ext_adv_set_data(inst, om);
}

static int legacy_set(uint8_t inst, bool connectable, int itvl_ms, const char *name)
{
    struct ble_gap_ext_adv_params p = {0};
    p.connectable = connectable;
    p.scannable = 1;     /* legacy ADV_IND / ADV_SCAN_IND */
    p.legacy_pdu = 1;
    p.own_addr_type = BLE_OWN_ADDR_RANDOM;
    p.primary_phy = BLE_HCI_LE_PHY_1M;
    p.secondary_phy = BLE_HCI_LE_PHY_1M;
    p.tx_power = 127;
    p.sid = inst;
    p.itvl_min = BLE_GAP_ADV_ITVL_MS(itvl_ms);
    p.itvl_max = BLE_GAP_ADV_ITVL_MS(itvl_ms);
    if (ble_gap_ext_adv_active(inst)) ble_gap_ext_adv_stop(inst);
    int rc = ble_gap_ext_adv_configure(inst, &p, NULL, adv_gap_event, (void *)(uintptr_t)inst);
    if (rc) return rc;
    /* A per-set static random address derived from the public one. */
    ble_addr_t a;
    ble_hs_id_copy_addr(BLE_ADDR_PUBLIC, a.val, NULL);
    a.type = BLE_ADDR_RANDOM;
    a.val[5] = 0xc0 | inst;
    if ((rc = ble_gap_ext_adv_set_addr(inst, &a)) != 0) return rc;
    if ((rc = set_name_data(inst, name, connectable, false)) != 0) return rc;
    if ((rc = set_name_data(inst, name, connectable, true)) != 0) return rc;
    return ble_gap_ext_adv_start(inst, 0, 0);
}

static void adv_restart(uint8_t inst)
{
    char name[20];
    snprintf(name, sizeof(name), "%s-%u", base_name, inst);
    int rc = legacy_set(inst, true, 40, name);
    c_adv_restart++;
    if (rc) { c_gap_err++; printf("SOAK err op=adv inst=%u rc=%d\n", inst, rc); }
}

static void pa_update(uint32_t seq)
{
    static uint8_t d[PA_LEN];
    /* One manufacturer-specific AD structure per 254 bytes would be cleaner; the payload is raw
     * (the receiver only checks the pattern), as in ble_periodic_adv. */
    d[0] = 'C'; d[1] = '3'; d[2] = 'S'; d[3] = 'P';
    memcpy(d + 4, &seq, 4);
    for (int i = 8; i < PA_LEN; i++) d[i] = (uint8_t)(i * 7);
    struct os_mbuf *om = os_msys_get_pkthdr(PA_LEN, 0);
    if (!om) { c_gap_err++; return; }
    if (os_mbuf_append(om, d, PA_LEN)) { os_mbuf_free_chain(om); c_gap_err++; return; }
#if MYNEWT_VAL(BLE_PERIODIC_ADV_ENH)
    int rc = ble_gap_periodic_adv_set_data(PA_INSTANCE, om, NULL);
#else
    int rc = ble_gap_periodic_adv_set_data(PA_INSTANCE, om);
#endif
    if (rc) { c_gap_err++; printf("SOAK err op=pa_data rc=%d\n", rc); }
}

static void pa_start(int itvl_ms)
{
    struct ble_gap_ext_adv_params p = {0};
    p.own_addr_type = BLE_OWN_ADDR_RANDOM;
    p.primary_phy = BLE_HCI_LE_PHY_1M;
    p.secondary_phy = BLE_HCI_LE_PHY_2M;
    p.tx_power = 127;
    p.sid = PA_SID;
    p.itvl_min = BLE_GAP_ADV_ITVL_MS(100);
    p.itvl_max = BLE_GAP_ADV_ITVL_MS(100);
    int rc = ble_gap_ext_adv_configure(PA_INSTANCE, &p, NULL, adv_gap_event, (void *)(uintptr_t)PA_INSTANCE);
    ble_addr_t a;
    ble_hs_id_copy_addr(BLE_ADDR_PUBLIC, a.val, NULL);
    a.type = BLE_ADDR_RANDOM;
    a.val[5] = 0xc0 | PA_INSTANCE;
    if (!rc) rc = ble_gap_ext_adv_set_addr(PA_INSTANCE, &a);
    if (!rc) {
        struct ble_hs_adv_fields f = {0};
        char name[20];
        snprintf(name, sizeof(name), "%s-P", base_name);
        f.name = (uint8_t *)name;
        f.name_len = strlen(name);
        f.name_is_complete = 1;
        struct os_mbuf *om = os_msys_get_pkthdr(BLE_HS_ADV_MAX_FIELD_SZ, 0);
        rc = om ? ble_hs_adv_set_fields_mbuf(&f, om) : BLE_HS_ENOMEM;
        if (!rc) rc = ble_gap_ext_adv_set_data(PA_INSTANCE, om);
    }
    if (!rc) {
        struct ble_gap_periodic_adv_params pp = {0};
        pp.itvl_min = BLE_GAP_PERIODIC_ITVL_MS(itvl_ms);
        pp.itvl_max = BLE_GAP_PERIODIC_ITVL_MS(itvl_ms);
        rc = ble_gap_periodic_adv_configure(PA_INSTANCE, &pp);
    }
    if (!rc) pa_update(0);
#if MYNEWT_VAL(BLE_PERIODIC_ADV_ENH)
    struct ble_gap_periodic_adv_start_params ep = {0};
    if (!rc) rc = ble_gap_periodic_adv_start(PA_INSTANCE, &ep);
#else
    if (!rc) rc = ble_gap_periodic_adv_start(PA_INSTANCE);
#endif
    if (!rc) rc = ble_gap_ext_adv_start(PA_INSTANCE, 0, 0);
    printf("SOAK pa_start rc=%d itvl_ms=%d\n", rc, itvl_ms);
    pa_on = rc == 0;
}

/* ---- scanning, sync --------------------------------------------------------------------- */
enum { SCAN_OFF, SCAN_ACTIVE, SCAN_PASSIVE, SCAN_SYNC, SCAN_FIND } scan_mode;
static struct {
    uint32_t reports, legacy, ext, scan_rsp, trunc, peers_ext;
    uint32_t beacon[BEACON_SETS], beacon_rsp[BEACON_SETS];
    uint32_t naddr;
    ble_addr_t addr[128];
    uint32_t t0;
} sc;
static int scan_gap_event(struct ble_gap_event *event, void *arg);

static bool name_in(const uint8_t *data, uint8_t len, const char *prefix, char *out, int outlen)
{
    struct ble_hs_adv_fields f;
    if (ble_hs_adv_parse_fields(&f, data, len) != 0 || !f.name || f.name_len == 0) return false;
    int n = f.name_len < outlen - 1 ? f.name_len : outlen - 1;
    memcpy(out, f.name, n);
    out[n] = 0;
    return strncmp(out, prefix, strlen(prefix)) == 0;
}

static int scan_start(int mode)
{
    ble_gap_disc_cancel();
    struct ble_gap_ext_disc_params u = {0};
    u.itvl = BLE_GAP_SCAN_ITVL_MS(100);
    u.window = BLE_GAP_SCAN_WIN_MS(100);
    u.passive = mode != SCAN_ACTIVE;
    if (mode == SCAN_FIND) { u.itvl = BLE_GAP_SCAN_ITVL_MS(60); u.window = BLE_GAP_SCAN_WIN_MS(30); }
    scan_mode = mode;
    int rc = ble_gap_ext_disc(own_addr_type, 0, 0, 0, 0, 0, &u, NULL, scan_gap_event, NULL);
    if (rc) { c_gap_err++; printf("SOAK err op=scan rc=%d\n", rc); }
    return rc;
}

static void scan_print(void)
{
    uint32_t dt = now_ms() - sc.t0;
    printf("SOAK scan mode=%s ms=%" PRIu32 " reports=%" PRIu32 " legacy=%" PRIu32 " ext=%" PRIu32 " rsp=%" PRIu32
           " trunc=%" PRIu32 " uniq=%" PRIu32 " b0=%" PRIu32 " b1=%" PRIu32 " r0=%" PRIu32 " r1=%" PRIu32 "\n",
           scan_mode == SCAN_ACTIVE ? "active" : "passive", dt, sc.reports, sc.legacy, sc.ext, sc.scan_rsp, sc.trunc,
           sc.naddr, sc.beacon[0], sc.beacon[1], sc.beacon_rsp[0], sc.beacon_rsp[1]);
}

/* Beacon k's static random address ends 0xc0|(BEACON_BASE+k), shared prefix with the peer's
 * public address; any C3B advertiser's address is learnt from its name. */
static ble_addr_t beacon_addr[BEACON_SETS];
static bool beacon_known[BEACON_SETS];

static struct {
    bool want, active;
    uint16_t h;
    uint32_t itvl_us, reports, complete, trunc, failed, bad, missed, lost, est, est_fail, seqjump;
    uint32_t seq, find_t0, lost_t0, max_gap_us, resync_ms_max;
    uint64_t resync_ms_sum;
    int64_t last_us;
    uint16_t acc_len;
    uint8_t acc[PA_LEN + 16];
    bool create_pending;
} sy;

static void sync_print(void)
{
    printf("SOAK sync est=%" PRIu32 " est_fail=%" PRIu32 " lost=%" PRIu32 " reports=%" PRIu32 " complete=%" PRIu32
           " trunc=%" PRIu32 " rxfail=%" PRIu32 " bad=%" PRIu32 " missed=%" PRIu32 " seqjump=%" PRIu32
           " max_gap_us=%" PRIu32 " resync_ms_max=%" PRIu32 " resync_ms_sum=%" PRIu64 " itvl_us=%" PRIu32 "\n",
           sy.est, sy.est_fail, sy.lost, sy.reports, sy.complete, sy.trunc, sy.failed, sy.bad, sy.missed, sy.seqjump,
           sy.max_gap_us, sy.resync_ms_max, sy.resync_ms_sum, sy.itvl_us);
}

static void sync_report(const uint8_t *d, uint8_t len, uint8_t status)
{
    sy.reports++;
    if (status == BLE_HCI_PERIODIC_DATA_STATUS_TRUNCATED) { sy.trunc++; sy.acc_len = 0; return; }
#ifdef BLE_HCI_PERIODIC_DATA_STATUS_RX_FAILED
    if (status == BLE_HCI_PERIODIC_DATA_STATUS_RX_FAILED) { sy.failed++; sy.acc_len = 0; return; }
#endif
    if (sy.acc_len + len <= sizeof(sy.acc)) memcpy(sy.acc + sy.acc_len, d, len);
    sy.acc_len += len;
    if (status == BLE_HCI_PERIODIC_DATA_STATUS_INCOMPLETE) return;
    /* A complete train event. */
    int64_t t = now_us();
    if (sy.last_us && sy.itvl_us) {
        uint32_t gap = (uint32_t)(t - sy.last_us);
        if (gap > sy.max_gap_us) sy.max_gap_us = gap;
        uint32_t ev = (gap + sy.itvl_us / 2) / sy.itvl_us;
        if (ev > 1) sy.missed += ev - 1;
    }
    sy.last_us = t;
    sy.complete++;
    bool ok = sy.acc_len == PA_LEN && memcmp(sy.acc, "C3SP", 4) == 0;
    for (int i = 8; ok && i < PA_LEN; i++) ok = sy.acc[i] == (uint8_t)(i * 7);
    if (!ok) sy.bad++;
    else {
        uint32_t seq;
        memcpy(&seq, sy.acc + 4, 4);
        if (sy.seq && seq > sy.seq + 1) sy.seqjump++;
        sy.seq = seq;
    }
    sy.acc_len = 0;
}

static int scan_gap_event(struct ble_gap_event *event, void *arg)
{
    switch (event->type) {
    case BLE_GAP_EVENT_EXT_DISC: {
        const struct ble_gap_ext_disc_desc *d = &event->ext_disc;
        if (scan_mode == SCAN_ACTIVE || scan_mode == SCAN_PASSIVE) {
            sc.reports++;
            if (d->props & BLE_HCI_ADV_LEGACY_MASK) sc.legacy++; else sc.ext++;
            if (d->props & BLE_HCI_ADV_SCAN_RSP_MASK) sc.scan_rsp++;
            if (d->data_status == BLE_GAP_EXT_ADV_DATA_STATUS_TRUNCATED) sc.trunc++;
            bool seen = false;
            for (uint32_t i = 0; i < sc.naddr && !seen; i++) seen = ble_addr_cmp(&sc.addr[i], &d->addr) == 0;
            if (!seen && sc.naddr < 128) sc.addr[sc.naddr++] = d->addr;
            for (int k = 0; k < BEACON_SETS; k++) {
                if (beacon_known[k] && ble_addr_cmp(&beacon_addr[k], &d->addr) == 0) {
                    if (d->props & BLE_HCI_ADV_SCAN_RSP_MASK) sc.beacon_rsp[k]++; else sc.beacon[k]++;
                    return 0;
                }
            }
            char nm[24];
            if (name_in(d->data, d->length_data, "C3B-", nm, sizeof(nm))) {
                int k = nm[strlen(nm) - 1] - '0';
                if (k >= 0 && k < BEACON_SETS && !beacon_known[k]) {
                    beacon_addr[k] = d->addr;
                    beacon_known[k] = true;
                    sc.beacon[k]++;
                    printf("SOAK beacon_seen k=%d rssi=%d\n", k, d->rssi);
                }
            }
        } else if (scan_mode == SCAN_SYNC && sy.want && !sy.active && !sy.create_pending && d->sid == PA_SID &&
                   d->periodic_adv_itvl) {
            char nm[24];
            /* The ADV_EXT_IND/AUX_ADV_IND report carries the name. */
            if (!name_in(d->data, d->length_data, "C3S-", nm, sizeof(nm)) || strncmp(nm, base_name, strlen(base_name)) == 0)
                return 0;
            struct ble_gap_periodic_sync_params p = {0};
            p.skip = 0;
            p.sync_timeout = 200;  /* 2 s */
            int rc = ble_gap_periodic_adv_sync_create(&d->addr, d->sid, &p, scan_gap_event, NULL);
            if (rc == 0) sy.create_pending = true;
            else { sy.est_fail++; c_gap_err++; }
        }
        return 0;
    }
    case BLE_GAP_EVENT_PERIODIC_SYNC:
        sy.create_pending = false;
        if (event->periodic_sync.status == 0) {
            sy.active = true;
            sy.est++;
            sy.h = event->periodic_sync.sync_handle;
            sy.itvl_us = event->periodic_sync.per_adv_ival * 1250;
            sy.last_us = 0;
            sy.acc_len = 0;
            if (sy.lost_t0) {
                uint32_t dt = now_ms() - sy.lost_t0;
                sy.resync_ms_sum += dt;
                if (dt > sy.resync_ms_max) sy.resync_ms_max = dt;
                sy.lost_t0 = 0;
            }
            printf("SOAK sync_est h=%u itvl_us=%" PRIu32 " phy=%u\n", sy.h, sy.itvl_us, event->periodic_sync.adv_phy);
            ble_gap_disc_cancel();
            scan_mode = SCAN_OFF;
        } else {
            sy.est_fail++;
            printf("SOAK sync_est_fail status=%d\n", event->periodic_sync.status);
        }
        return 0;
    case BLE_GAP_EVENT_PERIODIC_REPORT:
        sync_report(event->periodic_report.data, event->periodic_report.data_length, event->periodic_report.data_status);
        return 0;
    case BLE_GAP_EVENT_PERIODIC_SYNC_LOST:
        sy.active = false;
        sy.create_pending = false;
        if (sy.want) {
            sy.lost++;
            sy.lost_t0 = now_ms();
            printf("SOAK sync_lost reason=%d up_ms=%" PRIu32 "\n", event->periodic_sync_lost.reason, now_ms());
            scan_start(SCAN_SYNC);
        }
        return 0;
    case BLE_GAP_EVENT_DISC_COMPLETE:
        return 0;
    default:
        return 0;
    }
}

/* ---- central ---------------------------------------------------------------------------- */
struct link {
    bool used, up, central;
    uint16_t h, data, ctrl, ind, tok, svc_end, svc_start;
    uint64_t ntf_bytes;
    uint32_t ntf_pkts, ntf_gaps, ntf_bad, ntf_next, ind_rx;
    bool ntf_end;
    int disc_reason;
};
static struct link links[MAX_LINKS];

static struct link *link_find(uint16_t h)
{
    for (int i = 0; i < MAX_LINKS; i++)
        if (links[i].used && links[i].h == h) return &links[i];
    return NULL;
}

static void conn_event_common(struct ble_gap_event *event, bool central)
{
    struct ble_gap_conn_desc desc;
    switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (event->connect.status == 0) {
            c_conn++;
            ble_gap_conn_find(event->connect.conn_handle, &desc);
            printf("SOAK conn h=%u role=%s itvl=%u peer=%02x%02x\n", event->connect.conn_handle,
                   central ? "central" : "periph", desc.conn_itvl, desc.peer_id_addr.val[1], desc.peer_id_addr.val[0]);
            if (!central) {
                srv_find(event->connect.conn_handle, true);
                ble_gap_set_data_len(event->connect.conn_handle, 251, 2120);
            }
        } else {
            c_conn_fail++;
            printf("SOAK conn_fail status=%d role=%s\n", event->connect.status, central ? "central" : "periph");
        }
        break;
    case BLE_GAP_EVENT_DISCONNECT: {
        c_disc++;
        uint16_t h = event->disconnect.conn.conn_handle;
        printf("SOAK disc h=%u reason=0x%x role=%s up_ms=%" PRIu32 "\n", h, event->disconnect.reason,
               central ? "central" : "periph", now_ms());
        struct srv_link *s = srv_find(h, false);
        if (s) s->used = false;
        if (ind_wait_h == h) { ind_status = BLE_HS_ENOTCONN; xSemaphoreGive(ind_sem); }
        break;
    }
    case BLE_GAP_EVENT_MTU:
        c_mtu_evt++;
        break;
    case BLE_GAP_EVENT_NOTIFY_TX:
        if (event->notify_tx.indication && event->notify_tx.conn_handle == ind_wait_h &&
            event->notify_tx.status != 0) {
            ind_status = event->notify_tx.status;
            xSemaphoreGive(ind_sem);
        }
        break;
    case BLE_GAP_EVENT_SUBSCRIBE:
        break;
    default:
        break;
    }
}

static int adv_gap_event(struct ble_gap_event *event, void *arg)
{
    uint8_t inst = (uint8_t)(uintptr_t)arg;
    if (event->type == BLE_GAP_EVENT_ADV_COMPLETE) {
        /* A connection ended the set (or it was stopped): re-advertise while enabled. */
        if (inst < ADV_SETS && adv_on[inst]) adv_restart(inst);
        return 0;
    }
    conn_event_common(event, false);
    if (event->type == BLE_GAP_EVENT_DISCONNECT) {
        for (int i = 0; i < ADV_SETS; i++)
            if (adv_on[i] && !ble_gap_ext_adv_active(i)) adv_restart(i);
    }
    return 0;
}

static int central_gap_event(struct ble_gap_event *event, void *arg)
{
    conn_event_common(event, true);
    struct link *l;
    switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (event->connect.status == 0) {
            for (int i = 0; i < MAX_LINKS; i++)
                if (!links[i].used) {
                    memset(&links[i], 0, sizeof(links[i]));
                    links[i].used = links[i].up = links[i].central = true;
                    links[i].h = event->connect.conn_handle;
                    break;
                }
        }
        ev_status = event->connect.status;
        xSemaphoreGive(ev_sem);
        break;
    case BLE_GAP_EVENT_DISCONNECT:
        if ((l = link_find(event->disconnect.conn.conn_handle)) != NULL) {
            l->up = false;
            l->disc_reason = event->disconnect.reason;
        }
        ev_status = BLE_HS_ENOTCONN;
        xSemaphoreGive(ev_sem);
        break;
    case BLE_GAP_EVENT_NOTIFY_RX:
        if ((l = link_find(event->notify_rx.conn_handle)) != NULL) {
            if (event->notify_rx.indication) { l->ind_rx++; break; }
            uint8_t buf[256];
            uint16_t len = 0;
            ble_hs_mbuf_to_flat(event->notify_rx.om, buf, sizeof(buf), &len);
            uint32_t seq;
            if (len == 4) { memcpy(&seq, buf, 4); if (seq == 0xffffffffu) { l->ntf_end = true; break; } }
            l->ntf_pkts++;
            l->ntf_bytes += len;
            if (!check_pattern(buf, len, &seq)) l->ntf_bad++;
            else {
                if (l->ntf_next && seq != l->ntf_next) l->ntf_gaps += seq > l->ntf_next ? seq - l->ntf_next : 1;
                l->ntf_next = seq + 1;
            }
        }
        break;
    case BLE_GAP_EVENT_DISC_COMPLETE:
        break;
    default:
        break;
    }
    return 0;
}

static int count_links(void)
{
    int n = 0;
    for (int i = 0; i < MAX_LINKS; i++) n += (links[i].used && links[i].up) + srv[i].used;
    return n;
}

/* Find NAME by scanning (up to ms). */
static ble_addr_t find_addr;
static char find_name[24];
static volatile bool find_done;
static int find_gap_event(struct ble_gap_event *event, void *arg)
{
    if (event->type == BLE_GAP_EVENT_EXT_DISC && !find_done) {
        const struct ble_gap_ext_disc_desc *d = &event->ext_disc;
        char nm[24];
        if ((d->props & BLE_HCI_ADV_CONN_MASK) && name_in(d->data, d->length_data, find_name, nm, sizeof(nm)) &&
            strcmp(nm, find_name) == 0) {
            find_addr = d->addr;
            find_done = true;
            xSemaphoreGive(ev_sem);
        }
    }
    return 0;
}

static int find(const char *name, uint32_t ms)
{
    ble_gap_disc_cancel();
    scan_mode = SCAN_OFF;
    strlcpy(find_name, name, sizeof(find_name));
    find_done = false;
    xSemaphoreTake(ev_sem, 0);
    struct ble_gap_ext_disc_params u = {.itvl = BLE_GAP_SCAN_ITVL_MS(40), .window = BLE_GAP_SCAN_WIN_MS(40), .passive = 1};
    int rc = ble_gap_ext_disc(own_addr_type, ms / 10, 0, 0, 0, 0, &u, NULL, find_gap_event, NULL);
    if (rc) return rc;
    bool ok = xSemaphoreTake(ev_sem, pdMS_TO_TICKS(ms + 200)) == pdTRUE && find_done;
    ble_gap_disc_cancel();
    return ok ? 0 : BLE_HS_ETIMEOUT;
}

static int connect_to(const ble_addr_t *a, uint16_t itvl, uint16_t *h)
{
    struct ble_gap_conn_params p = {
        .scan_itvl = 0x10, .scan_window = 0x10, .itvl_min = itvl, .itvl_max = itvl, .latency = 0,
        .supervision_timeout = 400, .min_ce_len = 0, .max_ce_len = 0,
    };
    xSemaphoreTake(ev_sem, 0);
    int rc = ble_gap_connect(own_addr_type, a, 5000, &p, central_gap_event, NULL);
    if (rc) return rc;
    if (xSemaphoreTake(ev_sem, pdMS_TO_TICKS(6000)) != pdTRUE) { ble_gap_conn_cancel(); return BLE_HS_ETIMEOUT; }
    if (ev_status != 0) return ev_status;
    for (int i = 0; i < MAX_LINKS; i++)
        if (links[i].used && links[i].up) {
            struct ble_gap_conn_desc d;
            if (ble_gap_conn_find(links[i].h, &d) == 0 && ble_addr_cmp(&d.peer_id_addr, a) == 0) { *h = links[i].h; return 0; }
        }
    return BLE_HS_EUNKNOWN;
}

/* Synchronous GATT helpers: one procedure at a time per command task. */
static volatile int g_status;
static volatile uint16_t g_val;
static struct link *g_link;
static int on_mtu(uint16_t h, const struct ble_gatt_error *e, uint16_t mtu, void *arg)
{
    g_status = e->status; g_val = mtu; xSemaphoreGive(ev_sem); return 0;
}
static int on_svc(uint16_t h, const struct ble_gatt_error *e, const struct ble_gatt_svc *s, void *arg)
{
    if (e->status == 0) { g_link->svc_start = s->start_handle; g_link->svc_end = s->end_handle; return 0; }
    g_status = e->status == BLE_HS_EDONE ? 0 : e->status; xSemaphoreGive(ev_sem); return 0;
}
static int on_chr(uint16_t h, const struct ble_gatt_error *e, const struct ble_gatt_chr *c, void *arg)
{
    if (e->status == 0) {
        if (ble_uuid_cmp(&c->uuid.u, &data_uuid.u) == 0) g_link->data = c->val_handle;
        else if (ble_uuid_cmp(&c->uuid.u, &ctrl_uuid.u) == 0) g_link->ctrl = c->val_handle;
        else if (ble_uuid_cmp(&c->uuid.u, &ind_uuid.u) == 0) g_link->ind = c->val_handle;
        else if (ble_uuid_cmp(&c->uuid.u, &tok_uuid.u) == 0) g_link->tok = c->val_handle;
        return 0;
    }
    g_status = e->status == BLE_HS_EDONE ? 0 : e->status; xSemaphoreGive(ev_sem); return 0;
}
static int on_rw(uint16_t h, const struct ble_gatt_error *e, struct ble_gatt_attr *a, void *arg)
{
    g_status = e->status;
    if (e->status == 0 && a && a->om) {
        uint8_t b[256]; uint16_t len = 0; uint32_t seq;
        ble_hs_mbuf_to_flat(a->om, b, sizeof(b), &len);
        if (len >= 8 && !check_pattern(b, len, &seq)) g_status = 0x7fff;  /* corrupt read */
    }
    xSemaphoreGive(ev_sem);
    return 0;
}

static int wait_g(uint32_t ms)
{
    if (xSemaphoreTake(ev_sem, pdMS_TO_TICKS(ms)) != pdTRUE) return BLE_HS_ETIMEOUT;
    return g_status;
}

static int gatt_err(const char *op, uint16_t h, int rc)
{
    if (rc) printf("SOAK gatt_err op=%s h=%u rc=%d\n", op, h, rc);
    return rc;
}

static int setup_link(struct link *l, bool fast)
{
    int rc;
    g_link = l;
    xSemaphoreTake(ev_sem, 0);
    if ((rc = ble_gattc_exchange_mtu(l->h, on_mtu, NULL)) == 0) rc = wait_g(5000);
    if (gatt_err("mtu", l->h, rc)) return rc;
    if (fast) {
        ble_gap_set_data_len(l->h, 251, 2120);
        ble_gap_set_prefered_le_phy(l->h, BLE_GAP_LE_PHY_2M_MASK, BLE_GAP_LE_PHY_2M_MASK, 0);
    }
    xSemaphoreTake(ev_sem, 0);
    if ((rc = ble_gattc_disc_svc_by_uuid(l->h, &svc_uuid.u, on_svc, NULL)) == 0) rc = wait_g(5000);
    if (gatt_err("disc_svc", l->h, rc)) return rc;
    if (!l->svc_start) return gatt_err("disc_svc", l->h, BLE_HS_ENOENT);
    xSemaphoreTake(ev_sem, 0);
    if ((rc = ble_gattc_disc_all_chrs(l->h, l->svc_start, l->svc_end, on_chr, NULL)) == 0) rc = wait_g(5000);
    if (gatt_err("disc_chr", l->h, rc)) return rc;
    if (!l->data || !l->ctrl || !l->ind || !l->tok) return gatt_err("disc_chr", l->h, BLE_HS_ENOENT);
    return 0;
}

static int write_rsp(struct link *l, uint16_t attr, const void *v, int len, uint32_t ms)
{
    /* After a write-without-response stream the host's buffers can be exhausted for a while:
     * retry ENOMEM (counted) instead of failing the procedure. */
    int rc;
    for (int tries = 0;; tries++) {
        xSemaphoreTake(ev_sem, 0);
        rc = ble_gattc_write_flat(l->h, attr, v, len, on_rw, NULL);
        if ((rc != BLE_HS_ENOMEM && rc != BLE_HS_ENOMEM_EVT) || tries >= 500 || !l->up) break;
        c_wr_enomem++;
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    return rc ? rc : wait_g(ms);
}

static int read_attr(struct link *l, uint16_t attr, uint32_t ms)
{
    xSemaphoreTake(ev_sem, 0);
    int rc = ble_gattc_read(l->h, attr, on_rw, NULL);
    return rc ? rc : wait_g(ms);
}

static void disconnect_link(struct link *l)
{
    if (l->up) {
        xSemaphoreTake(ev_sem, 0);
        if (ble_gap_terminate(l->h, BLE_ERR_REM_USER_CONN_TERM) == 0)
            for (int i = 0; i < 30 && l->up; i++) xSemaphoreTake(ev_sem, pdMS_TO_TICKS(100));
    }
    l->used = false;
}

/* tput: one connection, phases until secs elapse or the link drops (then reconnect). */
static void cmd_tput(const char *name, uint32_t secs)
{
    static uint8_t buf[256];
    static uint32_t lat[NLAT];
    uint32_t end = now_ms() + secs * 1000, round = 0;
    while (!stop_req && now_ms() < end) {
        uint16_t h;
        int rc = find(name, 10000);
        if (rc == 0) rc = connect_to(&find_addr, 12, &h);
        if (rc) { printf("SOAK tput_conn_fail rc=%d\n", rc); vTaskDelay(pdMS_TO_TICKS(1000)); continue; }
        struct link *l = link_find(h);
        uint32_t t_conn = now_ms();
        if (!l || setup_link(l, true) != 0) { if (l) disconnect_link(l); continue; }
        /* subscribe: CCCD = value handle + 1 (NimBLE server layout) */
        uint16_t cccd = 0x0001;
        write_rsp(l, l->data + 1, &cccd, 2, 5000);
        cccd = 0x0002;
        write_rsp(l, l->ind + 1, &cccd, 2, 5000);
        int mtu = ble_att_mtu(h);
        printf("SOAK tput_up h=%u mtu=%d setup_ms=%" PRIu32 "\n", h, mtu, now_ms() - t_conn);
        while (!stop_req && l->up && now_ms() < end) {
            round++;
            /* 1: client -> server write-without-response stream, 5 s */
            uint8_t c = 'W';
            if (gatt_err("ctrl", h, write_rsp(l, l->ctrl, &c, 1, 5000))) break;
            int n = mtu - 3 > 244 ? 244 : mtu - 3;
            uint32_t seq = 1, enomem = 0, fail = 0;
            int64_t t0 = now_us(), tend = t0 + 5000000;
            while (l->up && now_us() < tend) {
                fill_pattern(buf, n, seq);
                rc = ble_gattc_write_no_rsp_flat(h, l->data, buf, n);
                if (rc == 0) seq++;
                else if (rc == BLE_HS_ENOMEM || rc == BLE_HS_ENOMEM_EVT) { enomem++; vTaskDelay(1); }
                else { fail++; vTaskDelay(2); }
            }
            int64_t dt = now_us() - t0;
            c = 'w';
            int wrc = write_rsp(l, l->ctrl, &c, 1, 10000);  /* ATT is sequential: arrives after the stream */
            printf("SOAK tput dir=c2s h=%u round=%" PRIu32 " pkts=%" PRIu32 " bytes=%" PRIu32 " us=%" PRId64
                   " kbps=%" PRIu32 " enomem=%" PRIu32 " fail=%" PRIu32 " end_rc=%d\n",
                   h, round, seq - 1, (seq - 1) * n, dt, (uint32_t)((uint64_t)(seq - 1) * n * 8000 / (dt ? dt : 1)),
                   enomem, fail, wrc);
            if (!l->up) break;
            /* 2: server -> client notify stream, 5 s */
            uint8_t cmd[5] = {'N'};
            uint32_t ms = 5000;
            memcpy(cmd + 1, &ms, 4);
            l->ntf_bytes = 0; l->ntf_pkts = l->ntf_gaps = l->ntf_bad = l->ntf_next = 0; l->ntf_end = false;
            t0 = now_us();
            if (gatt_err("ctrl", h, write_rsp(l, l->ctrl, cmd, 5, 5000))) break;
            while (l->up && !l->ntf_end && now_us() < t0 + 12000000) vTaskDelay(pdMS_TO_TICKS(10));
            dt = now_us() - t0;
            printf("SOAK tput dir=s2c h=%u round=%" PRIu32 " pkts=%" PRIu32 " bytes=%" PRIu64 " us=%" PRId64
                   " kbps=%" PRIu32 " gaps=%" PRIu32 " bad=%" PRIu32 " end=%d\n",
                   h, round, l->ntf_pkts, l->ntf_bytes, dt, (uint32_t)(l->ntf_bytes * 8000 / (dt ? dt : 1)), l->ntf_gaps,
                   l->ntf_bad, l->ntf_end);
            if (!l->up) break;
            /* 3: 50 indications (latency measured by the server) */
            cmd[0] = 'I';
            uint32_t ni = 50;
            memcpy(cmd + 1, &ni, 4);
            l->ind_rx = 0;
            if (gatt_err("ctrl", h, write_rsp(l, l->ctrl, cmd, 5, 5000))) break;
            t0 = now_us();
            while (l->up && l->ind_rx < ni && now_us() < t0 + 30000000) vTaskDelay(pdMS_TO_TICKS(10));
            printf("SOAK ind_rx h=%u n=%" PRIu32 " of=%" PRIu32 " us=%" PRId64 "\n", h, l->ind_rx, ni, now_us() - t0);
            /* 4: 50 reads, 5: 50 writes with response */
            int nl = 0; fail = 0;
            for (int i = 0; i < 50 && l->up; i++) {
                int64_t s = now_us();
                if (read_attr(l, l->tok, 5000) == 0) { if (nl < NLAT) lat[nl++] = (uint32_t)(now_us() - s); }
                else fail++;
            }
            print_lat("read", h, lat, nl, fail);
            nl = 0; fail = 0;
            for (int i = 0; i < 50 && l->up; i++) {
                fill_pattern(buf, 20, 0xffffffffu);
                int64_t s = now_us();
                if (write_rsp(l, l->data, buf, 20, 5000) == 0) { if (nl < NLAT) lat[nl++] = (uint32_t)(now_us() - s); }
                else fail++;
            }
            print_lat("write", h, lat, nl, fail);
        }
        if (!l->up) printf("SOAK tput_drop h=%u reason=0x%x\n", h, l->disc_reason);
        disconnect_link(l);
    }
    printf("SOAK done cmd=tput rounds=%" PRIu32 "\n", round);
}

static void cmd_cycles(const char *name, uint32_t n)
{
    uint32_t ok = 0, fail = 0;
    for (uint32_t i = 1; i <= n && !stop_req; i++) {
        uint32_t t0 = now_ms();
        uint16_t h = 0;
        int rc = find(name, 10000);
        uint32_t t_found = now_ms();
        const char *stage = "find";
        if (rc == 0) { stage = "connect"; rc = connect_to(&find_addr, 24, &h); }
        uint32_t t_conn = now_ms();
        struct link *l = rc == 0 ? link_find(h) : NULL;
        if (rc == 0 && !l) rc = BLE_HS_EUNKNOWN;
        if (rc == 0) { stage = "setup"; rc = setup_link(l, false); }
        uint32_t t_setup = now_ms();
        if (rc == 0) { stage = "read"; rc = read_attr(l, l->tok, 5000); }
        uint32_t t_read = now_ms();
        int reason = 0;
        if (l) {
            bool was_up = l->up;
            disconnect_link(l);
            reason = was_up ? 0 : l->disc_reason;
        }
        if (rc == 0) ok++; else fail++;
        printf("SOAK cyc i=%" PRIu32 " rc=%d stage=%s find_ms=%" PRIu32 " conn_ms=%" PRIu32 " setup_ms=%" PRIu32
               " read_ms=%" PRIu32 " reason=0x%x\n",
               i, rc, rc ? stage : "ok", t_found - t0, t_conn - t_found, t_setup - t_conn, t_read - t_setup, reason);
        vTaskDelay(pdMS_TO_TICKS(rc ? 1000 : 100));
    }
    printf("SOAK done cmd=cycles ok=%" PRIu32 " fail=%" PRIu32 "\n", ok, fail);
}

static void cmd_multi(uint32_t secs, char **names, int nn)
{
    static uint32_t lat[NLAT];
    uint32_t session = 0;
    while (!stop_req) {
        session++;
        struct link *ls[MAX_LINKS] = {0};
        int up = 0;
        for (int k = 0; k < nn && k < MAX_LINKS; k++) {
            uint16_t h;
            for (int attempt = 0; attempt < 3 && !ls[k]; attempt++) {
                int rc = find(names[k], 10000);
                if (rc == 0) rc = connect_to(&find_addr, 24 + 4 * k, &h);
                if (rc == 0 && (ls[k] = link_find(h)) != NULL && (rc = setup_link(ls[k], false)) == 0) { up++; break; }
                printf("SOAK multi_conn_fail s=%" PRIu32 " name=%s attempt=%d rc=%d\n", session, names[k], attempt, rc);
                if (ls[k]) { disconnect_link(ls[k]); ls[k] = NULL; }
                vTaskDelay(pdMS_TO_TICKS(500));
            }
        }
        int nl = 0, fail = 0, drops = 0;
        uint32_t end = now_ms() + secs * 1000;
        while (!stop_req && now_ms() < end) {
            bool any = false;
            for (int k = 0; k < nn; k++) {
                if (!ls[k] || !ls[k]->used) continue;
                if (!ls[k]->up) { drops++; printf("SOAK multi_drop s=%" PRIu32 " name=%s reason=0x%x\n", session, names[k], ls[k]->disc_reason); ls[k]->used = false; ls[k] = NULL; continue; }
                any = true;
                int64_t s = now_us();
                if (read_attr(ls[k], ls[k]->tok, 5000) == 0) { if (nl < NLAT) lat[nl++] = (uint32_t)(now_us() - s); else lat[nl++ % NLAT] = (uint32_t)(now_us() - s); }
                else fail++;
                vTaskDelay(pdMS_TO_TICKS(20));
            }
            if (!any) break;
        }
        printf("SOAK multi s=%" PRIu32 " links=%d of=%d drops=%d read_fail=%d\n", session, up, nn, drops, fail);
        print_lat("mread", 0, lat, nl > NLAT ? NLAT : nl, fail);
        for (int k = 0; k < nn; k++) if (ls[k]) disconnect_link(ls[k]);
        vTaskDelay(pdMS_TO_TICKS(500));
    }
    printf("SOAK done cmd=multi sessions=%" PRIu32 "\n", session);
}

/* ---- commands --------------------------------------------------------------------------- */
static volatile bool busy;
static void central_task(void *p)
{
    char line[128];
    for (;;) {
        xQueueReceive(cmd_q, line, portMAX_DELAY);
        char *argv[8];
        int argc = 0;
        for (char *t = strtok(line, " "); t && argc < 8; t = strtok(NULL, " ")) argv[argc++] = t;
        busy = true;
        stop_req = false;
        if (!strcmp(argv[0], "tput") && argc >= 3) cmd_tput(argv[1], strtoul(argv[2], NULL, 0));
        else if (!strcmp(argv[0], "cycles") && argc >= 3) cmd_cycles(argv[1], strtoul(argv[2], NULL, 0));
        else if (!strcmp(argv[0], "multi") && argc >= 3) cmd_multi(strtoul(argv[1], NULL, 0), argv + 2, argc - 2);
        busy = false;
    }
}

static void handle_line(char *line)
{
    char copy[128];
    strlcpy(copy, line, sizeof(copy));
    char *argv[8];
    int argc = 0;
    for (char *t = strtok(line, " "); t && argc < 8; t = strtok(NULL, " ")) argv[argc++] = t;
    if (!argc) return;
    if (!synced && strcmp(argv[0], "reboot")) { printf("SOAK err op=not_synced\n"); return; }
    bool on = argc >= 2 && !strcmp(argv[1], "on");
    int num = argc >= 3 ? atoi(argv[2]) : 1;
    if (!strcmp(argv[0], "adv")) {
        for (int i = 0; i < ADV_SETS; i++) {
            bool want = on && i < num;
            if (want && !adv_on[i]) { adv_on[i] = true; adv_restart(i); }
            else if (!want && adv_on[i]) { adv_on[i] = false; ble_gap_ext_adv_stop(i); ble_gap_ext_adv_remove(i); }
        }
        printf("SOAK ok cmd=adv on=%d n=%d\n", on, num);
    } else if (!strcmp(argv[0], "beacon")) {
        for (int i = 0; i < BEACON_SETS; i++) {
            bool want = on && i < num;
            if (want && !beacon_on[i]) {
                char nm[20];
                snprintf(nm, sizeof(nm), "C3B-%s-%d", base_name + 4, i);
                int rc = legacy_set(BEACON_BASE + i, false, 30, nm);
                beacon_on[i] = rc == 0;
                if (rc) printf("SOAK err op=beacon k=%d rc=%d\n", i, rc);
            } else if (!want && beacon_on[i]) {
                beacon_on[i] = false;
                ble_gap_ext_adv_stop(BEACON_BASE + i);
                ble_gap_ext_adv_remove(BEACON_BASE + i);
            }
        }
        printf("SOAK ok cmd=beacon on=%d n=%d\n", on, num);
    } else if (!strcmp(argv[0], "pa")) {
        if (on && !pa_on) pa_start(argc >= 3 ? atoi(argv[2]) : 100);
        else if (!on && pa_on) {
            /* Remove the set too: its 300-byte periodic data otherwise keeps the controller's
             * advertising data memory (later sets then fail with 0x07, Memory Capacity Exceeded). */
            ble_gap_periodic_adv_stop(PA_INSTANCE);
            ble_gap_ext_adv_stop(PA_INSTANCE);
            ble_gap_ext_adv_remove(PA_INSTANCE);
            pa_on = false;
        }
        printf("SOAK ok cmd=pa on=%d\n", pa_on);
    } else if (!strcmp(argv[0], "sync")) {
        if (on) {
            memset(&sy, 0, sizeof(sy));
            sy.want = true;
            scan_start(SCAN_SYNC);
        } else {
            sync_print();
            sy.want = false;
            if (sy.active) ble_gap_periodic_adv_sync_terminate(sy.h);
            sy.active = false;
            if (scan_mode == SCAN_SYNC) { ble_gap_disc_cancel(); scan_mode = SCAN_OFF; }
            ble_gap_periodic_adv_sync_create_cancel();
        }
        printf("SOAK ok cmd=sync on=%d\n", on);
    } else if (!strcmp(argv[0], "scan")) {
        if (scan_mode == SCAN_ACTIVE || scan_mode == SCAN_PASSIVE) { scan_print(); ble_gap_disc_cancel(); scan_mode = SCAN_OFF; }
        if (argc >= 2 && strcmp(argv[1], "off")) {
            memset(&sc, 0, sizeof(sc));
            memset(beacon_known, 0, sizeof(beacon_known));
            sc.t0 = now_ms();
            scan_start(!strcmp(argv[1], "active") ? SCAN_ACTIVE : SCAN_PASSIVE);
        }
        printf("SOAK ok cmd=scan\n");
    } else if (!strcmp(argv[0], "reboot")) {
        printf("SOAK ok cmd=reboot\n");
        fflush(stdout);
        vTaskDelay(pdMS_TO_TICKS(50));
        esp_restart();
    } else if (!strcmp(argv[0], "stop")) {
        stop_req = true;
        printf("SOAK ok cmd=stop\n");
    } else if (!strcmp(argv[0], "stat")) {
        print_stat();
        if (scan_mode == SCAN_ACTIVE || scan_mode == SCAN_PASSIVE) scan_print();
        if (sy.want) sync_print();
    } else if (!strcmp(argv[0], "tput") || !strcmp(argv[0], "cycles") || !strcmp(argv[0], "multi")) {
        if (busy) { printf("SOAK err op=busy\n"); return; }
        xQueueSend(cmd_q, copy, 0);
        printf("SOAK ok cmd=%s\n", argv[0]);
    } else {
        printf("SOAK err op=unknown\n");
    }
}

static void console_task(void *p)
{
    char line[128];
    int n = 0;
    for (;;) {
        uint8_t c;
        if (usb_serial_jtag_read_bytes(&c, 1, portMAX_DELAY) != 1) continue;
        if (c == '\r' || c == '\n') {
            line[n] = 0;
            if (n) handle_line(line);
            n = 0;
        } else if (n < (int)sizeof(line) - 1) {
            line[n++] = (char)c;
        }
    }
}

static void stat_task(void *p)
{
    for (int tick = 0;; tick++) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        if (tick % 10 == 9) {
            print_stat();
            if (scan_mode == SCAN_ACTIVE || scan_mode == SCAN_PASSIVE) scan_print();
            if (sy.want) sync_print();
        }
    }
}

static void on_reset(int reason)
{
    c_host_reset++;
    synced = false;
    printf("SOAK host_reset reason=%d\n", reason);
}

static void on_sync(void)
{
    ble_hs_util_ensure_addr(0);
    ble_hs_id_infer_auto(0, &own_addr_type);
    uint8_t a[6];
    ble_hs_id_copy_addr(BLE_ADDR_PUBLIC, a, NULL);
    snprintf(base_name, sizeof(base_name), "C3S-%02X%02X", a[1], a[0]);
    synced = true;
    printf("SOAK ready name=%s addr=%02x:%02x:%02x:%02x:%02x:%02x\n", base_name, a[5], a[4], a[3], a[2], a[1], a[0]);
}

static void host_task(void *p)
{
    nimble_port_run();
    nimble_port_freertos_deinit();
}

void app_main(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }
    usb_serial_jtag_driver_config_t usj = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&usj);
    usb_serial_jtag_vfs_use_driver();
    setvbuf(stdout, NULL, _IOLBF, 0);
    printf("SOAK boot reset_reason=%d\n", (int)esp_reset_reason());
    ev_sem = xSemaphoreCreateBinary();
    ind_sem = xSemaphoreCreateBinary();
    cmd_q = xQueueCreate(2, 128);
    srv_q = xQueueCreate(4, sizeof(struct srv_job));
    tok_val = esp_random();
    if (nimble_port_init() != ESP_OK) { printf("SOAK err op=nimble_init\n"); return; }
    ble_hs_cfg.reset_cb = on_reset;
    ble_hs_cfg.sync_cb = on_sync;
    ble_svc_gap_init();
    ble_svc_gatt_init();
    if (ble_gatts_count_cfg(gatt_svcs) || ble_gatts_add_svcs(gatt_svcs)) printf("SOAK err op=gatts\n");
    ble_svc_gap_device_name_set("C3S");
    xTaskCreate(srv_task, "srv", 4096, NULL, 5, NULL);
    xTaskCreate(central_task, "central", 6144, NULL, 5, NULL);
    xTaskCreate(console_task, "console", 4096, NULL, 6, NULL);
    xTaskCreate(stat_task, "stat", 3072, NULL, 4, NULL);
    nimble_port_freertos_init(host_task);
}
