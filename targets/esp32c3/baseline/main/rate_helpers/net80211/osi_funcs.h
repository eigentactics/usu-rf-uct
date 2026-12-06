/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Layout of *g_osi_funcs_p (struct wifi_osi_funcs_t for ESP32-C3), the OS
 * adapter jump table passed from ESP-IDF's esp_wifi/esp32c3/esp_adapter.c
 * into libnet80211 and libpp.
 *
 * Field names and signatures match ESP-IDF v6.1.1
 * components/esp_wifi/include/esp_private/wifi_os_adapter.h (ESP32-C3 target,
 * ESP_WIFI_OS_ADAPTER_VERSION 0x00000009). Offsets are cross-checked against
 * retail RV32 loads (tools/structmap.py) and pinned by _Static_assert.
 *
 * Migrating a file: include "net80211/osi_funcs.h", replace
 * `extern void **g_osi_funcs_p` / raw byte-offset casts with
 * `g_osi_funcs_p->_field(...)`, then verify with tools/codegen_diff.py
 * or C3_STRICT_LOGS=1 tools/regress.py --changed.
 */
#ifndef NET80211_OSI_FUNCS_H
#define NET80211_OSI_FUNCS_H

#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

struct wifi_osi_funcs {
    int32_t _version;                                                                                          /* +0x000 (idx   0) */
    bool (*_env_is_chip)(void);                                                                                /* +0x004 (idx   1) */
    void (*_set_intr)(int32_t cpu_no, uint32_t intr_source, uint32_t intr_num, int32_t intr_prio);             /* +0x008 (idx   2) */
    void (*_clear_intr)(uint32_t intr_source, uint32_t intr_num);                                              /* +0x00c (idx   3) */
    void (*_set_isr)(int32_t n, void *f, void *arg);                                                           /* +0x010 (idx   4) */
    void (*_ints_on)(uint32_t mask);                                                                           /* +0x014 (idx   5) */
    void (*_ints_off)(uint32_t mask);                                                                          /* +0x018 (idx   6) */
    bool (*_is_from_isr)(void);                                                                                /* +0x01c (idx   7) */
    void *(*_spin_lock_create)(void);                                                                          /* +0x020 (idx   8) */
    void (*_spin_lock_delete)(void *lock);                                                                     /* +0x024 (idx   9) */
    uint32_t (*_wifi_int_disable)(void *wifi_int_mux);                                                         /* +0x028 (idx  10) */
    void (*_wifi_int_restore)(void *wifi_int_mux, uint32_t tmp);                                               /* +0x02c (idx  11) */
    void (*_task_yield_from_isr)(void);                                                                        /* +0x030 (idx  12) */
    void *(*_semphr_create)(uint32_t max, uint32_t init);                                                      /* +0x034 (idx  13) */
    void (*_semphr_delete)(void *semphr);                                                                      /* +0x038 (idx  14) */
    int32_t (*_semphr_take)(void *semphr, uint32_t block_time_tick);                                           /* +0x03c (idx  15) */
    int32_t (*_semphr_give)(void *semphr);                                                                     /* +0x040 (idx  16) */
    void *(*_wifi_thread_semphr_get)(void);                                                                    /* +0x044 (idx  17) */
    void *(*_mutex_create)(void);                                                                              /* +0x048 (idx  18) */
    void *(*_recursive_mutex_create)(void);                                                                    /* +0x04c (idx  19) */
    void (*_mutex_delete)(void *mutex);                                                                        /* +0x050 (idx  20) */
    int32_t (*_mutex_lock)(void *mutex);                                                                       /* +0x054 (idx  21) */
    int32_t (*_mutex_unlock)(void *mutex);                                                                     /* +0x058 (idx  22) */
    void *(*_queue_create)(uint32_t queue_len, uint32_t item_size);                                            /* +0x05c (idx  23) */
    void (*_queue_delete)(void *queue);                                                                        /* +0x060 (idx  24) */
    int32_t (*_queue_send)(void *queue, void *item, uint32_t block_time_tick);                                 /* +0x064 (idx  25) */
    int32_t (*_queue_send_from_isr)(void *queue, void *item, void *hptw);                                      /* +0x068 (idx  26) */
    int32_t (*_queue_send_to_back)(void *queue, void *item, uint32_t block_time_tick);                         /* +0x06c (idx  27) */
    int32_t (*_queue_send_to_front)(void *queue, void *item, uint32_t block_time_tick);                        /* +0x070 (idx  28) */
    int32_t (*_queue_recv)(void *queue, void *item, uint32_t block_time_tick);                                 /* +0x074 (idx  29) */
    uint32_t (*_queue_msg_waiting)(void *queue);                                                               /* +0x078 (idx  30) */
    void *(*_event_group_create)(void);                                                                        /* +0x07c (idx  31) */
    void (*_event_group_delete)(void *event);                                                                  /* +0x080 (idx  32) */
    uint32_t (*_event_group_set_bits)(void *event, uint32_t bits);                                             /* +0x084 (idx  33) */
    uint32_t (*_event_group_clear_bits)(void *event, uint32_t bits);                                           /* +0x088 (idx  34) */
    uint32_t (*_event_group_wait_bits)(void *event, uint32_t bits_to_wait_for,
                                       int clear_on_exit, int wait_for_all_bits,
                                       uint32_t block_time_tick);                                              /* +0x08c (idx  35) */
    int32_t (*_task_create_pinned_to_core)(void *task_func, const char *name, uint32_t stack_depth,
                                           void *param, uint32_t prio, void *task_handle, uint32_t core_id);   /* +0x090 (idx  36) */
    int32_t (*_task_create)(void *task_func, const char *name, uint32_t stack_depth,
                            void *param, uint32_t prio, void *task_handle);                                    /* +0x094 (idx  37) */
    void (*_task_delete)(void *task_handle);                                                                   /* +0x098 (idx  38) */
    void (*_task_delay)(uint32_t tick);                                                                        /* +0x09c (idx  39) */
    int32_t (*_task_ms_to_tick)(uint32_t ms);                                                                  /* +0x0a0 (idx  40) */
    void *(*_task_get_current_task)(void);                                                                     /* +0x0a4 (idx  41) */
    int32_t (*_task_get_max_priority)(void);                                                                   /* +0x0a8 (idx  42) */
    void *(*_malloc)(size_t size);                                                                             /* +0x0ac (idx  43) */
    void (*_free)(void *p);                                                                                    /* +0x0b0 (idx  44) */
    int32_t (*_event_post)(const char *event_base, int32_t event_id, void *event_data,
                           size_t event_data_size, uint32_t ticks_to_wait);                                    /* +0x0b4 (idx  45) */
    uint32_t (*_get_free_heap_size)(void);                                                                     /* +0x0b8 (idx  46) */
    uint32_t (*_rand)(void);                                                                                   /* +0x0bc (idx  47) */
    void (*_dport_access_stall_other_cpu_start_wrap)(void);                                                    /* +0x0c0 (idx  48) */
    void (*_dport_access_stall_other_cpu_end_wrap)(void);                                                      /* +0x0c4 (idx  49) */
    void (*_wifi_pm_sleep_lock_acquire)(void);                                                                 /* +0x0c8 (idx  50) */
    void (*_wifi_pm_sleep_lock_release)(void);                                                                 /* +0x0cc (idx  51) */
    void (*_phy_disable)(void);                                                                                /* +0x0d0 (idx  52) */
    void (*_phy_enable)(void);                                                                                 /* +0x0d4 (idx  53) */
    int (*_phy_update_country_info)(const char *country);                                                      /* +0x0d8 (idx  54) */
    int (*_read_mac)(uint8_t *mac, unsigned int type);                                                         /* +0x0dc (idx  55) */
    void (*_timer_arm)(void *timer, uint32_t tmout, bool repeat);                                              /* +0x0e0 (idx  56) */
    void (*_timer_disarm)(void *timer);                                                                        /* +0x0e4 (idx  57) */
    void (*_timer_done)(void *ptimer);                                                                         /* +0x0e8 (idx  58) */
    void (*_timer_setfn)(void *ptimer, void *pfunction, void *parg);                                           /* +0x0ec (idx  59) */
    void (*_timer_arm_us)(void *ptimer, uint32_t us, bool repeat);                                             /* +0x0f0 (idx  60) */
    void (*_wifi_reset_mac)(void);                                                                             /* +0x0f4 (idx  61) */
    void (*_wifi_clock_enable)(void);                                                                          /* +0x0f8 (idx  62) */
    void (*_wifi_clock_disable)(void);                                                                         /* +0x0fc (idx  63) */
    void (*_wifi_rtc_enable_iso)(void);                                                                        /* +0x100 (idx  64) */
    void (*_wifi_rtc_disable_iso)(void);                                                                       /* +0x104 (idx  65) */
    int64_t (*_esp_timer_get_time)(void);                                                                      /* +0x108 (idx  66) */
    int (*_nvs_set_i8)(uint32_t handle, const char *key, int8_t value);                                        /* +0x10c (idx  67) */
    int (*_nvs_get_i8)(uint32_t handle, const char *key, int8_t *out_value);                                   /* +0x110 (idx  68) */
    int (*_nvs_set_u8)(uint32_t handle, const char *key, uint8_t value);                                       /* +0x114 (idx  69) */
    int (*_nvs_get_u8)(uint32_t handle, const char *key, uint8_t *out_value);                                  /* +0x118 (idx  70) */
    int (*_nvs_set_u16)(uint32_t handle, const char *key, uint16_t value);                                     /* +0x11c (idx  71) */
    int (*_nvs_get_u16)(uint32_t handle, const char *key, uint16_t *out_value);                                /* +0x120 (idx  72) */
    int (*_nvs_open)(const char *name, unsigned int open_mode, uint32_t *out_handle);                          /* +0x124 (idx  73) */
    void (*_nvs_close)(uint32_t handle);                                                                       /* +0x128 (idx  74) */
    int (*_nvs_commit)(uint32_t handle);                                                                       /* +0x12c (idx  75) */
    int (*_nvs_set_blob)(uint32_t handle, const char *key, const void *value, size_t length);                  /* +0x130 (idx  76) */
    int (*_nvs_get_blob)(uint32_t handle, const char *key, void *out_value, size_t *length);                   /* +0x134 (idx  77) */
    int (*_nvs_erase_key)(uint32_t handle, const char *key);                                                   /* +0x138 (idx  78) */
    int (*_get_random)(uint8_t *buf, size_t len);                                                              /* +0x13c (idx  79) */
    int (*_get_time)(void *t);                                                                                 /* +0x140 (idx  80) */
    unsigned long (*_random)(void);                                                                            /* +0x144 (idx  81) */
    uint32_t (*_slowclk_cal_get)(void);                                                                        /* +0x148 (idx  82) */
    void (*_log_write)(unsigned int level, const char *tag, const char *format, ...);                          /* +0x14c (idx  83) */
    void (*_log_writev)(unsigned int level, const char *tag, const char *format, va_list args);                /* +0x150 (idx  84) */
    uint32_t (*_log_timestamp)(void);                                                                          /* +0x154 (idx  85) */
    void *(*_malloc_internal)(size_t size);                                                                    /* +0x158 (idx  86) */
    void *(*_realloc_internal)(void *ptr, size_t size);                                                        /* +0x15c (idx  87) */
    void *(*_calloc_internal)(size_t n, size_t size);                                                          /* +0x160 (idx  88) */
    void *(*_zalloc_internal)(size_t size);                                                                    /* +0x164 (idx  89) */
    void *(*_wifi_malloc)(size_t size);                                                                        /* +0x168 (idx  90) */
    void *(*_wifi_realloc)(void *ptr, size_t size);                                                            /* +0x16c (idx  91) */
    void *(*_wifi_calloc)(size_t n, size_t size);                                                              /* +0x170 (idx  92) */
    void *(*_wifi_zalloc)(size_t size);                                                                        /* +0x174 (idx  93) */
    void *(*_wifi_create_queue)(int queue_len, int item_size);                                                 /* +0x178 (idx  94) */
    void (*_wifi_delete_queue)(void *queue);                                                                   /* +0x17c (idx  95) */
    int (*_coex_init)(void);                                                                                   /* +0x180 (idx  96) */
    void (*_coex_deinit)(void);                                                                                /* +0x184 (idx  97) */
    int (*_coex_enable)(void);                                                                                 /* +0x188 (idx  98) */
    void (*_coex_disable)(void);                                                                               /* +0x18c (idx  99) */
    uint32_t (*_coex_status_get)(void);                                                                        /* +0x190 (idx 100) */
    void (*_coex_condition_set)(uint32_t type, bool dissatisfy);                                               /* +0x194 (idx 101) */
    int (*_coex_wifi_request)(uint32_t event, uint32_t latency, uint32_t duration);                            /* +0x198 (idx 102) */
    int (*_coex_wifi_release)(uint32_t event);                                                                 /* +0x19c (idx 103) */
    int (*_coex_wifi_channel_set)(uint8_t primary, uint8_t secondary);                                         /* +0x1a0 (idx 104) */
    int (*_coex_event_duration_get)(uint32_t event, uint32_t *duration);                                       /* +0x1a4 (idx 105) */
    int (*_coex_pti_get)(uint32_t event, uint8_t *pti);                                                        /* +0x1a8 (idx 106) */
    void (*_coex_schm_status_bit_clear)(uint32_t type, uint32_t status);                                       /* +0x1ac (idx 107) */
    void (*_coex_schm_status_bit_set)(uint32_t type, uint32_t status);                                         /* +0x1b0 (idx 108) */
    int (*_coex_schm_interval_set)(uint32_t interval);                                                         /* +0x1b4 (idx 109) */
    uint32_t (*_coex_schm_interval_get)(void);                                                                 /* +0x1b8 (idx 110) */
    uint8_t (*_coex_schm_curr_period_get)(void);                                                               /* +0x1bc (idx 111) */
    void *(*_coex_schm_curr_phase_get)(void);                                                                  /* +0x1c0 (idx 112) */
    int (*_coex_schm_process_restart)(void);                                                                   /* +0x1c4 (idx 113) */
    int (*_coex_schm_register_cb)(int, int (*cb)(int));                                                        /* +0x1c8 (idx 114) */
    int (*_coex_register_start_cb)(int (*cb)(void));                                                           /* +0x1cc (idx 115) */
    int (*_coex_schm_flexible_period_set)(uint8_t);                                                            /* +0x1d0 (idx 116) */
    uint8_t (*_coex_schm_flexible_period_get)(void);                                                           /* +0x1d4 (idx 117) */
    void *(*_coex_schm_get_phase_by_idx)(int);                                                                 /* +0x1d8 (idx 118) */
    int32_t _magic;                                                                                            /* +0x1dc (idx 119) */
};

