/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t SnifGlob[32];
extern void *SC_TAG;
extern void **g_osi_funcs_p;

extern int esp_wifi_scan_stop(void);
extern void sc_wifi_scan_done(void);
extern int esp_wifi_promiscuous_scan_start(void *, void (*)(void));
extern int sc_printf(const char *, ...);

/* Use a non-builtin C name to retain the external memset call. */
extern void *sc_init_memset(void *, int, size_t) __asm__("memset");

/* Tail jumps preserve the hooks' raw ABI return in a0. */
static __attribute__((naked, noinline, used))
uint32_t sc_init_timestamp(int scan_result, const char *tag, void *hook)
{
    __asm__("jr a2");
}

static __attribute__((naked, noinline, used))
uint32_t sc_init_log(int level, const char *tag, const char *format,
                     uint32_t timestamp, const char *format_tag,
                     int scan_result, void *hook)
{
    __asm__("jr a6");
}

static __attribute__((noinline, used))
uint32_t sc_system_init_done_impl(uint32_t entry_a0)
{
    if (SnifGlob[16] == 1)
        return entry_a0;

    int result = esp_wifi_scan_stop();
    if (result != 0)
        sc_printf("smartconfig errno %d@%s %u\n",
                  result, "sc_sniffer.c", 535u);

    _Alignas(4) uint8_t scan_config[44];
    sc_init_memset(scan_config, 0, sizeof scan_config);
    scan_config[9] = 1;

    result = esp_wifi_promiscuous_scan_start(scan_config, sc_wifi_scan_done);
    if (result == 0)
        return 0;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return (uint32_t)result;

    void *log_hook = osi[83];
    if (log_hook == NULL)
        return (uint32_t)result;

    const char *tag = SC_TAG;
    uint32_t timestamp = sc_init_timestamp(result, tag, osi[85]);
    return sc_init_log(1, tag, "E (%d) %s: promis scan ret %d\n",
                       timestamp, SC_TAG, result, log_hook);
}

__attribute__((naked))
uint32_t sc_system_init_done(void)
{
    /* The original early return leaves the incoming a0 untouched. */
    __asm__("tail sc_system_init_done_impl");
}
