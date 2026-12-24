/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
#pragma once
#include "heap_memory_layout.h"
#include <math.h>

// Hardware writes this SRAM bank directly. Exclude it from heap allocations.
#define BLOCK 0x3fca0000u
#define BANK (BLOCK + 0x10000u)
SOC_RESERVE_MEMORY_REGION(BLOCK, BANK + 0x10000, astra_adc);
extern char _heap_start[];
static volatile uint32_t *const bank = (volatile uint32_t *)BANK;
static unsigned samples, duration, done, setting;

static void adc_capture(unsigned count, unsigned tone)
{
    // Software-triggered RX snapshot as in get_rx_buffer1. Restore both
    // registers even on timeout. Never grant the MAC a live heap bank.
    volatile uint32_t *const select = (volatile uint32_t *)0x600c1020u;
    volatile uint32_t *const ctrl = (volatile uint32_t *)0x60033d5cu;
    const uint32_t original = *select, idle = *ctrl;
    if ((uintptr_t)_heap_start > BLOCK || (original & 15) || (idle >> 31) ||
        count > 8192 || !count)
        return;
    // The IQ byte lanes are consecutive, with six bits per selector.
    volatile uint32_t *const lanes = (volatile uint32_t *)0x60033d90u;
    const uint32_t prior_lanes = *lanes;
    unsigned iq = 0;
    for (unsigned i = 0; i < 4; ++i) iq |= i << (6 * i);
    *lanes = (prior_lanes & 0xff000000) | iq;
    *ctrl = count;
    *select = original | 10;
    if ((*select & 15) == 10) {
        setting = tone;
        samples = count;
        const unsigned t = esp_cpu_get_cycle_count();
        *ctrl |= (1u << 31);
        *ctrl |= (1u << 19);
        *ctrl &= ~(1u << 19);
        while (!(*ctrl & (1u << 18)) && esp_cpu_get_cycle_count() - t < 160 * 500) {}
        duration = esp_cpu_get_cycle_count() - t;
        if (*ctrl & (1u << 18)) done = READ32(0x60033d60u) & 0x7fff;
        *ctrl &= ~(1u << 31);
    }
    *select = original;
    *ctrl = idle;
    *lanes = prior_lanes;
}

static int signed10(unsigned v)
{
    return (int)((v & 1023) ^ 512) - 512;
}

// Return only statistics on the internal tone, never the IQ buffer.
// Count signed turns by crossings of the positive real axis. Also estimate
// cycles/sample from the argument of the lag-one complex autocorrelation.
static void adc_report(void)
{
    printf("ADC %u %u %u %u", setting, samples, done, duration);
    if (!samples || samples != done) {
        printf(" invalid\n");
        return;
    }
    int64_t energy = 0, re = 0, im = 0;
    unsigned unchanged = 0;
    int x = 0, y = 0, turns = 0, clips = 0, peak = 0;
    for (unsigned n = 0; n < samples; ++n) {
        uint32_t word = bank[n];
        if (word == 0xababababu) ++unchanged;
        int i = signed10(word), q = signed10(word >> 10);
        energy += i * i + q * q;
        if (n) {
            re += i * x + q * y;
            im += q * x - i * y;
            if (y <= 0 && q > 0 && x*q - i*y > 0) ++turns;
            if (y > 0 && q <= 0 && x*q - i*y < 0) --turns;
        }
        if (i == 511 || i == -512 || q == 511 || q == -512) ++clips;
        if (abs(i) > peak) peak = abs(i);
        if (abs(q) > peak) peak = abs(q);
        x = i;
        y = q;
    }
    if (unchanged) { printf(" incomplete\n"); return; }
    printf(" %d %d %d %.5f %.9f\n", turns, clips, peak,
           sqrt((double)energy/samples), atan2((double)im, (double)re) / (2 * M_PI));
}