_Static_assert(offsetof(struct wifi_osi_funcs, _env_is_chip) == 0x004, "_env_is_chip");
_Static_assert(offsetof(struct wifi_osi_funcs, _semphr_take) == 0x03c, "_semphr_take");
_Static_assert(offsetof(struct wifi_osi_funcs, _mutex_lock) == 0x054, "_mutex_lock");
_Static_assert(offsetof(struct wifi_osi_funcs, _mutex_unlock) == 0x058, "_mutex_unlock");
_Static_assert(offsetof(struct wifi_osi_funcs, _malloc) == 0x0ac, "_malloc");
_Static_assert(offsetof(struct wifi_osi_funcs, _free) == 0x0b0, "_free");
_Static_assert(offsetof(struct wifi_osi_funcs, _event_post) == 0x0b4, "_event_post");
_Static_assert(offsetof(struct wifi_osi_funcs, _phy_disable) == 0x0d0, "_phy_disable");
_Static_assert(offsetof(struct wifi_osi_funcs, _phy_enable) == 0x0d4, "_phy_enable");
_Static_assert(offsetof(struct wifi_osi_funcs, _timer_arm) == 0x0e0, "_timer_arm");
_Static_assert(offsetof(struct wifi_osi_funcs, _timer_disarm) == 0x0e4, "_timer_disarm");
_Static_assert(offsetof(struct wifi_osi_funcs, _timer_done) == 0x0e8, "_timer_done");
_Static_assert(offsetof(struct wifi_osi_funcs, _timer_setfn) == 0x0ec, "_timer_setfn");
_Static_assert(offsetof(struct wifi_osi_funcs, _timer_arm_us) == 0x0f0, "_timer_arm_us");
_Static_assert(offsetof(struct wifi_osi_funcs, _esp_timer_get_time) == 0x108, "_esp_timer_get_time");
_Static_assert(offsetof(struct wifi_osi_funcs, _nvs_open) == 0x124, "_nvs_open");
_Static_assert(offsetof(struct wifi_osi_funcs, _nvs_get_blob) == 0x134, "_nvs_get_blob");
_Static_assert(offsetof(struct wifi_osi_funcs, _get_random) == 0x13c, "_get_random");
_Static_assert(offsetof(struct wifi_osi_funcs, _log_write) == 0x14c, "_log_write");
_Static_assert(offsetof(struct wifi_osi_funcs, _wifi_malloc) == 0x168, "_wifi_malloc");
_Static_assert(offsetof(struct wifi_osi_funcs, _wifi_zalloc) == 0x174, "_wifi_zalloc");
_Static_assert(offsetof(struct wifi_osi_funcs, _coex_init) == 0x180, "_coex_init");
_Static_assert(offsetof(struct wifi_osi_funcs, _coex_schm_curr_period_get) == 0x1bc, "_coex_schm_curr_period_get");
_Static_assert(offsetof(struct wifi_osi_funcs, _magic) == 0x1dc, "_magic");
_Static_assert(sizeof(struct wifi_osi_funcs) == 0x1e0, "ESP32-C3 wifi_osi_funcs_t size");

extern struct wifi_osi_funcs *g_osi_funcs_p;

#endif
