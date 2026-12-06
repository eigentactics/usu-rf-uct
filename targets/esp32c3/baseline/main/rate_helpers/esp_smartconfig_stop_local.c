/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern uint8_t SnifGlob[32];
extern uint8_t sc_sScanTime;
extern uint8_t sc_sScanTimeMax;
extern uint32_t g_channel_timer_init;
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern uint8_t TouchRestart_ht20_timer[20];
extern uint8_t TouchRestart_ht40_timer[20];
extern uint8_t KissRes_ht20_timer[20];
extern uint8_t channel_timer[20];
extern uint8_t restart_ht20_timer[20];
extern uint8_t restart_ht40_timer[20];

extern int esp_wifi_scan_stop(void);
extern int esp_wifi_clear_ap_list(void);
extern int esp_wifi_set_promiscuous(bool enabled);
extern int sc_printf(const char *format, ...);

extern void sc_free_sniffer_glob(void);
extern void TOUCH_Free_glob(void);
extern void TOUCH_Free_guide_glob(void);
extern void TOUCH_v2_free_glob(void);
extern void KISS_Free_guide_glob(void);
extern void KISS_Free_Glob_Trans(void);
extern void KISS_Free_Glob_Diret(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*osi_timer_fn)(void *);
typedef void (*osi_log_fn)(unsigned int, const char *, const char *, ...);
typedef uint32_t (*osi_timestamp_fn)(void);

enum {
    OSI_TIMER_DISARM = 228 / 4,
    OSI_TIMER_DONE = 232 / 4,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static void stop_warning(const char *format)
{
    void **osi = g_osi_funcs_p;
    if (osi == 0)
        return;

    osi_log_fn log_write = (osi_log_fn)osi[OSI_LOG_WRITE];
    if (log_write == 0)
        return;

    const char *tag = SC_TAG;
    int timestamp = (int)((osi_timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
    log_write(2, tag, format, timestamp, (const char *)SC_TAG);
}

static void report_wifi_error(int error, unsigned int line)
{
    if (error != 0)
        sc_printf("smartconfig errno %d@%s %u\n", error, "sc_sniffer.c", line);
}

static void timer_disarm(void *timer)
{
    ((osi_timer_fn)g_osi_funcs_p[OSI_TIMER_DISARM])(timer);
}

static void timer_done(void *timer)
{
    ((osi_timer_fn)g_osi_funcs_p[OSI_TIMER_DONE])(timer);
}

uint32_t esp_smartconfig_stop_local(void)
{
    volatile uint8_t *sniffer = SnifGlob;
    volatile alias_u16 *state = (volatile alias_u16 *)(SnifGlob + 16);

    if (*state == 0) {
        stop_warning("W (%d) %s: smartconfig never started\n");
        return 0;
    }
    if (sniffer[16] == 1) {
        stop_warning("W (%d) %s: smartconfig already stopped\n");
        return 0;
    }

    report_wifi_error(esp_wifi_scan_stop(), 646);
    report_wifi_error(esp_wifi_clear_ap_list(), 647);

    uint32_t mode = *(volatile alias_u32 *)(SnifGlob + 20);
    if (mode > 3)
        return 0;

    volatile uint8_t *scan_time = &sc_sScanTime;
    volatile uint8_t *scan_time_max = &sc_sScanTimeMax;

    if (mode >= 2)
        *scan_time = 1;
    *state = 1;
    sniffer[18] = 0;
    if (mode < 2)
        *scan_time = 1;

    void *first_timer = mode == 0 ? TouchRestart_ht20_timer :
                        mode == 3 ? restart_ht20_timer : KissRes_ht20_timer;
    osi_timer_fn first_disarm;
    if (mode < 2) {
        first_disarm = (osi_timer_fn)g_osi_funcs_p[OSI_TIMER_DISARM];
        *scan_time_max = 2;
    } else {
        *scan_time_max = 2;
        first_disarm = (osi_timer_fn)g_osi_funcs_p[OSI_TIMER_DISARM];
    }
    first_disarm(first_timer);

    if (mode == 3) {
        timer_disarm(channel_timer);
        timer_disarm(restart_ht40_timer);
        timer_done(first_timer);
        timer_done(channel_timer);
        timer_done(restart_ht40_timer);
    } else {
        if (mode != 1)
            timer_disarm(TouchRestart_ht40_timer);
        timer_done(first_timer);
        if (mode != 1)
            timer_done(TouchRestart_ht40_timer);
        timer_disarm(channel_timer);
        timer_done(channel_timer);
    }

    *(volatile unsigned char *)&g_channel_timer_init = 0;
    static const unsigned int promiscuous_error_line[] = {665, 685, 707, 730};
    report_wifi_error(esp_wifi_set_promiscuous(false),
                      promiscuous_error_line[mode]);

    switch (mode) {
    case 0:
        sc_free_sniffer_glob();
        TOUCH_Free_glob();
        TOUCH_Free_guide_glob();
        KISS_Free_guide_glob();
        break;
    case 1:
    case 2:
        KISS_Free_Glob_Trans();
        KISS_Free_Glob_Diret();
        KISS_Free_guide_glob();
        if (mode == 2)
            TOUCH_Free_glob();
        TOUCH_Free_guide_glob();
        sc_free_sniffer_glob();
        break;
    case 3:
        TOUCH_v2_free_glob();
        sc_free_sniffer_glob();
        break;
    }

    return 0;
}
