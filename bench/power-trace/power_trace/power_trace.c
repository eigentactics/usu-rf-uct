/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* power_trace: software proxies for ESP32-C3 radio energy.
 *
 * Linker --wrap hooks (see CMakeLists.txt) time the radio's power transitions without touching
 * any reconstructed body: each wrapper records an event, calls __real_<name>, and accumulates
 * the time spent. The wrappers and their data live in IRAM/DRAM because several wrapped bodies
 * run from IRAM (.wifislprxiram and friends) and may run with the flash cache disabled.
 *
 * Per report window it accumulates:
 *   rf_on        time between the first esp_phy_enable and the last esp_phy_disable (RF powered)
 *   phy_en       time inside esp_phy_enable (clock enable + PHY wake-up or first calibration)
 *   wake         time inside phy_wakeup_init (PHY wake-up after modem sleep), and count
 *   close        count of phy_close_rf
 *   cal          time inside register_chipv7_phy, count by mode (0 partial, 1 none, 2 full)
 *   ls           time inside esp_light_sleep_start (chip light sleep, entry to exit), and count
 *   pm_*         counts of libpp power-save events (ours image only; 0 in retail, see README)
 *   tx*          per-frame TX accounting: attempts, frames, bytes, estimated airtime, and airtime
 *                by the target TX power in effect (quarter-dBm buckets) and by rate (phase 2)
 *   mpm_*        ESP-WIFI-MESH power-save events and time asleep (C3_POWER_TRACE_MESH builds)
 * and prints one "PWR" line. model_mJ is the linear energy model: the placeholder nominal-v0
 * (datasheet ballpark, UNCALIBRATED) unless include/power_model.h exists, which
 * bench/power-trace/calibrate.py --header writes from the referee's fitted coefficients.
 *
 * Every event also goes into a 1024-entry ring (t_us, event, arg) that power_trace_dump_events
 * prints as "PWREV" lines, for aligning with oscilloscope captures. */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "esp_attr.h"
#include "esp_phy_init.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "power_trace.h"

enum {
    EV_PHY_EN_IN = 1, EV_PHY_EN_OUT, EV_PHY_DIS_IN, EV_PHY_DIS_OUT, EV_WAKE_IN, EV_WAKE_OUT, EV_CLOSE,
    EV_CAL_IN, EV_CAL_OUT, EV_LS_IN, EV_LS_OUT,
    EV_PM_TBTT, EV_PM_BEACON, EV_PM_NULLFUNC, EV_PM_GO_SLEEP, EV_PM_SLEEP, EV_PM_WAKE_UP, EV_PM_WAKE_DONE,
    EV_TX, EV_TX_GAIN, EV_MPM_SLEEP, EV_MPM_WAKE,
};
static const char *const ev_name[] = {
    "?", "phy_en_in", "phy_en_out", "phy_dis_in", "phy_dis_out", "wake_in", "wake_out", "close",
    "cal_in", "cal_out", "ls_in", "ls_out",
    "pm_tbtt", "pm_beacon", "pm_nullfunc", "pm_go_sleep", "pm_sleep", "pm_wake_up", "pm_wake_done",
    "tx", "tx_gain", "mpm_sleep", "mpm_wake",
};

#define RING 1024
typedef struct { uint32_t t; uint16_t ev; uint16_t arg; } ev_t;
static DRAM_ATTR ev_t s_ring[RING];
static DRAM_ATTR uint32_t s_ring_n;                 /* total events written (wraps the ring) */

typedef struct {
    uint64_t rf_on_us, phy_en_us, wake_us, cal_us, ls_us;
    uint32_t phy_en_n, phy_dis_n, wake_n, close_n, cal_n[3], ls_n;
    uint32_t tbtt, beacon, nullfunc, go_sleep, pm_sleep, wake_up, wake_done;
    /* phase 2: TX (both images) */
    uint64_t tx_air_us;
    uint32_t tx_att, tx_frames, tx_bytes, tx_gain_n;
    /* phase 2: TX results (ours only) */
    uint32_t tx_ok, tx_ackto, tx_err, tx_rtserr, tx_ctsto;
    /* phase 2: ESP-WIFI-MESH power save (C3_POWER_TRACE_MESH) */
    uint64_t mpm_sleep_us;
    uint32_t mpm_sleep_n, mpm_wake_n, mpm_bcn, mpm_tbtt, mpm_txdata, mpm_txnull;
    uint32_t mps_awake, mps_sleep, mps_duty;
} acc_t;
static DRAM_ATTR acc_t s_acc;
static DRAM_ATTR int s_rf_refs;
static DRAM_ATTR int64_t s_rf_since;
static DRAM_ATTR int64_t s_window_start;
static portMUX_TYPE s_mux = portMUX_INITIALIZER_UNLOCKED;

