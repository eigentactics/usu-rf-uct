/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Two profilers for the http-station load, in either image (retail or ours).
 *
 * CONFIG_APP_PROF_WRAP: inclusive CPU cycles per call of each symbol in prof_list.h (linker
 * --wrap; the list is C3_PROF_SYMBOLS in CMakeLists.txt). --wrap redirects references from
 * other objects only: in the retail image a call between two functions of the same archive
 * member (pp.o -> pp.o) bypasses the wrapper, so compare cycles per call, and read the call
 * counts as a check of which edges were seen. In ours nearly every function is its own object.
 *
 * CONFIG_APP_PROF_SAMPLE: a statistical (self-time) profiler that sees every function, the
 * Wi-Fi ISR and ppTask included. A gptimer alarm at interrupt level 3 reads mepc, the PC it
 * interrupted, every CONFIG_APP_PROF_SAMPLE_PERIOD_US. The Wi-Fi interrupt is level 1, so its
 * handler is sampled too. Critical sections (threshold RVHAL_EXCM_LEVEL = 4) mask the sampler:
 * a sample due inside one lands on the first instruction after the threshold is lowered,
 * in both images alike. PCs are counted in an open-addressed table keyed on pc >> 2.
 *
 * Both run from IRAM. GET /stats prints the totals before esp_wifi_statis_dump's own output and
 * resets them; the sampler starts when httpd_start runs (after the first IP). */
#include <stdint.h>
#include <stdio.h>
#include "esp_attr.h"
#include "esp_cpu.h"
#include "esp_err.h"
#include "sdkconfig.h"
#include "prof_list.h"

struct prof { const char *name; uint32_t calls; uint64_t cycles; uint32_t max; };

enum {
#define X(n) P_##n,
    PROF_LIST(X)
#undef X
    P_COUNT
};
static DRAM_ATTR struct prof profs[P_COUNT + 1] = {
#define X(n) [P_##n] = {#n, 0, 0, 0},
    PROF_LIST(X)
#undef X
};

#define X(n) \
    extern uint32_t __real_##n(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t); \
    IRAM_ATTR uint32_t __wrap_##n(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, \
                                  uint32_t a4, uint32_t a5, uint32_t a6, uint32_t a7) \
    { \
        uint32_t t0 = esp_cpu_get_cycle_count(); \
        uint32_t r = __real_##n(a0, a1, a2, a3, a4, a5, a6, a7); \
        uint32_t dt = esp_cpu_get_cycle_count() - t0; \
        struct prof *p = &profs[P_##n]; \
        p->calls++; p->cycles += dt; if (dt > p->max) p->max = dt; \
        return r; \
    }
PROF_LIST(X)
#undef X

#if CONFIG_APP_PROF_SAMPLE
#include "driver/gptimer.h"

#define SAMPLE_SLOTS 8192u      /* power of two; 64 KiB of DRAM */
static uint32_t s_keys[SAMPLE_SLOTS];  /* pc >> 2, 0 = empty */
static uint32_t s_counts[SAMPLE_SLOTS];
static DRAM_ATTR volatile uint32_t s_total, s_dropped;
static DRAM_ATTR volatile int s_paused;
static gptimer_handle_t s_timer;

static IRAM_ATTR bool sample(gptimer_handle_t timer, const gptimer_alarm_event_data_t *edata, void *ctx)
{
    uint32_t pc;
    __asm__ volatile("csrr %0, mepc" : "=r"(pc));
    if (s_paused) {
        return false;
    }
    uint32_t key = pc >> 2;
    uint32_t i = (key * 2654435761u) >> 19;  /* top 13 bits */
    for (uint32_t probe = 0; probe < 32; probe++, i = (i + 1) & (SAMPLE_SLOTS - 1)) {
        if (s_keys[i] == key) {
            s_counts[i]++;
            s_total++;
            return false;
        }
        if (s_keys[i] == 0) {
            s_keys[i] = key;
            s_counts[i] = 1;
            s_total++;
            return false;
        }
    }
    s_dropped++;
    return false;
}

static void sampler_start(void)
{
    if (s_timer) {
        return;
    }
    gptimer_config_t config = {
        .clk_src = GPTIMER_CLK_SRC_DEFAULT,
        .direction = GPTIMER_COUNT_UP,
        .resolution_hz = 1000000,
        .intr_priority = 3,
    };
    ESP_ERROR_CHECK(gptimer_new_timer(&config, &s_timer));
    gptimer_event_callbacks_t callbacks = {.on_alarm = sample};
    ESP_ERROR_CHECK(gptimer_register_event_callbacks(s_timer, &callbacks, NULL));
    gptimer_alarm_config_t alarm = {
        .alarm_count = CONFIG_APP_PROF_SAMPLE_PERIOD_US,
        .reload_count = 0,
        .flags.auto_reload_on_alarm = true,
    };
    ESP_ERROR_CHECK(gptimer_set_alarm_action(s_timer, &alarm));
    ESP_ERROR_CHECK(gptimer_enable(s_timer));
    ESP_ERROR_CHECK(gptimer_start(s_timer));
    printf("APP samp start period_us=%d\n", CONFIG_APP_PROF_SAMPLE_PERIOD_US);
}

static void sampler_dump(void)
{
    s_paused = 1;
    printf("APP samp total=%lu dropped=%lu period_us=%d\n", (unsigned long)s_total,
           (unsigned long)s_dropped, CONFIG_APP_PROF_SAMPLE_PERIOD_US);
    char line[160];
    int used = 0;
    for (uint32_t i = 0; i < SAMPLE_SLOTS; i++) {
        if (!s_keys[i]) {
            continue;
        }
        used += snprintf(line + used, sizeof line - used, " %lx:%lu", (unsigned long)(s_keys[i] << 2),
                         (unsigned long)s_counts[i]);
        s_keys[i] = 0;
        s_counts[i] = 0;
        if (used > 120) {
            printf("APP samp%s\n", line);
            used = 0;
        }
    }
    if (used) {
        printf("APP samp%s\n", line);
    }
    printf("APP samp end\n");
    s_total = 0;
    s_dropped = 0;
    s_paused = 0;
}
#else
static void sampler_start(void) {}
static void sampler_dump(void) {}
#endif

struct httpd_config;
extern esp_err_t __real_httpd_start(void *handle, const struct httpd_config *config);
esp_err_t __wrap_httpd_start(void *handle, const struct httpd_config *config)
{
    esp_err_t err = __real_httpd_start(handle, config);
    sampler_start();
    return err;
}

extern int __real_esp_wifi_statis_dump(uint32_t);
int __wrap_esp_wifi_statis_dump(uint32_t modules)
{
    for (int i = 0; i < P_COUNT; i++) {
        struct prof *p = &profs[i];
        printf("APP prof %s calls=%lu cycles=%llu per_call=%lu max=%lu\n", p->name,
               (unsigned long)p->calls, (unsigned long long)p->cycles,
               (unsigned long)(p->calls ? p->cycles / p->calls : 0), (unsigned long)p->max);
        p->calls = 0; p->cycles = 0; p->max = 0;
    }
    sampler_dump();
    return __real_esp_wifi_statis_dump(modules);
}
