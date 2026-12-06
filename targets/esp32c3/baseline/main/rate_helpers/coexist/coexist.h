/*
 * Shared state and prototypes for the reconstructed libcoexist.a (ESP32-C3).
 *
 * Evidence: ESP-IDF v6.1.1 components/esp_coex/include (esp_coexist.h,
 * private/esp_coexist_internal.h, private/esp_coexist_adapter.h,
 * private/esp_coexist_debug.h), esp_rom/esp32c3/ld/esp32c3.rom.ld, the
 * symbol sizes in the retail objects, and analysis/structmap.py on the
 * retail archive. Unknown ranges stay reserved_<offset>.
 */
#ifndef COEXIST_COEXIST_H
#define COEXIST_COEXIST_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* esp_err_t codes, token-identical to ESP-IDF esp_common/include/esp_err.h. */
#define ESP_OK          0
#define ESP_FAIL        -1
#define ESP_ERR_NO_MEM              0x101
#define ESP_ERR_INVALID_ARG         0x102
#define ESP_ERR_INVALID_STATE       0x103

/* ---- Adapter table: *g_coa_funcs_p (coex_adapter_funcs_t, ESP32-C3) ---- */

#define COEX_ADAPTER_VERSION 0x00000002
#define COEX_ADAPTER_MAGIC 0xDEADBEAF
#define COEX_ADAPTER_FUNCS_TIME_BLOCKING 0xffffffff

/* esp_coexist_adapter.h, without the ESP32-only and ESP32-C2-only members. */
struct coex_adapter_funcs {
    int32_t _version;
    void (*_task_yield_from_isr)(void);
    void *(*_semphr_create)(uint32_t max, uint32_t init);
    void (*_semphr_delete)(void *semphr);
    int32_t (*_semphr_take_from_isr)(void *semphr, void *hptw);
    int32_t (*_semphr_give_from_isr)(void *semphr, void *hptw);
    int32_t (*_semphr_take)(void *semphr, uint32_t block_time_tick);
    int32_t (*_semphr_give)(void *semphr);
    int (*_is_in_isr)(void);
    void *(*_malloc_internal)(size_t size);
    void (*_free)(void *p);
    int64_t (*_esp_timer_get_time)(void);
    bool (*_env_is_chip)(void);
    void (*_timer_disarm)(void *timer);
    void (*_timer_done)(void *ptimer);
    void (*_timer_setfn)(void *ptimer, void *pfunction, void *parg);
    void (*_timer_arm_us)(void *ptimer, uint32_t us, bool repeat);
    int (*_debug_matrix_init)(int event, int signal, bool rev);
    int (*_xtal_freq_get)(void);
    int32_t _magic;
};

_Static_assert(offsetof(struct coex_adapter_funcs, _task_yield_from_isr) == 0x04, "_task_yield_from_isr");
_Static_assert(offsetof(struct coex_adapter_funcs, _semphr_create) == 0x08, "_semphr_create");
_Static_assert(offsetof(struct coex_adapter_funcs, _semphr_delete) == 0x0c, "_semphr_delete");
_Static_assert(offsetof(struct coex_adapter_funcs, _semphr_take_from_isr) == 0x10, "_semphr_take_from_isr");
_Static_assert(offsetof(struct coex_adapter_funcs, _semphr_give_from_isr) == 0x14, "_semphr_give_from_isr");
_Static_assert(offsetof(struct coex_adapter_funcs, _semphr_take) == 0x18, "_semphr_take");
_Static_assert(offsetof(struct coex_adapter_funcs, _semphr_give) == 0x1c, "_semphr_give");
_Static_assert(offsetof(struct coex_adapter_funcs, _is_in_isr) == 0x20, "_is_in_isr");
_Static_assert(offsetof(struct coex_adapter_funcs, _malloc_internal) == 0x24, "_malloc_internal");
_Static_assert(offsetof(struct coex_adapter_funcs, _free) == 0x28, "_free");
_Static_assert(offsetof(struct coex_adapter_funcs, _esp_timer_get_time) == 0x2c, "_esp_timer_get_time");
_Static_assert(offsetof(struct coex_adapter_funcs, _timer_disarm) == 0x34, "_timer_disarm");
_Static_assert(offsetof(struct coex_adapter_funcs, _timer_done) == 0x38, "_timer_done");
_Static_assert(offsetof(struct coex_adapter_funcs, _timer_setfn) == 0x3c, "_timer_setfn");
_Static_assert(offsetof(struct coex_adapter_funcs, _timer_arm_us) == 0x40, "_timer_arm_us");
_Static_assert(offsetof(struct coex_adapter_funcs, _debug_matrix_init) == 0x44, "_debug_matrix_init");
_Static_assert(offsetof(struct coex_adapter_funcs, _magic) == 0x4c, "_magic");
_Static_assert(sizeof(struct coex_adapter_funcs) == 0x50, "coex_adapter_funcs_t");