static IRAM_ATTR void ev(uint16_t e, uint16_t arg, int64_t now)
{
    ev_t *slot = &s_ring[s_ring_n % RING];
    slot->t = (uint32_t)now;
    slot->ev = e;
    slot->arg = arg;
    s_ring_n++;
}

#define LOCK()   portENTER_CRITICAL_SAFE(&s_mux)
#define UNLOCK() portEXIT_CRITICAL_SAFE(&s_mux)

/* ---- RF on/off (both images) ---- */
extern void __real_esp_phy_enable(esp_phy_modem_t modem);
extern void __real_esp_phy_disable(esp_phy_modem_t modem);

IRAM_ATTR void __wrap_esp_phy_enable(esp_phy_modem_t modem)
{
    int64_t t0 = esp_timer_get_time();
    LOCK(); ev(EV_PHY_EN_IN, (uint16_t)modem, t0); UNLOCK();
    __real_esp_phy_enable(modem);
    int64_t t1 = esp_timer_get_time();
    LOCK();
    ev(EV_PHY_EN_OUT, (uint16_t)modem, t1);
    s_acc.phy_en_n++;
    s_acc.phy_en_us += (uint64_t)(t1 - t0);
    if (s_rf_refs++ == 0) s_rf_since = t0;
    UNLOCK();
}

IRAM_ATTR void __wrap_esp_phy_disable(esp_phy_modem_t modem)
{
    int64_t t0 = esp_timer_get_time();
    LOCK(); ev(EV_PHY_DIS_IN, (uint16_t)modem, t0); UNLOCK();
    __real_esp_phy_disable(modem);
    int64_t t1 = esp_timer_get_time();
    LOCK();
    ev(EV_PHY_DIS_OUT, (uint16_t)modem, t1);
    s_acc.phy_dis_n++;
    if (s_rf_refs > 0 && --s_rf_refs == 0) s_acc.rf_on_us += (uint64_t)(t1 - s_rf_since);
    UNLOCK();
}

/* ---- PHY wake-up, power-down, calibration (both images) ---- */
extern uint32_t __real_phy_wakeup_init(void);
extern uint32_t __real_phy_close_rf(void);
extern uint32_t __real_register_chipv7_phy(const void *init_data, void *cal_data, uint32_t mode);

IRAM_ATTR uint32_t __wrap_phy_wakeup_init(void)
{
    int64_t t0 = esp_timer_get_time();
    uint32_t r = __real_phy_wakeup_init();
    int64_t t1 = esp_timer_get_time();
    LOCK();
    ev(EV_WAKE_IN, 0, t0); ev(EV_WAKE_OUT, 0, t1);
    s_acc.wake_n++;
    s_acc.wake_us += (uint64_t)(t1 - t0);
    UNLOCK();
    return r;
}

IRAM_ATTR uint32_t __wrap_phy_close_rf(void)
{
    uint32_t r = __real_phy_close_rf();
    int64_t t = esp_timer_get_time();
    LOCK(); ev(EV_CLOSE, 0, t); s_acc.close_n++; UNLOCK();
    return r;
}

IRAM_ATTR uint32_t __wrap_register_chipv7_phy(const void *init_data, void *cal_data, uint32_t mode)
{
    int64_t t0 = esp_timer_get_time();
    uint32_t r = __real_register_chipv7_phy(init_data, cal_data, mode);
    int64_t t1 = esp_timer_get_time();
    LOCK();
    ev(EV_CAL_IN, (uint16_t)mode, t0); ev(EV_CAL_OUT, (uint16_t)r, t1);
    s_acc.cal_n[mode < 3 ? mode : 2]++;
    s_acc.cal_us += (uint64_t)(t1 - t0);
    UNLOCK();
    return r;
}

/* ---- chip light sleep (both images) ---- */
extern int __real_esp_light_sleep_start(void);

IRAM_ATTR int __wrap_esp_light_sleep_start(void)
{
    int64_t t0 = esp_timer_get_time();
    LOCK(); ev(EV_LS_IN, 0, t0); UNLOCK();
    int r = __real_esp_light_sleep_start();
    int64_t t1 = esp_timer_get_time();          /* esp_timer is compensated for the sleep */
    LOCK();
    ev(EV_LS_OUT, (uint16_t)r, t1);
    s_acc.ls_n++;
    s_acc.ls_us += (uint64_t)(t1 - t0);
    UNLOCK();
    return r;
}

