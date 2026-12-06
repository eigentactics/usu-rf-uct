/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* ESP32-S3 silicon conformance for the S3 oracle (radio-silent: no Wi-Fi/BT/PHY init).
 *
 * Boot with a new build: run the 5,903 instruction vectors and the torture file at -O2/-Os/-O0
 * with three seeds, print every result, then walk the fault stages.  Each fault stage records
 * "next stage" in RTC no-init memory before it runs, so a panic reboot resumes at the next one;
 * the panic text (Guru Meditation ... cause) is the stage's result.  Non-faulting probes print
 * what the instruction did, which is how the unaligned-access question is answered.
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "esp_system.h"
#include "esp_attr.h"
#include "esp_chip_info.h"
#include "esp_mac.h"
#include "esp_app_desc.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

extern void xv_run(const uint32_t *in, uint32_t *out, uint32_t *scratch);
extern const uint32_t xv_in[], xv_count;
extern void xv_fault0(void), xv_fault1(void), xv_fault2(void), xv_fault3(void), xv_fault4(void), xv_fault5(void);
extern void run_probe(uint32_t depth, uint32_t *out, uint32_t region);
extern void alloca_probe(uint32_t *out);
extern void xthal_window_spill(void);
#define PROBE_REGION 4096
static uint32_t probe_out[2 + PROBE_REGION / 4];
static uint32_t alloca_out[8];
static inline uint32_t mask_irq(void) { uint32_t ps; __asm__ volatile("rsil %0, 3" : "=r"(ps) :: "memory"); return ps; }
static inline void restore_irq(uint32_t ps) { __asm__ volatile("wsr.ps %0\n rsync" :: "r"(ps) : "memory"); }
extern void torture_O2(uint32_t, uint32_t *), torture_Os(uint32_t, uint32_t *), torture_O0(uint32_t, uint32_t *);

#define SESSION_MAGIC 0x53334F43u
RTC_NOINIT_ATTR static uint32_t rtc_magic, rtc_session, rtc_stage;
static const char BUILD_ID[] = __DATE__ " " __TIME__;

static uint32_t out[8192];
static uint32_t scratch[16] __attribute__((aligned(16)));
static volatile uint8_t ubuf[16] __attribute__((aligned(16)));

static uint32_t fnv(const char *s) { uint32_t h = 2166136261u; while (*s) { h ^= (uint8_t)*s++; h *= 16777619u; } return h; }

static uint32_t probe_l32i(volatile uint8_t *p) { uint32_t v; __asm__ volatile("l32i %0, %1, 0" : "=r"(v) : "r"(p) : "memory"); return v; }
static uint32_t probe_l16ui(volatile uint8_t *p) { uint32_t v; __asm__ volatile("l16ui %0, %1, 0" : "=r"(v) : "r"(p) : "memory"); return v; }
static uint32_t probe_l16si(volatile uint8_t *p) { uint32_t v; __asm__ volatile("l16si %0, %1, 0" : "=r"(v) : "r"(p) : "memory"); return v; }
static void probe_s32i(volatile uint8_t *p, uint32_t v) { __asm__ volatile("s32i %0, %1, 0" :: "r"(v), "r"(p) : "memory"); }
static void probe_s16i(volatile uint8_t *p, uint32_t v) { __asm__ volatile("s16i %0, %1, 0" :: "r"(v), "r"(p) : "memory"); }

extern volatile uint8_t xv_iram_pattern[];
static void fill_ubuf(void) { for (int i = 0; i < 16; i++) ubuf[i] = (uint8_t)(0x10 + i); }
static void dump_ubuf(const char *tag) { printf("XV-STAGE %s ubuf", tag); for (int i = 0; i < 16; i++) printf(" %02x", ubuf[i]); printf("\n"); }

