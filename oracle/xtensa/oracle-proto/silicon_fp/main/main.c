/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* ESP32-S3 FP conformance runner (radio-silent: no Wi-Fi/BT/PHY init).
 *
 * Boot: run torture_fp at -O2/-Os/-O0 with three seeds (all sections, scale 1) and print the twelve
 * digests of each as text, then print FPV-READY and serve vector batches over USB-Serial-JTAG:
 *   request  "FPVR" u32 family u32 count, then count x 16 bytes (w0 w1 w2 ctl)
 *   reply    "FPVO" u32 family u32 count, then count x 16 bytes (result fsr br second), u32 sum of words
 * Each batch runs fp_vectors' routine fpv_<family> with interrupts masked to level 3.  A batch that
 * faults panics; the host sees the Guru Meditation text and the reboot, and goes on. */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "esp_system.h"
#include "esp_app_desc.h"
#include "freertos/FreeRTOS.h"
#include "driver/usb_serial_jtag.h"
#include "fpv_table.h"

extern void torture_fp_O2(uint32_t, uint32_t *, uint32_t), torture_fp_Os(uint32_t, uint32_t *, uint32_t), torture_fp_O0(uint32_t, uint32_t *, uint32_t);

#define MAXV 1024
static uint32_t in[MAXV * 4], out[MAXV * 4];
static uint32_t scratch[1024] __attribute__((aligned(16)));

static inline uint32_t mask_irq(void) { uint32_t ps; __asm__ volatile("rsil %0, 3" : "=r"(ps) :: "memory"); return ps; }
static inline void restore_irq(uint32_t ps) { __asm__ volatile("wsr.ps %0\n rsync" :: "r"(ps) : "memory"); }

static void read_all(void *buf, size_t n)
{
    uint8_t *p = buf;
    while (n) {
        int got = usb_serial_jtag_read_bytes(p, n, portMAX_DELAY);
        if (got > 0) { p += got; n -= got; }
    }
}

static void write_all(const void *buf, size_t n)
{
    const uint8_t *p = buf;
    while (n) {
        int put = usb_serial_jtag_write_bytes(p, n > 1024 ? 1024 : n, portMAX_DELAY);
        if (put > 0) { p += put; n -= put; }
    }
}

void app_main(void)
{
    char elf_sha[17];
    esp_app_get_elf_sha256(elf_sha, sizeof elf_sha);
    printf("\nFPV-BOOT elf=%s families=%d reset_reason=%d\n", elf_sha, FPV_COUNT, (int)esp_reset_reason());
    static const uint32_t seeds[3] = {1, 0xC0FFEE, 0x9E3779B9};
    void (*fns[3])(uint32_t, uint32_t *, uint32_t) = {torture_fp_O2, torture_fp_Os, torture_fp_O0};
    const char *names[3] = {"O2", "Os", "O0"};
    for (int f = 0; f < 3; f++)
        for (int s = 0; s < 3; s++) {
            uint32_t d[12];
            fns[f](seeds[s], d, 3);
            printf("FPV-TORTURE %s seed=%#lx", names[f], (unsigned long)seeds[s]);
            for (int i = 0; i < 12; i++) printf(" %08lx", (unsigned long)d[i]);
            printf("\n");
        }
    fflush(stdout);
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = 4096;
    cfg.tx_buffer_size = 4096;
    usb_serial_jtag_driver_install(&cfg);
    static const char ready[] = "FPV-READY\n";
    write_all(ready, sizeof ready - 1);
    for (;;) {
        uint32_t hdr[3];
        read_all(hdr, sizeof hdr);
        if (hdr[0] != 0x52565046u /* "FPVR" */ || hdr[1] >= FPV_COUNT || hdr[2] == 0 || hdr[2] > MAXV) {
            static const char bad[] = "FPV-BADHDR\n";
            write_all(bad, sizeof bad - 1);
            continue;
        }
        uint32_t fam = hdr[1], count = hdr[2];
        read_all(in, count * 16);
        memset(out, 0, count * 16);
        uint32_t ps = mask_irq();
        fpv_table[fam](in, out, count, scratch);
        restore_irq(ps);
        uint32_t sum = 0;
        for (uint32_t i = 0; i < count * 4; i++) sum += out[i];
        uint32_t rh[3] = {0x4F565046u /* "FPVO" */, fam, count};
        write_all(rh, sizeof rh);
        write_all(out, count * 16);
        write_all(&sum, 4);
    }
}