/* ---- libpp power-save events (ours image; retail calls these inside pm.o) ---- */
#if POWER_TRACE_PM
#define PM_COUNT(field, e, a) do { int64_t t_ = esp_timer_get_time(); LOCK(); ev((e), (uint16_t)(a), t_); s_acc.field++; UNLOCK(); } while (0)
extern uint32_t __real_pm_on_tbtt(uint32_t flags);
extern uint32_t __real_pm_on_beacon_rx(uint32_t rx, uint32_t beacon, uint32_t beacon_arg, uint32_t filter_arg);
extern uint32_t __real_pm_send_nullfunc(uint32_t sleep);
extern uint32_t __real_pm_go_to_sleep(void);
extern uint32_t __real_pm_sleep(void);
extern uint32_t __real_pm_wake_up(void);
extern uint32_t __real_pm_wake_done(void);

IRAM_ATTR uint32_t __wrap_pm_on_tbtt(uint32_t flags) { PM_COUNT(tbtt, EV_PM_TBTT, flags); return __real_pm_on_tbtt(flags); }
IRAM_ATTR uint32_t __wrap_pm_on_beacon_rx(uint32_t rx, uint32_t beacon, uint32_t beacon_arg, uint32_t filter_arg)
{
    PM_COUNT(beacon, EV_PM_BEACON, 0);
    return __real_pm_on_beacon_rx(rx, beacon, beacon_arg, filter_arg);
}
IRAM_ATTR uint32_t __wrap_pm_send_nullfunc(uint32_t sleep) { PM_COUNT(nullfunc, EV_PM_NULLFUNC, sleep); return __real_pm_send_nullfunc(sleep); }
IRAM_ATTR uint32_t __wrap_pm_go_to_sleep(void) { PM_COUNT(go_sleep, EV_PM_GO_SLEEP, 0); return __real_pm_go_to_sleep(); }
IRAM_ATTR uint32_t __wrap_pm_sleep(void) { PM_COUNT(pm_sleep, EV_PM_SLEEP, 0); return __real_pm_sleep(); }
IRAM_ATTR uint32_t __wrap_pm_wake_up(void) { PM_COUNT(wake_up, EV_PM_WAKE_UP, 0); return __real_pm_wake_up(); }
IRAM_ATTR uint32_t __wrap_pm_wake_done(void) { PM_COUNT(wake_done, EV_PM_WAKE_DONE, 0); return __real_pm_wake_done(); }
#endif

/* ---- phase 2: register-preserving trampolines ----
 * Some reconstructed (and retail) bodies read argument registers their prototype does not name
 * (esp_mesh_pm_tx_null_process reads a2), and some callers use what the callee leaves in
 * caller-saved registers (lmacTxDone passes on the a2 ppEnqueueTxDone leaves). A C wrapper that
 * calls __real_x and then does its bookkeeping would disturb both. These trampolines instead save
 * every caller-saved register, call a C hook with the original a0-a3, restore everything and
 * tail-jump to __real_x, so the wrapped body runs with the caller's exact register state and
 * returns straight to the caller. The only register changed is t1, which the far tail jump uses
 * (as every GCC tail call does). */
#define PT_TRAMPOLINE(name, hook)                                                              \
    __asm__(".pushsection .iram1.pt_wrap_" #name ",\"ax\",@progbits\n"                       \
            ".balign 2\n"                                                                      \
            ".globl __wrap_" #name "\n"                                                        \
            ".type __wrap_" #name ", @function\n"                                              \
            "__wrap_" #name ":\n"                                                              \
            "    addi sp, sp, -64\n"                                                           \
            "    sw ra, 60(sp)\n    sw t0, 56(sp)\n    sw t1, 52(sp)\n    sw t2, 48(sp)\n"     \
            "    sw a0, 44(sp)\n    sw a1, 40(sp)\n    sw a2, 36(sp)\n    sw a3, 32(sp)\n"     \
            "    sw a4, 28(sp)\n    sw a5, 24(sp)\n    sw a6, 20(sp)\n    sw a7, 16(sp)\n"     \
            "    sw t3, 12(sp)\n    sw t4, 8(sp)\n    sw t5, 4(sp)\n    sw t6, 0(sp)\n"        \
            "    call " #hook "\n"                                                             \
            "    lw ra, 60(sp)\n    lw t0, 56(sp)\n    lw t2, 48(sp)\n"                        \
            "    lw a0, 44(sp)\n    lw a1, 40(sp)\n    lw a2, 36(sp)\n    lw a3, 32(sp)\n"     \
            "    lw a4, 28(sp)\n    lw a5, 24(sp)\n    lw a6, 20(sp)\n    lw a7, 16(sp)\n"     \
            "    lw t3, 12(sp)\n    lw t4, 8(sp)\n    lw t5, 4(sp)\n    lw t6, 0(sp)\n"        \
            "    addi sp, sp, 64\n"                                                            \
            "    tail __real_" #name "\n"                                                      \
            ".size __wrap_" #name ", . - __wrap_" #name "\n"                                   \
            ".popsection\n")