/* ROM data pointer (esp32c3.rom.ld), set by esp_coex_adapter_register(). */
extern struct coex_adapter_funcs *g_coa_funcs_p;

/*
 * Log timestamp: the retail code passes the low word of
 * _esp_timer_get_time() as the "[%u]" argument of coexist_printf().
 */
#define COEX_LOG_TIME() ((uint32_t)g_coa_funcs_p->_esp_timer_get_time())

int coexist_printf(const char *format, ...);

/* ---- coexist_core.o state ---- */

/* coex_env (retail .bss symbol, 16 bytes). */
struct coex_env {
    void *semphr;          /* created by coex_core_pre_init, taken by coex_core_lock */
    uint32_t status;       /* coex_core_status_get; 1 while enabled (coex_is_running) */
    uint8_t reserved_8[4];
    int (*start_cb)(void); /* coex_register_start_cb, called by coex_core_enable */
};

_Static_assert(offsetof(struct coex_env, status) == 4, "status");
_Static_assert(offsetof(struct coex_env, start_cb) == 12, "start_cb");
_Static_assert(sizeof(struct coex_env) == 16, "retail coex_env size");

extern struct coex_env coex_env;
extern uint8_t coex_enabled_ref;

/* Highest event index accepted by coex_core_pti_set(). */
#define COEX_EVENT_MAX 42
/* Event used by phy_acquire_grant_protect()/phy_release_grant_protect(). */
#define COEX_EVENT_PHY_GRANT_PROTECT 42
/* Event priorities are 4-bit fields in the hardware timer word. */
#define COEX_PTI_MAX 15
/* coex_core_timer_idx_get() for an event without a hardware timer. */
#define COEX_TIMER_IDX_NONE 0xff

/* coex_pti_tab (retail symbol, 43 bytes): PTI per event 0..42. */
extern uint8_t coex_pti_tab[COEX_EVENT_MAX + 1];

/* g_coex_param (retail .data symbol, 20 bytes). */
struct coex_param {
    /* coex_core_event_duration_get() for events 4, 7, 9, 39, 40 in order. */
    uint32_t event_duration[5];
};

_Static_assert(sizeof(struct coex_param) == 20, "retail g_coex_param size");

extern struct coex_param g_coex_param;

/* Requester passed as the first coex_core_request()/release() argument. */
enum coex_requester {
    COEX_REQUESTER_BT = 0,   /* coex_bt_request */
    COEX_REQUESTER_WIFI = 1, /* coex_wifi_request */
    COEX_REQUESTER_PHY = 2,  /* phy_acquire_grant_protect */
};

/* coexist_funcs (ROM pointer): 12-entry table built by coex_rom_osi_funcs_init(). */
struct coexist_funcs {
    void *core_pti_get;
    void *core_timer_idx_get;
    void *core_request;
    void *core_release;
    void *core_ble_conn_dyn_prio_get;
    void *core_event_duration_get;
    void *core_status_get;
    void *hw_timer_set;
    void *hw_timer_enable;
    void *hw_timer_disable;
    void *schm_lock;
    void *schm_unlock;
};

_Static_assert(sizeof(struct coexist_funcs) == 48, "coex_rom_osi_funcs_init allocates 48 bytes");

extern struct coexist_funcs *coexist_funcs;

