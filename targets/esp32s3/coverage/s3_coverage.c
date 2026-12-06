/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
// Board coverage for ESP32-S3 relinks with our libphy and libcoexist (build_radio.py --coverage).
//
// The S3 port of tools/rom-override/app_coverage.c. Our libphy/libcoexist sources are compiled with
// -finstrument-functions; each instrumented function records its first caller here. A low-priority
// task prints new entries every 2 s and the whole table every 60 s, each batch followed by a
// "COVER done" line, in the format coverage_report.py reads:
//   COVER fn=0x... caller=0x...
//
// Differences from the C3 version:
// - The S3 has two cores, so masking interrupts would not make a slot claim atomic. A slot is
//   claimed with a compare-and-swap on its function word (s32c1i, internal DRAM), and the caller
//   is written after the claim. A dump may print a slot whose caller is still 0; the next dump
//   prints it again in full.
// - The caller needs no fix-up. A windowed return address keeps the window increment in bits 31:30,
//   but GCC's -finstrument-functions call on Xtensa already replaces those bits with the instrumented
//   function's own top bits (`extui`/`src` before the call; checked on the pinned GCC 15.2), and
//   every S3 code address has 01 there.
//
// Instrumented code runs from ISRs and with the flash cache disabled, so the hook and the table
// are in IRAM and DRAM. app_main is wrapped (-Wl,--wrap=app_main) to start the dump task first.
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

#include "esp_attr.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define COVER_SLOTS 1024u
static DRAM_ATTR struct {
    uint32_t function;
    uint32_t caller;
} cover[COVER_SLOTS];
static DRAM_ATTR uint32_t cover_overflow;
static uint8_t printed[COVER_SLOTS];

__attribute__((no_instrument_function)) IRAM_ATTR void __cyg_profile_func_enter(void *function_ptr,
                                                                                 void *caller_ptr)
{
    uint32_t function = (uint32_t)(uintptr_t)function_ptr;
    uint32_t slot = (function >> 2) * 2654435761u;
    for (uint32_t probe = 0; probe < COVER_SLOTS; probe++, slot++) {
        slot &= COVER_SLOTS - 1;
        uint32_t seen = __atomic_load_n(&cover[slot].function, __ATOMIC_ACQUIRE);
        if (seen == 0) {
            uint32_t expected = 0;
            if (__atomic_compare_exchange_n(&cover[slot].function, &expected, function, false,
                                            __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {
                __atomic_store_n(&cover[slot].caller, (uint32_t)(uintptr_t)caller_ptr, __ATOMIC_RELEASE);
                return;
            }
            seen = expected;
        }
        if (seen == function) {
            return;
        }
    }
    __atomic_fetch_add(&cover_overflow, 1, __ATOMIC_RELAXED);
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
        uint32_t function = __atomic_load_n(&cover[i].function, __ATOMIC_ACQUIRE);
        uint32_t caller = __atomic_load_n(&cover[i].caller, __ATOMIC_ACQUIRE);
        if (!function) {
            continue;
        }
        functions++;
        if (all || (!printed[i] && caller)) {
            printf("COVER fn=0x%08" PRIx32 " caller=0x%08" PRIx32 "\n", function, caller);
            printed[i] = caller != 0;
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
    xTaskCreate(cover_task, "s3cover", 3072, NULL, 1, NULL);
    __real_app_main();
}