/* ---- phase 2: per-frame TX accounting (both images) ----
 * hal_mac_tx_set_ppdu(ac, ...) programs the MAC TX queue's PLCP registers for the frame at
 * ac->frame (struct lmac_ac); its mac_tx_set_plcp1 reads the rate from txdesc->rate and the
 * length as esf_buf.hdr_len + esf_buf.len. We read the same fields at entry, estimate the
 * frame's airtime once, and latch it per hardware queue. hal_mac_txq_enable(queue) starts each
 * attempt, first try and every retry (lmacTxFrame calls it also in the RETRY_FRAME state, where
 * the queue keeps its PLCP programming), so attempts are counted there with the latched frame.
 * Both are defined in libpp hal_mac.o and called from lmac.o (and through wdev_funcs_init's
 * table), so --wrap sees them in retail too. */
#define TX_QUEUES 8
#define TX_RATES  48
#define TX_PWR_BUCKETS 128      /* quarter-dBm target power, 0..31.75 dBm */
typedef struct { uint32_t air_us; uint16_t len; uint8_t rate, pwr; } txq_latch_t;
static DRAM_ATTR txq_latch_t s_txq[TX_QUEUES];
typedef struct {
    uint32_t rate_att[TX_RATES];
    uint32_t pwr_att[TX_PWR_BUCKETS];
    uint32_t pwr_us[TX_PWR_BUCKETS];
} tx_hist_t;
static DRAM_ATTR tx_hist_t s_txh;
static tx_hist_t s_txh_copy;                       /* report task only */
/* Target power (quarter dBm) by txdesc rate, refreshed by every ram1_wifi_set_tx_gain. Until the
 * first refresh it reads 0 ("unknown"). */
static DRAM_ATTR uint8_t s_rate_pwr[TX_RATES];
static DRAM_ATTR uint8_t s_tpw_target[14];
static DRAM_ATTR uint8_t s_tpw_most;               /* phy_param.most_tpw at the last refresh */
static DRAM_ATTR uint8_t s_tx_events;

/* Airtime model per txdesc rate (WIFI_PHY_RATE_* numbering, esp_wifi_types.h):
 * us = pre + ceil(ceil((svc + 8 * len) / ndbps) * sym_tenths / 10).
 *  0-7  DSSS/CCK: 1, 2, 5.5, 11 Mb/s long preamble (192 us), 5-7 short preamble (96 us);
 *  8-15 ERP-OFDM: 48 24 12 6 54 36 18 9 Mb/s, 20 us preamble + 6 us signal extension,
 *       16 service + 6 tail bits, 4 us symbols;
 *  16-23 HT20 MCS0-7 long GI, 24-31 short GI (3.6 us): HT-mixed preamble 36 us + 6 us;
 *  41/42 ESP LR 250/500 kb/s: preamble assumed 192 us (unverified).
 * len is the PLCP length the MAC is given (hdr_len + len). A-MPDU and TXOP bursts are counted
 * by their first MPDU only. */
typedef struct { uint16_t pre; uint8_t svc, sym_tenths; uint16_t ndbps; } air_t;
static const DRAM_ATTR air_t s_air[TX_RATES] = {
    [0] = {192, 0, 10, 1}, [1] = {192, 0, 10, 2}, [2] = {192, 0, 20, 11}, [3] = {192, 0, 10, 11},
    [4] = {192, 0, 10, 1}, [5] = {96, 0, 10, 2},  [6] = {96, 0, 20, 11},  [7] = {96, 0, 10, 11},
    [8] = {26, 22, 40, 192}, [9] = {26, 22, 40, 96}, [10] = {26, 22, 40, 48}, [11] = {26, 22, 40, 24},
    [12] = {26, 22, 40, 216}, [13] = {26, 22, 40, 144}, [14] = {26, 22, 40, 72}, [15] = {26, 22, 40, 36},
    [16] = {42, 22, 40, 26}, [17] = {42, 22, 40, 52}, [18] = {42, 22, 40, 78}, [19] = {42, 22, 40, 104},
    [20] = {42, 22, 40, 156}, [21] = {42, 22, 40, 208}, [22] = {42, 22, 40, 234}, [23] = {42, 22, 40, 260},
    [24] = {42, 22, 36, 26}, [25] = {42, 22, 36, 52}, [26] = {42, 22, 36, 78}, [27] = {42, 22, 36, 104},
    [28] = {42, 22, 36, 156}, [29] = {42, 22, 36, 208}, [30] = {42, 22, 36, 234}, [31] = {42, 22, 36, 260},
    [41] = {192, 0, 40, 1}, [42] = {192, 0, 20, 1},
};
/* Which of phy_param.wifi_init_power[14] (the per-rate target powers) a txdesc rate uses.
 * HYPOTHESIS, not read from the PHY: rom1_get_chan_target_power groups the 14 entries 0-1, 2-5,
 * 6-9, 10-13 for its regulatory limits (11b, 11g, HT20, HT40), and ESP-IDF's C3 init data
 * lowers the power with the rate inside each group, so: 11b {1,2} {5.5,11}; 11g {6,9} {12,18}
 * {24,36} {48,54}; HT20 MCS {0,1} {2,3} {4,5} {6,7}. The PWR line also gives attempts by rate
 * (txr=), so a model can re-map. At a uniform cap (the rigs' 10 dBm) every entry is equal. */
