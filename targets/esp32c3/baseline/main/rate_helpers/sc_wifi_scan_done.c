/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t SnifGlob[32];
extern uint8_t sc_sScanTime;
extern uint8_t sc_sScanTimeMax;
extern uint32_t g_SC_Select;
extern void *pAPListHead;
extern void *pAPListTral;
extern void *SC_TAG;
extern void *SC_EVENT;
extern void **g_osi_funcs_p;
extern uint8_t ET_Broadcast_bssid[6];
extern uint8_t ET_Multicast_bssid[6];
extern uint8_t channel_timer[20];
extern uint32_t g_channel_timer_init;

extern uint32_t sc_add_bss(void *);
extern uint32_t sc_system_init_done(uint32_t);
extern uint32_t sc_smartconfig_restart(uint32_t);
extern int sc_printf(const char *, ...);

typedef void (*rx_callback_t)(void *, int);
typedef void (*timer_callback_t)(void *);

extern void sc_PackCallback(void *, int);
extern void sc_channel_timer_cb(void *);
extern int esp_wifi_set_channel(uint8_t, int);
extern int esp_wifi_set_promiscuous(bool);
extern int esp_wifi_set_promiscuous_filter(const uint32_t *);
extern int esp_wifi_set_promiscuous_rx_cb(rx_callback_t);

/* Use the library calls even for the fixed six-byte operations. */
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int scan_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t word_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

static uint32_t load_word(const uint8_t *p)
{
    return *(const word_t *)p;
}

static void store_word(uint8_t *p, uint32_t value)
{
    *(word_t *)p = value;
}

static uint8_t *load_link(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_word(p);
}

static void store_link(uint8_t *p, const void *next)
{
    store_word(p, (uint32_t)(uintptr_t)next);
}

/* These return types retain the RV32 a0 value on paths that forward it. */
typedef uint32_t (*log_fn_t)(int, const char *, const char *, ...);
typedef uint32_t (*timestamp_fn_t)(void);
typedef uint32_t (*tick_fn_t)(uint32_t);
typedef uint32_t (*delay_fn_t)(uint32_t);
typedef void *(*calloc_fn_t)(size_t, size_t);
typedef void (*timer_op_fn_t)(void *);
typedef void (*timer_setfn_fn_t)(void *, timer_callback_t, void *);
typedef uint32_t (*event_wait_fn_t)(void *, uint32_t, int, int, uint32_t);

static const char source_file[] = "sc_sniffer.c";
static const char error_format[] = "smartconfig errno %d@%s %u\n";

static uint32_t log_info(uint32_t a0, const char *format)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[83] != NULL) {
        log_fn_t log = (log_fn_t)osi[83];
        const char *tag = SC_TAG;
        uint32_t timestamp = ((timestamp_fn_t)osi[85])();
        return log(3, tag, format, timestamp, SC_TAG);
    }
    return a0;
}

static void log_scan_status(uint32_t status)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[83] != NULL) {
        log_fn_t log = (log_fn_t)osi[83];
        const char *tag = SC_TAG;
        uint32_t timestamp = ((timestamp_fn_t)osi[85])();
        log(3, tag, "I (%d) %s: scan status %d\n",
            timestamp, SC_TAG, status);
    }
}

static void log_alloc_error(int line)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[83] != NULL) {
        log_fn_t log = (log_fn_t)osi[83];
        const char *tag = SC_TAG;
        uint32_t timestamp = ((timestamp_fn_t)osi[85])();
        log(1, tag, "E (%d) %s: malloc Err %s %d\n",
            timestamp, SC_TAG, source_file, line);
    }
}

static uint32_t insert_special_bss(uint8_t *node, const uint8_t *bssid)
{
    void *copy_result = scan_memcpy(node, bssid, 6);
    uint8_t *head = pAPListHead;
    store_link(node + 88, load_link(head + 88));
    store_link(head + 88, node);

    const uint8_t *next = load_link(node + 88);
    if (next != NULL) {
        node[84] = next[84];
        node[46] = next[46];
    }
    return (uint32_t)(uintptr_t)copy_result;
}

static void log_wifi_error(int error, unsigned int line)
{
    if (error != 0)
        sc_printf(error_format, error, source_file, line);
}

