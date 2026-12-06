/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.rxiq_get_mis. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

extern int phy_printf(const char *fmt, ...);

void rxiq_get_mis(uint32_t scale, uint32_t output_addr, uint32_t verbose)
{
    int8_t *out = (int8_t *)output_addr;
    uint8_t s = (uint8_t)scale;
    uint32_t sh = (uint32_t)(s - 2) & 31;
    int32_t r48 = (int32_t)REG(0x60006148);
    int32_t r54 = (int32_t)REG(0x60006154);
    int32_t r50 = (int32_t)REG(0x60006150);
    int32_t r4c = (int32_t)REG(0x6000614c);
    int32_t a, b, c, d;
    int32_t diff, sum, cross, csum;
    int64_t denom, num_i, num_q;
    int32_t mis_i, mis_q;

    a = r48 >> sh;
    b = r54 >> sh;
    c = r50 >> sh;
    d = r4c >> sh;
    diff = a - b;
    cross = d - c;
    sum = a + b;
    csum = c + d;

    denom = (int64_t)sum * sum + (int64_t)cross * cross;
    num_i = (int64_t)sum * diff - (int64_t)cross * csum;
    num_q = (int64_t)cross * diff + (int64_t)sum * csum;
    if (denom == 0) {
        denom = 1;
    }
    mis_i = (int32_t)(int8_t)((int64_t)((uint64_t)num_i << 9) / denom);
    mis_i = (mis_i + 1) >> 1;
    mis_q = (int32_t)(int8_t)((int64_t)((uint64_t)num_q << 9) / denom);
    mis_q = (mis_q + 1) >> 1;
    out[0] = (int8_t)mis_i;
    out[1] = (int8_t)mis_q;
    if ((uint8_t)verbose != 0) {
        phy_printf("%d, %d-%d, ", (int32_t)REG(0x60006164) >> ((uint32_t)(s - 3) & 31), mis_i, mis_q);
    }
}