static const DRAM_ATTR uint8_t s_rate_pidx[TX_RATES] = {
    0, 0, 1, 1, 0, 0, 1, 1,  5, 4, 3, 2, 5, 4, 3, 2,
    6, 6, 7, 7, 8, 8, 9, 9,  6, 6, 7, 7, 8, 8, 9, 9,
};

static IRAM_ATTR uint32_t tx_airtime(uint32_t rate, uint32_t len)
{
    const air_t *a = &s_air[rate < TX_RATES ? rate : 0];
    uint32_t nd = a->ndbps ? a->ndbps : 1;
    uint32_t sym = (a->svc + 8u * len + nd - 1u) / nd;
    return a->pre + (sym * a->sym_tenths + 9u) / 10u;
}

IRAM_ATTR void power_trace_hook_tx_ppdu(uint8_t *ac)
{
    const uint8_t *eb = *(uint8_t *const *)ac;                 /* lmac_ac.frame */
    if (eb == NULL) return;
    const uint8_t *desc = *(const uint8_t *const *)(eb + 44);  /* esf_buf.txdesc */
    uint32_t len = (uint32_t)*(const uint16_t *)(eb + 20) + *(const uint16_t *)(eb + 22);
    uint32_t rate = desc ? desc[12] : 0;                       /* esf_txdesc.rate */
    if (rate >= TX_RATES) rate = 0;
    uint32_t air = tx_airtime(rate, len & 0xfffu);
    /* lmacTxFrame re-programs the PPDU for software retries too (state RETRY), so a frame is new
       only while its retry counters (esf_txdesc word1 bytes 5-7: rate_attempts, short_retry,
       long_retry; for an A-MPDU, ampdu_attempts first) are all zero. */
    int first = desc == NULL || (desc[5] | desc[6] | desc[7]) == 0;
    txq_latch_t *q = &s_txq[ac[4] & (TX_QUEUES - 1)];          /* lmac_ac.ac */
    LOCK();
    q->air_us = air; q->len = (uint16_t)len; q->rate = (uint8_t)rate; q->pwr = s_rate_pwr[rate];
    s_acc.tx_frames += first;
    UNLOCK();
}

IRAM_ATTR void power_trace_hook_txq_enable(uint32_t queue)
{
    const txq_latch_t *q = &s_txq[queue & (TX_QUEUES - 1)];
    LOCK();
    s_acc.tx_att++;
    s_acc.tx_bytes += q->len;
    s_acc.tx_air_us += q->air_us;
    s_txh.rate_att[q->rate]++;
    s_txh.pwr_att[q->pwr & (TX_PWR_BUCKETS - 1)]++;
    s_txh.pwr_us[q->pwr & (TX_PWR_BUCKETS - 1)] += q->air_us;
    if (s_tx_events) {
        uint32_t air8 = (q->air_us + 7u) / 8u;               /* 8 us units, up to 8.18 ms */
        ev(EV_TX, (uint16_t)((q->rate << 10) | (air8 > 1023 ? 1023 : air8)), esp_timer_get_time());
    }
    UNLOCK();
}

PT_TRAMPOLINE(hal_mac_tx_set_ppdu, power_trace_hook_tx_ppdu);
PT_TRAMPOLINE(hal_mac_txq_enable, power_trace_hook_txq_enable);

/* ---- phase 2: target TX power snapshot (both images) ----
 * ram1_wifi_set_tx_gain(channel, flags) (libphy phy_tx_gain.o, called from phy_init, phy_rfpll,
 * phy_feature (phy_set_most_tpw), phy_track and phy_debug) turns phy_param into TX gains. At its
 * entry we compute the same 14 target powers it will (rom1_get_chan_target_power with the same
 * arguments: the init powers capped by the channel/regulatory limit and by most_tpw) and map
 * them onto txdesc rates. ram1_wifi_set_tx_gain does not change those inputs. */
extern uint8_t phy_param[];
extern uint8_t chip7_phy_init_ctrl[];
extern uint32_t rom1_get_chan_target_power(uint32_t, int32_t, uint8_t *, uint8_t *, uint32_t, void *, uint8_t *);

