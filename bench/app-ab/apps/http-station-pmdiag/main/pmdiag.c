/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Counters on the station's beacon -> TIM -> wake path (ours image, linker --wrap).
 *   beacons   pm_rx_beacon_process calls; offch: g_pm.on_channel was 0 (TIM ignored);
 *             reset: the reset-timeout argument was set; notim: no TIM element
 *   uni/mc    pm_process_tim calls with the unicast (our AID's bit) / multicast argument set
 *   defer     pm_is_in_wifi_slice_threshold(.., 5000) returned 0 (the TIM wake is deferred)
 *   wake      pm_go_to_wake calls
 * plus g_pm state, aid, dtim_period, started and wake_deferred at the end of each second.
 * The wrappers live in IRAM like the bodies they wrap (.wifislprxiram), to keep the timing. */
#include <stdint.h>
#include <stdio.h>
#include "esp_attr.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "pp/pm.h"

extern uint32_t __real_pm_rx_beacon_process(const uint8_t *tim, uint32_t reset_timeout);
extern uint32_t __real_pm_process_tim(uint32_t unicast, uint32_t multicast);
extern uint64_t __real_pm_is_in_wifi_slice_threshold(uint64_t now, uint32_t threshold);
extern uint32_t __real_pm_go_to_wake(uint32_t a0, uint32_t a1);

static DRAM_ATTR volatile uint32_t s_beacons, s_offch, s_reset, s_notim, s_uni, s_mc, s_defer, s_wake;

IRAM_ATTR uint32_t __wrap_pm_rx_beacon_process(const uint8_t *tim, uint32_t reset_timeout)
{
    s_beacons++;
    if (((volatile struct pm *)&g_pm)->on_channel == 0) {
        s_offch++;
    }
    s_reset += reset_timeout != 0;
    s_notim += tim == 0;
    return __real_pm_rx_beacon_process(tim, reset_timeout);
}

IRAM_ATTR uint32_t __wrap_pm_process_tim(uint32_t unicast, uint32_t multicast)
{
    s_uni += unicast != 0;
    s_mc += multicast != 0;
    return __real_pm_process_tim(unicast, multicast);
}

IRAM_ATTR uint64_t __wrap_pm_is_in_wifi_slice_threshold(uint64_t now, uint32_t threshold)
{
    uint64_t result = __real_pm_is_in_wifi_slice_threshold(now, threshold);
    if (threshold == 5000 && (uint32_t)result == 0) {
        s_defer++;
    }
    return result;
}

IRAM_ATTR uint32_t __wrap_pm_go_to_wake(uint32_t a0, uint32_t a1)
{
    s_wake++;
    return __real_pm_go_to_wake(a0, a1);
}

static void report(void *arg)
{
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        uint32_t b = s_beacons, o = s_offch, r = s_reset, n = s_notim, u = s_uni, m = s_mc, d = s_defer, w = s_wake;
        s_beacons = s_offch = s_reset = s_notim = s_uni = s_mc = s_defer = s_wake = 0;
        volatile struct pm *pm = (volatile struct pm *)&g_pm;
        printf("APP pmdiag t=%lld b=%lu offch=%lu reset=%lu notim=%lu uni=%lu mc=%lu defer=%lu wake=%lu state=%u aid=%u "
               "dtim=%u started=%u deferred=%u\n", esp_timer_get_time() / 1000, (unsigned long)b, (unsigned long)o,
               (unsigned long)r, (unsigned long)n, (unsigned long)u, (unsigned long)m, (unsigned long)d,
               (unsigned long)w, pm->state, pm->aid, pm->dtim_period, pm->started, pm->wake_deferred);
    }
}

/* Start the reporter with the Wi-Fi stack: esp_wifi_start is wrapped too. */
extern int __real_esp_wifi_start(void);
int __wrap_esp_wifi_start(void)
{
    int err = __real_esp_wifi_start();
    static TaskHandle_t task;
    if (!task) {
        xTaskCreate(report, "pmdiag", 3072, NULL, 3, &task);
    }
    return err;
}