/* ---- coexist_scheme.o state ---- */

/* Status type index (coex_schm_st_type_t, esp_coexist_internal.h). */
enum coex_schm_st_type {
    COEX_SCHM_ST_TYPE_WIFI = 0,
    COEX_SCHM_ST_TYPE_BLE,
    COEX_SCHM_ST_TYPE_BT,
    COEX_SCHM_ST_TYPE_EXTERNAL_COEX,
    COEX_SCHM_ST_TYPE_I154,
};

/* coex_schm_callback_type_t (esp_coexist_internal.h). */
enum coex_schm_callback_type {
    COEX_SCHM_CALLBACK_TYPE_WIFI = 0,
    COEX_SCHM_CALLBACK_TYPE_BT,
    COEX_SCHM_CALLBACK_TYPE_I154,
};

/*
 * One phase of a scheme table (coex_schm_* weak tables in coexist_scheme.o,
 * sizes 2 + 4n). coex_schm_change_phase() multiplies the period, interval
 * and duration_ratio for the phase timer, calls the Wi-Fi callback when
 * wifi is set and the BT callback when either bt byte is set.
 */
struct coex_schm_phase {
    uint8_t duration_ratio;
    uint8_t wifi;
    uint8_t bt[2];
};

struct coex_schm_scheme {
    uint8_t phase_num;   /* phases in the table */
    uint8_t period;      /* coex_schm_curr_period_get() */
    struct coex_schm_phase phase[];
};

typedef void (*coex_schm_phase_cb_t)(uint32_t arg);

/* coex_schm_env (retail .data symbol, 64 bytes). */
struct coex_schm_env {
    const struct coex_schm_scheme *scheme; /* 0x00: set by coex_schm_init/status_change */
    uint8_t phase_idx;                     /* 0x04: coex_schm_curr_phase_idx_get/set */
    uint8_t reserved_5;
    /* 0x06..0x0b: status bits, indexed by enum coex_schm_st_type 0..2. */
    uint16_t wifi_status;
    uint16_t ble_status;
    uint16_t bt_status;
    uint32_t interval;                     /* 0x0c: coex_schm_interval_get/set */
    void *semphr;                          /* 0x10: coex_schm_lock/unlock */
    coex_schm_phase_cb_t bt_cb;            /* 0x14: COEX_SCHM_CALLBACK_TYPE_BT */
    uint8_t wifi_channel_primary;          /* 0x18: coex_wifi_channel_get/set */
    uint8_t wifi_channel_secondary;        /* 0x19 */
    uint8_t reserved_1a[2];
    void (*wifi_channel_change_cb)(uint8_t primary, uint8_t secondary); /* 0x1c */
    uint8_t timer[20];                     /* 0x20: ets timer for _timer_setfn/arm/disarm/done */
    coex_schm_phase_cb_t wifi_cb;          /* 0x34: COEX_SCHM_CALLBACK_TYPE_WIFI */
    uint16_t external_coex_status;         /* 0x38: COEX_SCHM_ST_TYPE_EXTERNAL_COEX */
    uint8_t flexible_period;               /* 0x3a: coex_schm_flexible_period_get/set */
    uint8_t reserved_3b;
    uint16_t i154_status;                  /* 0x3c: COEX_SCHM_ST_TYPE_I154 */
    uint8_t reserved_3e[2];
};