IRAM_ATTR void power_trace_hook_tx_gain(uint32_t channel, uint32_t flags)
{
    (void)flags;
    if (phy_param[153] != 0) return;                           /* ram1_wifi_set_tx_gain returns early */
    uint8_t target[16] __attribute__((aligned(16)));
    uint8_t table[16] __attribute__((aligned(16)));
    for (unsigned i = 0; i < 14; i++) table[i] = phy_param[0xf4 + i];   /* wifi_init_power */
    rom1_get_chan_target_power(channel, (int8_t)phy_param[0x98], target, table, phy_param[260],
                               chip7_phy_init_ctrl, phy_param + 261);
    uint8_t top = 0;
    for (unsigned i = 0; i < 14; i++) if ((int8_t)target[i] > (int8_t)top) top = target[i];
    LOCK();
    for (unsigned i = 0; i < 14; i++) s_tpw_target[i] = target[i];
    for (unsigned r = 0; r < TX_RATES; r++) s_rate_pwr[r] = (uint8_t)(target[s_rate_pidx[r]] & 0x7f);
    s_tpw_most = phy_param[0x98];
    s_acc.tx_gain_n++;
    ev(EV_TX_GAIN, (uint16_t)((channel << 8) | top), esp_timer_get_time());   /* highest target, qdBm */
    UNLOCK();
}
PT_TRAMPOLINE(ram1_wifi_set_tx_gain, power_trace_hook_tx_gain);

void power_trace_tx_events(int on) { s_tx_events = on ? 1 : 0; }

