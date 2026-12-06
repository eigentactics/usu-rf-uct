/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_reg.o .text.ram_check_noise_floor. */
#include <stdint.h>

#define NF_CTRL    (*(volatile uint32_t *)0x6001c018)
#define NF_VALUE   (*(volatile uint32_t *)0x6001c050)
#define TIMER_NOW  (*(volatile uint32_t *)0x60035000)

uint32_t ram_check_noise_floor(void)
{
    uint32_t start;
    uint8_t timeout = 0;
    int16_t nf;
    int32_t result;

    NF_CTRL = NF_CTRL & 0xff7fffffu;
    NF_CTRL = NF_CTRL | 0x02000000u;
    NF_CTRL = NF_CTRL & 0xfdffffffu;
    NF_CTRL = NF_CTRL | 0x00800000u;

    start = TIMER_NOW;
    for (;;) {
        if (NF_CTRL & (1u << 24))
            break;
        if (timeout) {
            timeout = 1;
            break;
        }
        timeout = (uint32_t)(TIMER_NOW - start) > 10000u;
    }

    nf = (int16_t)((NF_VALUE & 0x3ff) - 1024);
    if (nf >= -351)
        result = -352;
    else
        result = nf > -392 ? nf : -392;
    if (timeout)
        result = (int16_t)-result;
    return (uint32_t)result;
}
