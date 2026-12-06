/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a(pm_beacon_offset.o) state, from the retail object and ESP-IDF v6.1.1.
 *
 * pm_beacon_offset_data.c defines every object here with the retail size
 * and alignment (nm -S: s_pm_beacon_offset_config 6, s_pm_beacon_offset
 * 0x4c, ptr_beacon_offset_funcs 4; the two counters are function-local
 * statics in retail, prev_last_tbtt_time.1 and total_tbtt_count.0).
 */
#ifndef PP_BEACON_OFFSET_H
#define PP_BEACON_OFFSET_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "pm.h"   /* struct pm_timer */

/* wifi_event_t (esp_wifi_types_generic.h): entry 46. Its payload is
   wifi_event_sta_beacon_offset_unstable_t, one float beacon_success_rate. */
#define WIFI_EVENT_STA_BEACON_OFFSET_UNSTABLE 46

/*
 * Mirrors wifi_beacon_offset_config_t (esp_private/wifi_types.h).
 * pm_beacon_offset_configure() copies that structure field by field, and
 * pm_beacon_offset_set_rx_beacon_standard() rewrites `standard`.
 */
struct pm_beacon_offset_config {
    uint16_t sample_period;   /* number of beacons to sample; 0 disables */
    uint8_t resample_period;  /* hours */
    uint8_t standard;         /* percent */
    uint8_t difference;       /* percent */
    uint8_t reserved_5;
};

/*
 * One candidate beacon window, filled by pm_beacon_offset_get_expect()
 * (its `params` argument) and kept by pm_beacon_offset_get_params() as the
 * result. Times are milliseconds; histogram bins are 1024 us wide. The
 * one-letter names are the ones pm_beacon_offset_check() logs.
 */
struct pm_beacon_offset_params {
    float expected;           /* "e" */
    float probability;        /* "p": expected beacon receive probability */
    float average;            /* "a": mean arrival time in the window */
    float ratio;              /* "x": sampled / total beacons; set by get_params */
    uint8_t first_bin;        /* "s" */
    uint8_t bin_count;        /* "d" */
    uint16_t sample_count;    /* "c": samples inside the window */
    float interval;           /* beacon interval; input to get_expect */
    float initial_expected;   /* input to get_expect */
    float score;              /* "edp": expected / probability; 0 if empty */
};

/* log_flags bits: pm_beacon_offset_check() prints and clears them. */
#define PM_BEACON_OFFSET_LOG_SAMPLE 0x1u  /* set by ..._sample() */
#define PM_BEACON_OFFSET_LOG_RESULT 0x2u  /* set by ..._get_params() */

struct pm_beacon_offset {
    /* Beacons still to sample: set from config.sample_period by
       pm_beacon_offset_sample_start(), tested by ..._is_sampling(). */
    uint16_t sample_count;
    uint8_t reserved_2[2];
    /* One 16-bit arrival-time bin per TU of the beacon interval
       (g_pm.beacon_interval >> 10), allocated by ..._sample_start() and
       freed by ..._sample() or ..._reset(). */
    uint16_t *samples;
    uint32_t total_count;     /* ..._add_total_counter() */
    uint32_t loss_count;      /* ..._add_loss_counter() */
    /* Armed with pm_beacon_offset_resample_timeout by ..._init(). */
    struct pm_timer resample_timer;
    uint32_t log_flags;       /* PM_BEACON_OFFSET_LOG_* */
    struct pm_beacon_offset_params result;  /* cleared by ..._reset() */
    /* Set when one check found the receive rate below the expected
       probability by more than config.difference; a second such check posts
       WIFI_EVENT_STA_BEACON_OFFSET_UNSTABLE ("continuously falls below",
       wifi_beacon_offset_config_t). Cleared by ..._reset() with the next byte. */
    uint8_t unstable_pending;
    /* Nonzero once a calculation finished: ..._check() logs
       "[calculation finished]" rather than "[calculation failed]". */
    uint8_t calc_finished;
    uint8_t reserved_74[2];
};

/*
 * The 17-entry table behind ptr_beacon_offset_funcs, in the order
 * pm_beacon_offset_funcs_init() fills it. pm_beacon_offset_funcs_empty_init()
 * (esp_private/wifi.h) fills the same slots with the empty_func_* stubs whose
 * names spell each signature.
 */
struct pm_beacon_offset_funcs {
    void (*sample_start)(void);
    void (*sample)(uint32_t offset);
    void (*reset)(void);
    uint8_t (*is_sampling)(void);
    uint8_t (*is_enabled)(void);
    void (*configure)(void *config);
    void (*resample_timeout_process)(void *arg);
    void (*set_rx_beacon_standard)(uint8_t standard);
    float (*get_rx_beacon_success_rate)(void);
    void (*add_total_counter)(void);
    void (*add_loss_counter)(void);
    void (*check)(uint64_t *tsf, uint32_t time);
    void (*init)(void);
    void (*deinit)(void);
    void (*get_average)(uint8_t first, uint8_t end, uint16_t *count, float *average);
    void (*get_expect)(uint8_t first, uint8_t last, float average, float ratio,
                       struct pm_beacon_offset_params *params);
    void (*get_params)(uint32_t total);
};

