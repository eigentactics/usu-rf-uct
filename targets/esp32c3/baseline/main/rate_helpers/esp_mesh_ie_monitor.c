/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t mie_monitor_timer[20];
extern uint32_t mie_log_time_start;

extern uint32_t esp_wifi_vnd_mesh_get(uint8_t *ie, uint32_t *len);
extern void esp_mesh_ie_update_capacity(uint8_t *ie, uint32_t *len);

/* Keep the external memset call even when compiling with builtins enabled. */
extern void *mesh_monitor_memset(void *, int, size_t) __asm__("memset");

typedef void (*timer_arm_fn)(void *, uint32_t, bool);
typedef int64_t (*time_fn)(void);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_ie_monitor(void)
{
    struct {
        uint32_t len;
        uint8_t ie[58];
    } local;

    mesh_monitor_memset(local.ie, 0, sizeof local.ie);
    local.len = 0;
    uint32_t err = esp_wifi_vnd_mesh_get(local.ie, &local.len);

    if (err != 0) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            log_write_fn log_write = (log_write_fn)osi[83];
            if (log_write != NULL) {
                static const char tag[] = "mesh";
                uint32_t timestamp = ((log_timestamp_fn)osi[85])();

                log_write(1, tag,
                          "E (%d) %s: [%s,%d] esp_wifi_vnd_mesh_get() "
                          "failed, err:0x%x\n",
                          (int)timestamp, tag, "mesh_parent.c", 1727,
                          (unsigned)err);
            }
        }
    } else {
        esp_mesh_ie_update_capacity(local.ie, &local.len);
        (void)((time_fn)g_osi_funcs_p[66])();
        (void)*(volatile uint32_t *)&mie_log_time_start;

        /* Both outcomes of the original time comparison make this call. */
        (void)((time_fn)g_osi_funcs_p[66])();
    }

    ((timer_arm_fn)g_osi_funcs_p[56])(mie_monitor_timer, 30000, false);
    return 0;
}
