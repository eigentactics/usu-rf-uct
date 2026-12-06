/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;
extern uint8_t g_bt_plf_log_level[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

/* The bytes at .LC0 were not supplied. Override this with the retail
   assertion filename if its exact spelling is needed. */
#ifndef RWBLE_ASSERT_FILE
#define RWBLE_ASSERT_FILE "rwble.c"
#endif

typedef int32_t log_word_t __attribute__((__may_alias__));

/* Model the RV32 register interface, including the a0 left by callbacks
   whose source-level return value would normally be ignored. */
typedef uint32_t (*call_a0_t)(uint32_t);
typedef uint32_t (*assert_t)(uint32_t, const char *, uint32_t);
typedef uint32_t (*error_t)(uint32_t, uint32_t, const char *, uint32_t);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define BLE32(off) REG32(0x60031000u + (off))
#define SLOT(table, off) (((void *volatile *)(table))[(off) / 4u])
#define LOG_LEVEL (*(const volatile log_word_t *)(const void *)g_bt_plf_log_level)

static inline uint8_t irq_fifo_enabled(void)
{
    /* The relocation names the object itself, not a pointer to load. */
    return *(const volatile uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 69u);
}

static uint32_t rwble_isr_hack_body(uint32_t a0)
    __attribute__((used, noinline, section(".iram1.4")));

static uint32_t rwble_isr_hack_body(uint32_t a0)
{
    if (irq_fifo_enabled()) {
        uint32_t pending = BLE32(0x10u);

        if (pending & 0x00400000u) {
            BLE32(0x2d8u) = BLE32(0x2d8u) | 0x80000000u;
            BLE32(0x18u) = 0x007fffffu;

            if ((pending & 0x001fffffu) != 1u)
                ((assert_t)SLOT(r_plf_funcs_p, 8u))(0u, RWBLE_ASSERT_FILE, 422u);
            else if (LOG_LEVEL > 1)
                ets_printf("IRQ FIFO OVERFLOW\n");
        }

        a0 = 0x00200000u;
        if (pending & 0x00200000u) {
            uint32_t fifo1 = BLE32(0x2d8u);
            uint32_t fifo2 = BLE32(0x2d8u);
            uint32_t ack = BLE32(0x18u);
            BLE32(0x18u) = (ack & 0xffdfffffu) | 0x00200000u;

            if (LOG_LEVEL > 1)
                a0 = (uint32_t)ets_printf("IRQ FIFO ALMOST FULL,cnt:%u,rem:%u\n", (fifo1 >> 5) & 31u,
                                         (fifo2 >> 1) & 15u);
        }
    }

    for (;;) {
        uint32_t status;

        if (irq_fifo_enabled()) {
            uint32_t fifo = BLE32(0x2d8u);
            if (((fifo >> 5) & 31u) == 0u)
                return a0;

            status = (fifo >> 10) & 0x001fffffu;
            BLE32(0x2d8u) = BLE32(0x2d8u) | 1u;
            if (status == 0u)
                continue;
        } else {
            status = BLE32(0x10u);
            if (status == 0u)
                return a0;
        }

        if (status & 0x00081e89u)
            a0 = ((call_a0_t)SLOT(r_modules_funcs_p, 680u))(status);

        if (status & 0x100u) {
            BLE32(0x18u) = 0x100u;
            a0 = ((call_a0_t)SLOT(r_ip_funcs_p, 2316u))(BLE32(0x60u));

            if (a0 != 0u) {
                BLE32(0x50u) = 0x83828180u;
                uint32_t first = BLE32(0x54u);
                BLE32(0x50u) = 0x838295a8u;

                if (LOG_LEVEL > 0) {
                    uint32_t second = BLE32(0x54u);
                    a0 = (uint32_t)ets_printf("DIAG0~1:%08x,%08x\n", first, second);

                    if (LOG_LEVEL > 0) {
                        uint32_t d1 = REG32(0x6001106cu);
                        uint32_t d2 = REG32(0x60011070u);
                        uint32_t d3 = REG32(0x60011074u);
                        uint32_t d4 = REG32(0x60011078u);
                        uint32_t d5 = REG32(0x6001107cu);
                        uint32_t d6 = REG32(0x60011080u);
                        a0 = (uint32_t)ets_printf("BB DIAG0~5:%08x,%08x,%08x,%08x,%08x,%08x\n", d1, d2, d3, d4, d5, d6);
                    }
                }

                if (BLE32(0x60u) & 0x00200000u) {
                    if (LOG_LEVEL > 0)
                        a0 = (uint32_t)ets_printf("EM BASE ERR:%02x\n", BLE32(0x2ccu) & 0x3fffu);
                    a0 = ((call_a0_t)SLOT(r_plf_funcs_p, 172u))(a0);
                    a0 = ((call_a0_t)SLOT(r_plf_funcs_p, 176u))(a0);
                }

                if ((BLE32(0x60u) & 0x00400000u) && LOG_LEVEL > 0)
                    a0 = (uint32_t)ets_printf("FSMERR:%08x\n", BLE32(0x2dcu));

                call_a0_t handler = (call_a0_t)SLOT(r_ip_funcs_p, 1860u);
                uint32_t error = BLE32(0x60u);
                if (handler != 0)
                    a0 = handler(error);
                else
                    a0 = ((error_t)SLOT(r_plf_funcs_p, 12u))(
                        error, 0u, RWBLE_ASSERT_FILE, 513u);
            }
        }

        if (status & 2u) {
            BLE32(0x18u) = 2u;
            a0 = ((call_a0_t)SLOT(r_ip_funcs_p, 1748u))(255u);
        }

        if (status & 4u) {
            BLE32(0x18u) = 4u;
            a0 = ((call_a0_t)SLOT(r_ip_funcs_p, 1740u))(255u);
        }

        if (status & 0x00040000u) {
            uint32_t ack = BLE32(0x18u);
            BLE32(0x18u) = (ack & 0xfffbffffu) | 0x00040000u;
            a0 = ((call_a0_t)SLOT(r_ip_funcs_p, 696u))(a0);
        }

        if (status & 64u) {
            BLE32(0x18u) = 64u;
            a0 = ((call_a0_t)SLOT(r_ip_funcs_p, 1744u))(255u);
        }

        if (status & 32u) {
            BLE32(0x18u) = 32u;
            a0 = ((call_a0_t)SLOT(r_ip_funcs_p, 1728u))(255u);
        }
    }
}

/* The retail routine can return with its incoming a0 untouched. Pass it
   through to the C body without letting a C prologue reuse the register. */
__attribute__((naked, section(".iram1.4")))
uint32_t r_rwble_isr_hack(void)
{
    __asm__("tail rwble_isr_hack_body");
}