static void stage_run(uint32_t k)
{
    fill_ubuf();
    switch (k) {
    case 0: printf("XV-STAGE 0 ill\n"); fflush(stdout); xv_fault0(); break;
    case 1: printf("XV-STAGE 1 break 1,15\n"); fflush(stdout); xv_fault1(); break;
    case 2: printf("XV-STAGE 2 quou by 0\n"); fflush(stdout); xv_fault2(); break;
    case 3: printf("XV-STAGE 3 quos by 0\n"); fflush(stdout); xv_fault3(); break;
    case 4: printf("XV-STAGE 4 remu by 0\n"); fflush(stdout); xv_fault4(); break;
    case 5: printf("XV-STAGE 5 rems by 0\n"); fflush(stdout); xv_fault5(); break;
    case 6: printf("XV-STAGE 6 l32i +1\n"); fflush(stdout); printf("XV-STAGE 6 value %08lx\n", (unsigned long)probe_l32i(ubuf + 1)); break;
    case 7: printf("XV-STAGE 7 l32i +2\n"); fflush(stdout); printf("XV-STAGE 7 value %08lx\n", (unsigned long)probe_l32i(ubuf + 2)); break;
    case 8: printf("XV-STAGE 8 l16ui +1\n"); fflush(stdout); printf("XV-STAGE 8 value %08lx\n", (unsigned long)probe_l16ui(ubuf + 1)); break;
    case 9: printf("XV-STAGE 9 l16si +3\n"); fflush(stdout); printf("XV-STAGE 9 value %08lx\n", (unsigned long)probe_l16si(ubuf + 3)); break;
    case 10: printf("XV-STAGE 10 s32i +2\n"); fflush(stdout); probe_s32i(ubuf + 2, 0xAABBCCDDu); dump_ubuf("10"); break;
    case 11: printf("XV-STAGE 11 s16i +1\n"); fflush(stdout); probe_s16i(ubuf + 1, 0xEEFFu); dump_ubuf("11"); break;
    case 12: printf("XV-STAGE 12 l32i +4 (aligned control)\n"); fflush(stdout); printf("XV-STAGE 12 value %08lx\n", (unsigned long)probe_l32i(ubuf + 4)); break;
    /* IRAM (instruction bus) loads from xv_iram_pattern = 10 11 .. 1f */
    case 13: printf("XV-STAGE 13 iram %p l32i +0\n", xv_iram_pattern); fflush(stdout); printf("XV-STAGE 13 value %08lx\n", (unsigned long)probe_l32i(xv_iram_pattern)); break;
    case 14: printf("XV-STAGE 14 iram l32i +1\n"); fflush(stdout); printf("XV-STAGE 14 value %08lx\n", (unsigned long)probe_l32i(xv_iram_pattern + 1)); break;
    case 15: printf("XV-STAGE 15 iram l32i +2\n"); fflush(stdout); printf("XV-STAGE 15 value %08lx\n", (unsigned long)probe_l32i(xv_iram_pattern + 2)); break;
    case 16: printf("XV-STAGE 16 iram l16ui +0\n"); fflush(stdout); printf("XV-STAGE 16 value %08lx\n", (unsigned long)probe_l16ui(xv_iram_pattern)); break;
    case 17: printf("XV-STAGE 17 iram l16ui +1\n"); fflush(stdout); printf("XV-STAGE 17 value %08lx\n", (unsigned long)probe_l16ui(xv_iram_pattern + 1)); break;
    case 18: printf("XV-STAGE 18 iram l16si +2\n"); fflush(stdout); printf("XV-STAGE 18 value %08lx\n", (unsigned long)probe_l16si(xv_iram_pattern + 2)); break;
    case 19: printf("XV-STAGE 19 iram l8ui +3\n"); fflush(stdout); { uint32_t v; __asm__ volatile("l8ui %0, %1, 3" : "=r"(v) : "r"(xv_iram_pattern) : "memory"); printf("XV-STAGE 19 value %08lx\n", (unsigned long)v); } break;
    }
    printf("XV-STAGE %lu returned\n", (unsigned long)k);
}
#define STAGES 20

void app_main(void)
{
    char elf_sha[17];
    esp_app_get_elf_sha256(elf_sha, sizeof elf_sha);  /* a new image always starts a new session */
    uint32_t session = fnv(elf_sha);
    esp_reset_reason_t why = esp_reset_reason();
    uint8_t mac[6];
    esp_efuse_mac_get_default(mac);
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    printf("\nXV-BOOT elf=%s build=\"%s\" session=%08lx reset_reason=%d mac=%02x:%02x:%02x:%02x:%02x:%02x rev=%d\n", elf_sha, BUILD_ID,
           (unsigned long)session, (int)why, mac[0], mac[1], mac[2], mac[3], mac[4], mac[5], chip.revision);
    if (rtc_magic != SESSION_MAGIC || rtc_session != session) {
        rtc_magic = SESSION_MAGIC; rtc_session = session; rtc_stage = 0;
        uint32_t n = xv_count;
        memset(out, 0, sizeof out);
        xv_run(xv_in, out, scratch);
        printf("XV-VECTORS count=%lu\n", (unsigned long)n);
        for (uint32_t i = 0; i < n; i += 16) {
            printf("XV-OUT %05lu", (unsigned long)i);
            for (uint32_t j = i; j < i + 16 && j < n; j++) printf(" %08lx", (unsigned long)out[j]);
            printf("\n");
        }
        static const uint32_t seeds[3] = {1, 0xC0FFEE, 0x9E3779B9};
        void (*fns[3])(uint32_t, uint32_t *) = {torture_O2, torture_Os, torture_O0};
        const char *names[3] = {"O2", "Os", "O0"};
        for (int f = 0; f < 3; f++)
            for (int s = 0; s < 3; s++) {
                uint32_t d[7];
                fns[f](seeds[s], d);
                printf("XV-TORTURE %s seed=%#lx", names[f], (unsigned long)seeds[s]);
                for (int i = 0; i < 7; i++) printf(" %08lx", (unsigned long)d[i]);
                printf("\n");
            }
        uint32_t ps = mask_irq();
        xthal_window_spill();
        run_probe(40, probe_out, PROBE_REGION);
        restore_irq(ps);
        printf("XV-PROBE run_probe=%08lx out=%08lx sp=%08lx ret=%08lx\n", (unsigned long)(uintptr_t)run_probe,
               (unsigned long)(uintptr_t)probe_out, (unsigned long)probe_out[0], (unsigned long)probe_out[1]);
        for (uint32_t i = 0; i < PROBE_REGION / 4; i += 16) {
            printf("XV-REGION %04lu", (unsigned long)i);
            for (uint32_t j = i; j < i + 16; j++) printf(" %08lx", (unsigned long)probe_out[2 + j]);
            printf("\n");
        }
        ps = mask_irq();
        xthal_window_spill();
        alloca_probe(alloca_out);
        restore_irq(ps);
        printf("XV-ALLOCA alloca_probe=%08lx", (unsigned long)(uintptr_t)alloca_probe);
        for (int i = 0; i < 8; i++) printf(" %08lx", (unsigned long)alloca_out[i]);
        printf("\n");
        printf("XV-SUITE-DONE\n");
    } else {
        printf("XV-RESUME stage=%lu after reset_reason=%d\n", (unsigned long)rtc_stage, (int)why);
    }
    while (rtc_stage < STAGES) {
        uint32_t k = rtc_stage;
        rtc_stage = k + 1;              /* a panic reboot resumes at the next stage */
        stage_run(k);
    }
    printf("XV-ALL-DONE\n");
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(5000));
        printf("XV-IDLE session=%08lx all stages done\n", (unsigned long)session);
    }
}