uint32_t sc_wifi_scan_done(uint32_t first, uint32_t status)
{
    uint32_t a0 = first;

    if (sc_sScanTime == 1) {
        store_word(SnifGlob + 12, 0);
        store_word(SnifGlob + 8, 0);
        *(halfword_t *)SnifGlob = 0x0101;
    }

    if (SnifGlob[16] == 1)
        return a0;

    if (status != 0) {
        log_scan_status(status);
        void **osi = g_osi_funcs_p;
        delay_fn_t delay = (delay_fn_t)osi[39];
        uint32_t ticks = ((tick_fn_t)osi[40])(50);
        return sc_system_init_done(delay(ticks));
    }

    bool added = false;
    uint8_t *record = (uint8_t *)(uintptr_t)first;
    uint8_t scan_time;

    for (;;) {
        scan_time = sc_sScanTime;
        if (record == NULL)
            break;

        if (record[43] != 0 && (int8_t)record[45] >= -84) {
            if (scan_time == 1) {
                a0 = sc_add_bss(record);
                if (a0 != 0)
                    return a0;
            } else {
                uint8_t *head = pAPListHead;
                uint8_t *node = load_link(head + 88);
                pAPListTral = head;

                while (node != NULL) {
                    a0 = (uint32_t)scan_memcmp(record + 4, node, 6);
                    if (a0 == 0)
                        break;
                    pAPListTral = node;
                    node = load_link(node + 88);
                }

                if (node == NULL) {
                    a0 = sc_add_bss(record);
                    if (a0 != 0)
                        return a0;
                    added = true;
                }
            }
        }

        record = load_link(record);
    }

    if (added)
        ++sc_sScanTimeMax;

    if ((scan_time < sc_sScanTimeMax && scan_time <= 1) ||
        load_link((const uint8_t *)pAPListHead + 88) == NULL) {
        sc_sScanTime = (uint8_t)(scan_time + 1);
        return sc_system_init_done(a0);
    }

    sc_sScanTime = 1;
    sc_sScanTimeMax = 2;

    if (g_SC_Select != 3) {
        uint8_t *node = ((calloc_fn_t)g_osi_funcs_p[92])(92, 1);
        if (node == NULL) {
            log_alloc_error(458);
            return sc_smartconfig_restart(0);
        }
        insert_special_bss(node, ET_Broadcast_bssid);

        node = ((calloc_fn_t)g_osi_funcs_p[92])(92, 1);
        if (node == NULL) {
            log_alloc_error(474);
            return sc_smartconfig_restart(0);
        }
        a0 = insert_special_bss(node, ET_Multicast_bssid);
    }

    uint32_t channels = load_word(SnifGlob + 8) & UINT32_C(0x7ffe);
    store_word(SnifGlob + 8, channels);
    store_word(SnifGlob + 12, 0);

    if (channels == 0) {
        a0 = log_info(a0, "I (%d) %s: return to scan\n");
        return sc_system_init_done(a0);
    }

    uint8_t count = 0;
    do {
        ++count;
        channels &= channels - 1;
    } while (channels != 0);

    uint8_t primary = SnifGlob[1];
    SnifGlob[26] = count;
    log_wifi_error(esp_wifi_set_channel(primary, 0), 504);
    log_wifi_error(esp_wifi_set_promiscuous(false), 505);

    uint32_t filter = 12;
    log_wifi_error(esp_wifi_set_promiscuous_filter(&filter), 509);
    log_wifi_error(esp_wifi_set_promiscuous_rx_cb(sc_PackCallback), 510);
    log_wifi_error(esp_wifi_set_promiscuous(true), 511);

    ((timer_op_fn_t)g_osi_funcs_p[57])(channel_timer);
    ((timer_op_fn_t)g_osi_funcs_p[58])(channel_timer);
    ((timer_setfn_fn_t)g_osi_funcs_p[59])(channel_timer,
                                        sc_channel_timer_cb, NULL);
    *(uint8_t *)&g_channel_timer_init = 1;
    sc_channel_timer_cb(NULL);

    log_info(0, "I (%d) %s: Start to find channel...\n");

    return ((event_wait_fn_t)g_osi_funcs_p[45])(SC_EVENT, 0, 0, 0, UINT32_MAX);
}