_Static_assert(offsetof(struct coex_schm_env, phase_idx) == 0x04, "phase_idx");
_Static_assert(offsetof(struct coex_schm_env, wifi_status) == 0x06, "wifi_status");
_Static_assert(offsetof(struct coex_schm_env, ble_status) == 0x08, "ble_status");
_Static_assert(offsetof(struct coex_schm_env, bt_status) == 0x0a, "bt_status");
_Static_assert(offsetof(struct coex_schm_env, interval) == 0x0c, "interval");
_Static_assert(offsetof(struct coex_schm_env, semphr) == 0x10, "semphr");
_Static_assert(offsetof(struct coex_schm_env, bt_cb) == 0x14, "bt_cb");
_Static_assert(offsetof(struct coex_schm_env, wifi_channel_primary) == 0x18, "wifi_channel_primary");
_Static_assert(offsetof(struct coex_schm_env, wifi_channel_secondary) == 0x19, "wifi_channel_secondary");
_Static_assert(offsetof(struct coex_schm_env, wifi_channel_change_cb) == 0x1c, "wifi_channel_change_cb");
_Static_assert(offsetof(struct coex_schm_env, timer) == 0x20, "timer");
_Static_assert(offsetof(struct coex_schm_env, wifi_cb) == 0x34, "wifi_cb");
_Static_assert(offsetof(struct coex_schm_env, external_coex_status) == 0x38, "external_coex_status");
_Static_assert(offsetof(struct coex_schm_env, flexible_period) == 0x3a, "flexible_period");
_Static_assert(offsetof(struct coex_schm_env, i154_status) == 0x3c, "i154_status");
_Static_assert(sizeof(struct coex_schm_env) == 64, "retail coex_schm_env size");

extern struct coex_schm_env coex_schm_env;

/* Status bits accepted by esp_coex_status_bit_set/clear (esp_coexist.h). */
#define ESP_COEX_BLE_ST_MESH_CONFIG 0x08
#define ESP_COEX_BLE_ST_MESH_TRAFFIC 0x10
#define ESP_COEX_BLE_ST_MESH_STANDBY 0x20
#define ESP_COEX_BT_ST_A2DP_STREAMING 0x10
#define ESP_COEX_BT_ST_A2DP_PAUSED 0x20
/* The only 802.15.4 status bit the retail API accepts. */
#define COEX_I154_ST_BIT 0x01

/* coex_version_t (esp_coexist_adapter.h). */
struct coex_version {
    uint8_t major;
    uint8_t minor;
    uint8_t patch;
};

/* Wi-Fi status value with which a scheme may loop (see coex_schm_change_phase). */
#define COEX_SCHM_WIFI_ST_LOOP 64

/*
 * Coexist hardware registers, named after the retail accessors that touch
 * them (no public ESP32-C3 register header covers this block).
 */
#define COEX_HW_BASE 0x60035000u
#define COEX_HW_TIME_REG (COEX_HW_BASE + 0x000)          /* read as "now" by coex_hw_timer_set */
#define COEX_HW_EXT_COEX_CTRL_REG (COEX_HW_BASE + 0x084) /* bit 0: hal_enable/disable_extern_coex */
#define COEX_HW_WAIT_TIME0_REG (COEX_HW_BASE + 0x098)    /* hal_coex_set_wait_time, bits 31:16 */
#define COEX_HW_WAIT_TIME1_REG (COEX_HW_BASE + 0x09c)
#define COEX_HW_EXT_GPIO_REG (COEX_HW_BASE + 0x0a4)      /* bits 2:0: hal_set_extern_coex_gpio */
#define COEX_HW_TIMER_CTRL_REG(idx) (COEX_HW_BASE + 0x0a8 + 8u * (idx))
#define COEX_HW_TIMER_DEADLINE_REG(idx) (COEX_HW_TIMER_CTRL_REG(idx) + 4u)
#define COEX_HW_EXT_PTI_REG (COEX_HW_BASE + 0x120)       /* seven 4-bit PTI fields: hal_set/clr_extern_pti */

/* Timer control word fields (coex_hw_timer_*). */
#define COEX_HW_TIMER_ENABLE 0x80000000u     /* coex_hw_timer_enable/disable */
#define COEX_HW_TIMER_BT 0x40000000u         /* set for COEX_REQUESTER_BT, clear otherwise */
#define COEX_HW_TIMER_FORCE 0x10000000u      /* coex_hw_timer_force/unforce */
#define COEX_HW_TIMER_PTI_SHIFT 24
#define COEX_HW_TIMER_PTI_MASK 0x0f000000u
#define COEX_HW_TIMER_DURATION_MASK 0x00ffffffu

/* Wi-Fi MAC register whose bit 26 hal_enable_extern_coex clears and hal_disable_extern_coex sets. */
#define COEX_WIFI_MAC_EXT_COEX_REG 0x60033c6cu
#define COEX_WIFI_MAC_EXT_COEX_OFF 0x04000000u

