/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void pwdet_tone_start(void);

uint32_t get_tone_sar_dout(uint32_t count)
{
    uint8_t n = (uint8_t)count;
    uint8_t i = 0;
    uint32_t sum = 0;
    uint16_t out[2];

    while (i != n) {
        pwdet_tone_start();
        SLOT(0x124, void (*)(uint16_t *))(out);
        i++;
        sum += out[1];
    }
    return (uint16_t)(sum / i);
}