_Static_assert(sizeof(struct pm_beacon_offset_config) == 6, "s_pm_beacon_offset_config size");
_Static_assert(offsetof(struct pm_beacon_offset_config, resample_period) == 2, "resample_period");
_Static_assert(offsetof(struct pm_beacon_offset_config, standard) == 3, "standard");
_Static_assert(offsetof(struct pm_beacon_offset_config, difference) == 4, "difference");

_Static_assert(sizeof(struct pm_beacon_offset_params) == 32, "params size");
_Static_assert(offsetof(struct pm_beacon_offset_params, probability) == 4, "probability");
_Static_assert(offsetof(struct pm_beacon_offset_params, average) == 8, "average");
_Static_assert(offsetof(struct pm_beacon_offset_params, ratio) == 12, "ratio");
_Static_assert(offsetof(struct pm_beacon_offset_params, first_bin) == 16, "first_bin");
_Static_assert(offsetof(struct pm_beacon_offset_params, bin_count) == 17, "bin_count");
_Static_assert(offsetof(struct pm_beacon_offset_params, sample_count) == 18, "sample_count");
_Static_assert(offsetof(struct pm_beacon_offset_params, interval) == 20, "interval");
_Static_assert(offsetof(struct pm_beacon_offset_params, initial_expected) == 24, "initial_expected");
_Static_assert(offsetof(struct pm_beacon_offset_params, score) == 28, "score");

_Static_assert(sizeof(struct pm_beacon_offset) == 0x4c, "s_pm_beacon_offset size");
_Static_assert(offsetof(struct pm_beacon_offset, samples) == 0x04, "samples");
_Static_assert(offsetof(struct pm_beacon_offset, total_count) == 0x08, "total_count");
_Static_assert(offsetof(struct pm_beacon_offset, loss_count) == 0x0c, "loss_count");
_Static_assert(offsetof(struct pm_beacon_offset, resample_timer) == 0x10, "resample_timer");
_Static_assert(offsetof(struct pm_beacon_offset, log_flags) == 0x24, "log_flags");
_Static_assert(offsetof(struct pm_beacon_offset, result) == 0x28, "result");
_Static_assert(offsetof(struct pm_beacon_offset, unstable_pending) == 0x48, "unstable_pending");
_Static_assert(offsetof(struct pm_beacon_offset, calc_finished) == 0x49, "calc_finished");

_Static_assert(sizeof(struct pm_beacon_offset_funcs) == 68, "ptr_beacon_offset_funcs table size");
_Static_assert(offsetof(struct pm_beacon_offset_funcs, check) == 11 * 4, "check slot");
_Static_assert(offsetof(struct pm_beacon_offset_funcs, get_params) == 16 * 4, "get_params slot");

extern struct pm_beacon_offset_config s_pm_beacon_offset_config;
extern struct pm_beacon_offset s_pm_beacon_offset;
extern struct pm_beacon_offset_funcs *ptr_beacon_offset_funcs;
/* MAC clock of the last TBTT that ..._sample() binned. */
extern uint32_t s_pm_bcn_prev_last_tbtt_time;
/* TBTTs since sampling started, including skipped beacons. */
extern uint32_t s_pm_bcn_total_tbtt_count;

void pm_beacon_offset_sample_start(void);
void pm_beacon_offset_sample(uint32_t offset);
void pm_beacon_offset_reset(void);
uint8_t pm_beacon_offset_is_sampling(void);
uint8_t pm_beacon_offset_is_enabled(void);
void pm_beacon_offset_configure(void *config);
void pm_beacon_offset_resample_timeout_process(void *arg);
void pm_beacon_offset_set_rx_beacon_standard(uint8_t standard);
float pm_beacon_offset_get_rx_beacon_success_rate(void);
void pm_beacon_offset_add_total_counter(void);
void pm_beacon_offset_add_loss_counter(void);
void pm_beacon_offset_check(uint64_t *tsf, uint32_t time);
void pm_beacon_offset_init(void);
void pm_beacon_offset_deinit(void);
void pm_beacon_offset_get_average(uint8_t first, uint8_t end, uint16_t *count, float *average);
void pm_beacon_offset_get_expect(uint8_t first, uint8_t last, float average, float ratio,
                                 struct pm_beacon_offset_params *params);
void pm_beacon_offset_get_params(uint32_t total);
void pm_beacon_offset_resample_timeout(void *arg);

#endif
