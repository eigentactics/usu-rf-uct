/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
// Board coverage for ordinary apps (app-ab), without the cumulative diagnostic's probe.
//
// Linked when C3_COVERAGE is on and C3_RATE_PROBE is off (tools/leaf-campaign/integration.cmake).
// The instrumented sources (-finstrument-functions; coverage_sources.py C3_COVERAGE_ARCHIVES)
// record their first caller here. A low-priority task prints new entries every 2 s and the whole
// table every 60 s, each batch followed by a "COVER done" line, in the format coverage_report.py
// reads ("COVER fn=0x... caller=0x..."). Apps never finish, so the report takes every COVER line
// of the log and the last "done" line.
//
// Instrumented code runs from ISRs and with the flash cache disabled, so the hook and table are in
// IRAM/DRAM and a slot is claimed with interrupts masked, as in leaf-campaign/probe.c.
// app_main is wrapped (-Wl,--wrap=app_main) to start the dump task before the app runs.
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

#include "esp_attr.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define COVER_SLOTS 1024u
static DRAM_ATTR struct {
    uintptr_t function;
    uintptr_t caller;
} cover[COVER_SLOTS];
static DRAM_ATTR uint32_t cover_overflow;
static uint8_t printed[COVER_SLOTS];

__attribute__((no_instrument_function)) IRAM_ATTR void __cyg_profile_func_enter(void *function_ptr,
                                                                                 void *caller_ptr)
{
    uintptr_t function = (uintptr_t)function_ptr;
    uint32_t slot = (uint32_t)(function >> 1) * 2654435761u;
    for (uint32_t probe = 0; probe < COVER_SLOTS; probe++, slot++) {
        slot &= COVER_SLOTS - 1;
        uintptr_t seen = __atomic_load_n(&cover[slot].function, __ATOMIC_ACQUIRE);
        if (seen == 0) {
            unsigned long mstatus;
            __asm__ volatile("csrrci %0, mstatus, 8" : "=r"(mstatus));
            if (cover[slot].function == 0) {
                cover[slot].caller = (uintptr_t)caller_ptr;
                __atomic_store_n(&cover[slot].function, function, __ATOMIC_RELEASE);
            }
            __asm__ volatile("csrw mstatus, %0" ::"r"(mstatus));
            seen = cover[slot].function;
        }
        if (seen == function) {
            return;
        }
    }
    cover_overflow++;
}

__attribute__((no_instrument_function)) IRAM_ATTR void __cyg_profile_func_exit(void *function, void *caller)
{
    (void)function;
    (void)caller;
}

static void cover_dump(int all)
{
    unsigned functions = 0, fresh = 0;
    for (size_t i = 0; i < COVER_SLOTS; i++) {
        uintptr_t function = __atomic_load_n(&cover[i].function, __ATOMIC_ACQUIRE);
        if (!function) {
            continue;
        }
        functions++;
        if (all || !printed[i]) {
            printf("COVER fn=0x%08" PRIxPTR " caller=0x%08" PRIxPTR "\n", function, cover[i].caller);
            printed[i] = 1;
            fresh++;
        }
    }
    if (all || fresh) {
        printf("COVER done functions=%u overflow=%" PRIu32 "\n", functions, cover_overflow);
    }
}

static void cover_task(void *arg)
{
    (void)arg;
    for (unsigned tick = 1;; tick++) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        cover_dump(tick % 30 == 0);
    }
}

void __real_app_main(void);

void __wrap_app_main(void)
{
    xTaskCreate(cover_task, "c3cover", 3072, NULL, 1, NULL);
    __real_app_main();
}
