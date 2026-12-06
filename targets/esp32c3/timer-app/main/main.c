/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <inttypes.h>
#include <stdio.h>

#include "esp_chip_info.h"
#include "esp_cpu.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/soc.h"
#include "soc/systimer_reg.h"

static uint64_t systimer_now_us(void)
{
    REG_WRITE(SYSTIMER_UNIT0_OP_REG, SYSTIMER_TIMER_UNIT0_UPDATE);
    while (!(REG_READ(SYSTIMER_UNIT0_OP_REG) & SYSTIMER_TIMER_UNIT0_VALUE_VALID)) {
    }

    // An interrupt can take another snapshot between the two word reads.
    uint32_t low;
    uint32_t high;
    do {
        low = REG_READ(SYSTIMER_UNIT0_VALUE_LO_REG);
        high = REG_READ(SYSTIMER_UNIT0_VALUE_HI_REG) & SYSTIMER_TIMER_UNIT0_VALUE_HI;
    } while (low != REG_READ(SYSTIMER_UNIT0_VALUE_LO_REG));

    // The ESP32-C3 and ESP32-S3 system timers both advance at 16 ticks per microsecond.
    return (((uint64_t)high << 32) | low) / 16;
}

void app_main(void)
{
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    for (;;) {
        uint64_t start = systimer_now_us();
        uint32_t cycles = esp_cpu_get_cycle_count();
        while (systimer_now_us() - start < 20000) {
            // Keep the core awake while comparing the cycle counter and timer.
        }
        cycles = esp_cpu_get_cycle_count() - cycles;
        uint64_t elapsed = systimer_now_us() - start;
        // Bracket the direct sample to account for time between reads.
        uint64_t before = esp_timer_get_time();
        uint64_t uptime = systimer_now_us();
        uint64_t after = esp_timer_get_time();
        printf("prime: model=%d revision=%u.%u cores=%u cycles/us=%.2f uptime_us=%" PRIu64
               " timer_check=%s\n",
               chip.model, chip.revision / 100, chip.revision % 100, chip.cores,
               (double)cycles / elapsed, uptime,
               before <= uptime && uptime <= after ? "pass" : "fail");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
}
