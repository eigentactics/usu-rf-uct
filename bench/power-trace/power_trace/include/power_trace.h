/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* power_trace: software proxies for ESP32-C3 radio energy (see bench/power-trace/README.md). */
#pragma once
#include <stdint.h>

/* Start the periodic "PWR" summary task (period in ms; 0 = no task, call power_trace_report). */
void power_trace_start(uint32_t period_ms);
/* Print one summary line now (counters since the previous report). */
void power_trace_report(void);
/* Print and clear the event ring ("PWREV" lines: t_us event arg). */
void power_trace_dump_events(void);
/* Also record every TX attempt in the event ring ("tx", arg = rate << 10 | airtime in 8 us units,
 * capped at 1023 = 8.18 ms). Off by default: under load it overwrites the power-transition events.
 * "tx_gain" events (arg = channel << 8 | highest per-rate target power in qdBm) mark power changes. */
void power_trace_tx_events(int on);