#define COEX_REG(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

/* ---- coexist globals (coex_w45_data.c) ---- */

/* coex_set_lpclk_source_callback_t (esp_coexist_internal.h; esp_err_t is int). */
typedef int (*coex_set_lpclk_source_callback_t)(void);
/* coex_wifi_register_update_lpclk_callback(), called by coex_update_lpclk_interval(). */
extern coex_set_lpclk_source_callback_t s_set_lpclk_source_cb;

/* coex_set_gpio_debug_cb(), called by coex_dbg_output() (esp_coexist_debug.h). */
typedef void (*coex_gpio_debug_cb_t)(int event, int sig);
extern coex_gpio_debug_cb_t s_coex_gpio_debug_cb;

/* external_coex_wire_t (esp_coexist.h): esp_coex_external_set/get_wire_type(). */
extern uint32_t g_external_coex_wire_type;

/* coex_dbg_set_log_level(). */
extern uint32_t coex_log_level;

/* ---- coexist_core.o ---- */
int coex_core_lock(void);
void coex_core_unlock_isra_0(void) __asm__("coex_core_unlock.isra.0");
int coex_core_init(void);
int coex_core_deinit(void);
int coex_core_pre_init(void);
int coex_core_enable(void);
int coex_core_disable(void);
uint32_t coex_core_status_get(void);
int coex_core_pti_get(uint32_t event, uint8_t *pti);
int coex_core_pti_set(uint32_t event, uint32_t pti);
uint32_t coex_core_timer_idx_get(uint32_t event);
int coex_core_request(uint32_t requester, uint32_t event, uint32_t latency, uint32_t duration);
int coex_core_release(uint32_t requester, uint32_t event);
int coex_core_event_duration_get(uint32_t event, uint32_t *duration);
int coex_core_register_start_cb(int (*cb)(void));

/* ---- coexist_hw.o ---- */
void coex_hw_timer_set(uint32_t idx, uint32_t requester, uint32_t pti,
                       uint32_t latency, uint32_t duration);
void coex_hw_timer_enable(uint32_t idx);
void coex_hw_timer_disable(uint32_t idx);
void coex_hw_timer_force(uint32_t idx);
void coex_hw_timer_unforce(uint32_t idx);
int coex_hw_debug_matrix_config(int event);
int coex_hw_debug_matrix_init(void);

/* ---- coexist_dbg.o ---- */
void coex_dbg_output(uint32_t event, uint32_t sig);
void coex_set_gpio_debug_cb(coex_gpio_debug_cb_t cb);
void coex_dbg_set_log_level(uint32_t level);
int coex_gpio_debug_max_event_get(void);

/* ---- coexist_param.o ---- */
void coex_rom_data_init(void);
int coex_rom_osi_funcs_init(void);
void coex_rom_osi_funcs_deinit(void);

/* ---- coexist_scheme.o ---- */
int coex_schm_init(void);
void coex_schm_deinit(void);
int coex_schm_lock(void);
int coex_schm_unlock(void);
int coex_schm_is_loop_allowed(void);
uint32_t coex_schm_status_bitmap_get(void);
int coex_schm_change_phase(uint32_t restart);
int coex_schm_status_change(void);
void coex_schm_status_bit_set(uint32_t type, uint32_t status);
void coex_schm_status_bit_clear(uint32_t type, uint32_t status);
void coex_schm_timeout_process(void *arg);

/* ---- external_coex.o / hal_external_coexist.o ---- */
int ic_set_extern_coex(uint32_t level1, uint32_t level2, uint32_t level3);
void ic_stop_extern_coex(void);
void hal_set_extern_coex_gpio(uint32_t gpio);
void hal_set_extern_pti(uint32_t pti0, uint32_t pti1, uint32_t pti2,
                        uint32_t pti3, uint32_t pti4, uint32_t pti5);
void hal_clr_extern_pti(void);
void hal_coex_set_wait_time(uint32_t first, uint32_t second);
void hal_enable_extern_coex(void);
void hal_disable_extern_coex(void);

#endif