/* ---- phase 2: TX results (ours image; internal to retail's lmac.o) ---- */
#if POWER_TRACE_PM
IRAM_ATTR void power_trace_hook_tx_ok(void) { LOCK(); s_acc.tx_ok++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_tx_ackto(void) { LOCK(); s_acc.tx_ackto++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_tx_err(void) { LOCK(); s_acc.tx_err++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_tx_rtserr(void) { LOCK(); s_acc.tx_rtserr++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_tx_ctsto(void) { LOCK(); s_acc.tx_ctsto++; UNLOCK(); }
PT_TRAMPOLINE(lmacProcessTxSuccess, power_trace_hook_tx_ok);
PT_TRAMPOLINE(lmacProcessAckTimeout, power_trace_hook_tx_ackto);
PT_TRAMPOLINE(lmacProcessTxError, power_trace_hook_tx_err);
PT_TRAMPOLINE(lmacProcessTxRtsError, power_trace_hook_tx_rtserr);
PT_TRAMPOLINE(lmacProcessCtsTimeout, power_trace_hook_tx_ctsto);
#endif

/* ---- phase 2: ESP-WIFI-MESH power save (C3_POWER_TRACE_MESH) ----
 * Both images: the esp_mesh_pm_* callbacks are defined in libmesh mesh_sleep.o and reached from
 * mesh_quick.o (esp_mesh_quick_funcs_init stores them in the table libpp's pm calls through).
 * Ours only: mesh_ps_control_set_awake/_set_sleep and mesh_ps_set_new_duty (internal to retail's
 * mesh_parent.o and mesh_quick.o). Time asleep runs from go_to_sleep to the next go_to_wake. */
#if POWER_TRACE_MESH
static DRAM_ATTR int64_t s_mpm_since;
static DRAM_ATTR uint8_t s_mpm_asleep;
IRAM_ATTR void power_trace_hook_mpm_sleep(uint32_t mode)
{
    int64_t t = esp_timer_get_time();
    LOCK();
    ev(EV_MPM_SLEEP, (uint16_t)mode, t);
    s_acc.mpm_sleep_n++;
    if (!s_mpm_asleep) { s_mpm_asleep = 1; s_mpm_since = t; }
    UNLOCK();
}
IRAM_ATTR void power_trace_hook_mpm_wake(uint32_t mode)
{
    int64_t t = esp_timer_get_time();
    LOCK();
    ev(EV_MPM_WAKE, (uint16_t)mode, t);
    s_acc.mpm_wake_n++;
    if (s_mpm_asleep) { s_mpm_asleep = 0; s_acc.mpm_sleep_us += (uint64_t)(t - s_mpm_since); }
    UNLOCK();
}
IRAM_ATTR void power_trace_hook_mpm_bcn(void) { LOCK(); s_acc.mpm_bcn++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_mpm_tbtt(void) { LOCK(); s_acc.mpm_tbtt++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_mpm_txdata(void) { LOCK(); s_acc.mpm_txdata++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_mpm_txnull(void) { LOCK(); s_acc.mpm_txnull++; UNLOCK(); }
PT_TRAMPOLINE(esp_mesh_pm_go_to_sleep, power_trace_hook_mpm_sleep);
PT_TRAMPOLINE(esp_mesh_pm_go_to_wake, power_trace_hook_mpm_wake);
PT_TRAMPOLINE(esp_mesh_pm_rx_beacon_process, power_trace_hook_mpm_bcn);
PT_TRAMPOLINE(esp_mesh_pm_tbtt_timeout_process, power_trace_hook_mpm_tbtt);
PT_TRAMPOLINE(esp_mesh_pm_tx_data_process, power_trace_hook_mpm_txdata);
PT_TRAMPOLINE(esp_mesh_pm_tx_null_process, power_trace_hook_mpm_txnull);
#if POWER_TRACE_PM
IRAM_ATTR void power_trace_hook_mps_awake(void) { LOCK(); s_acc.mps_awake++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_mps_sleep(void) { LOCK(); s_acc.mps_sleep++; UNLOCK(); }
IRAM_ATTR void power_trace_hook_mps_duty(void) { LOCK(); s_acc.mps_duty++; UNLOCK(); }
PT_TRAMPOLINE(mesh_ps_control_set_awake, power_trace_hook_mps_awake);
PT_TRAMPOLINE(mesh_ps_control_set_sleep, power_trace_hook_mps_sleep);
PT_TRAMPOLINE(mesh_ps_set_new_duty, power_trace_hook_mps_duty);
#endif
#endif

/* ---- reporting ---- */
/* Nominal currents (A) for the placeholder model; NOT calibrated. ESP32-C3 datasheet ballpark:
 * Wi-Fi RX ~80 mA, CPU active with RF off ~20 mA, light sleep ~0.13 mA. */
#if __has_include("power_model.h")
/* A fitted model (bench/power-trace/calibrate.py --header include/power_model.h). */
#include "power_model.h"
#define MODEL_ID       PT_MODEL_ID
#define MODEL_V        PT_MODEL_V
#define MODEL_I_RF     (PT_MODEL_I_RF_MA / 1000.0f)
#define MODEL_I_CPU    (PT_MODEL_I_CPU_MA / 1000.0f)
#define MODEL_I_LS     (PT_MODEL_I_LS_MA / 1000.0f)
#define MODEL_Q_WAKE   (PT_MODEL_Q_WAKE_UC / 1e6f)     /* coulombs per PHY wake */
#define MODEL_I_TX     (PT_MODEL_I_TX_MA / 1000.0f)    /* extra amperes during TX airtime */
#else
#define MODEL_ID       "nominal-v0"
#define MODEL_V        3.3f
#define MODEL_I_RF     0.080f
#define MODEL_I_CPU    0.020f
#define MODEL_I_LS     0.00013f
#define MODEL_Q_WAKE   0.0f
#define MODEL_I_TX     0.0f
#endif

void power_trace_report(void)
{
    static char line[1024];                         /* report task (or one caller) only */
    int64_t now = esp_timer_get_time();
    acc_t a;
    LOCK();
    if (s_rf_refs > 0) { s_acc.rf_on_us += (uint64_t)(now - s_rf_since); s_rf_since = now; }
#if POWER_TRACE_MESH
    if (s_mpm_asleep) { s_acc.mpm_sleep_us += (uint64_t)(now - s_mpm_since); s_mpm_since = now; }
    int mpm_now = s_mpm_asleep;
#endif
    a = s_acc;
    memset(&s_acc, 0, sizeof s_acc);
    s_txh_copy = s_txh;
    memset(&s_txh, 0, sizeof s_txh);
    uint8_t most = s_tpw_most;
    uint8_t tpt[14];
    memcpy(tpt, s_tpw_target, sizeof tpt);
    int64_t win = now - s_window_start;
    s_window_start = now;
    int rf_refs = s_rf_refs;
    UNLOCK();
    if (win <= 0) win = 1;
    float rf_s = a.rf_on_us / 1e6f, ls_s = a.ls_us / 1e6f, win_s = win / 1e6f;
    float rest_s = win_s - rf_s - ls_s;
    if (rest_s < 0) rest_s = 0;
    float mj = MODEL_V * (rf_s * MODEL_I_RF + rest_s * MODEL_I_CPU + ls_s * MODEL_I_LS
                          + (a.tx_air_us / 1e6f) * MODEL_I_TX + a.wake_n * MODEL_Q_WAKE) * 1000.0f;
    size_t cap = sizeof line, n = 0;
#define PUT(...) do { if (n < cap) { int k_ = snprintf(line + n, cap - n, __VA_ARGS__); if (k_ > 0) n += (size_t)k_; } } while (0)
    PUT("PWR t_ms=%" PRId64 " win_ms=%" PRId64 " rf_on_ms=%" PRIu64 " rf_now=%d phy_en=%" PRIu32 "/%" PRIu64 "us"
        " phy_dis=%" PRIu32 " wake=%" PRIu32 "/%" PRIu64 "us close=%" PRIu32 " cal=p%" PRIu32 ",n%" PRIu32 ",f%" PRIu32
        "/%" PRIu64 "us ls=%" PRIu32 "/%" PRIu64 "ms tbtt=%" PRIu32 " bcn=%" PRIu32 " nullf=%" PRIu32 " gosleep=%" PRIu32
        " pmsleep=%" PRIu32 " wakeup=%" PRIu32 " wakedone=%" PRIu32 " model_mJ=%.2f model=" MODEL_ID,
        now / 1000, win / 1000, a.rf_on_us / 1000, rf_refs, a.phy_en_n, a.phy_en_us, a.phy_dis_n, a.wake_n,
        a.wake_us, a.close_n, a.cal_n[0], a.cal_n[1], a.cal_n[2], a.cal_us, a.ls_n, a.ls_us / 1000, a.tbtt,
        a.beacon, a.nullfunc, a.go_sleep, a.pm_sleep, a.wake_up, a.wake_done, mj);
    /* phase 2 fields, appended so the phase 1 prefix stays byte-compatible */
    PUT(" tx=%" PRIu32 "/%" PRIu32 " txb=%" PRIu32 " txair_us=%" PRIu64 " txgain=%" PRIu32 " tpw=%u txp=",
        a.tx_att, a.tx_frames, a.tx_bytes, a.tx_air_us, a.tx_gain_n, (unsigned)most);
    int any = 0;
    for (unsigned i = 0; i < TX_PWR_BUCKETS; i++) {
        if (!s_txh_copy.pwr_att[i]) continue;
        PUT("%s%u:%" PRIu32 "/%" PRIu32, any ? "," : "", i, s_txh_copy.pwr_att[i], s_txh_copy.pwr_us[i]);
        any = 1;
    }
    if (!any) PUT("-");
    PUT(" tpt=");
    for (unsigned i = 0; i < 14; i++) PUT("%s%u", i ? "," : "", (unsigned)tpt[i]);
    PUT(" txr=");
    any = 0;
    for (unsigned i = 0; i < TX_RATES; i++) {
        if (!s_txh_copy.rate_att[i]) continue;
        PUT("%s%u:%" PRIu32, any ? "," : "", i, s_txh_copy.rate_att[i]);
        any = 1;
    }
    if (!any) PUT("-");
    PUT(" txok=%" PRIu32 " ackto=%" PRIu32 " txerr=%" PRIu32 " rtserr=%" PRIu32 " ctsto=%" PRIu32,
        a.tx_ok, a.tx_ackto, a.tx_err, a.tx_rtserr, a.tx_ctsto);
#if POWER_TRACE_MESH
    PUT(" mpm_sleep=%" PRIu32 "/%" PRIu64 "ms mpm_now=%d mpm_wake=%" PRIu32 " mpm_bcn=%" PRIu32 " mpm_tbtt=%" PRIu32
        " mpm_txdata=%" PRIu32 " mpm_txnull=%" PRIu32 " mps_awake=%" PRIu32 " mps_sleep=%" PRIu32 " mps_duty=%" PRIu32,
        a.mpm_sleep_n, a.mpm_sleep_us / 1000, mpm_now, a.mpm_wake_n, a.mpm_bcn, a.mpm_tbtt, a.mpm_txdata,
        a.mpm_txnull, a.mps_awake, a.mps_sleep, a.mps_duty);
#endif
#undef PUT
    if (n >= cap) n = cap - 1;
    printf("%.*s\n", (int)n, line);
}

void power_trace_dump_events(void)
{
    static ev_t copy[RING];
    uint32_t n, first;
    LOCK();
    n = s_ring_n < RING ? s_ring_n : RING;
    first = s_ring_n - n;
    for (uint32_t i = 0; i < n; i++) copy[i] = s_ring[(first + i) % RING];
    uint32_t lost = s_ring_n > RING ? s_ring_n - RING : 0;
    s_ring_n = 0;
    UNLOCK();
    printf("PWREV dump n=%" PRIu32 " overwritten=%" PRIu32 "\n", n, lost);
    for (uint32_t i = 0; i < n; i++) {
        unsigned e = copy[i].ev < sizeof ev_name / sizeof ev_name[0] ? copy[i].ev : 0;
        printf("PWREV %" PRIu32 " %s %u\n", copy[i].t, ev_name[e], copy[i].arg);
    }
}

static void report_task(void *arg)
{
    uint32_t period = (uint32_t)(uintptr_t)arg;
    TickType_t last = xTaskGetTickCount();
    for (;;) {
        vTaskDelayUntil(&last, pdMS_TO_TICKS(period));
        power_trace_report();
    }
}

void power_trace_start(uint32_t period_ms)
{
    LOCK(); s_window_start = esp_timer_get_time(); UNLOCK();
    if (period_ms) xTaskCreate(report_task, "pwrtrace", 3072, (void *)(uintptr_t)period_ms, 2, NULL);
}
