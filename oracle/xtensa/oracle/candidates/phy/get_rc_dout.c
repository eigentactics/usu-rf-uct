/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
#define WRITE SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))
#define READ SLOT(0x194, uint32_t (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))
extern void ets_delay_us(uint32_t us);

uint32_t get_rc_dout(uint32_t mode)
{
    uint8_t m = (uint8_t)mode;
    uint32_t value = m == 1 ? 7 : m == 2 ? 6 : 11;
    uint32_t out;

    WRITE(106, 0, 2, 6, 5, 2);
    WRITE(106, 0, 6, 4, 0, 2);
    WRITE(106, 0, 4, 7, 4, value);
    WRITE(97, 0, 8, 2, 2, 1);
    WRITE(106, 0, 4, 0, 0, 1);
    WRITE(106, 0, 4, 3, 3, 0);
    WRITE(106, 0, 4, 3, 3, 1);
    ets_delay_us(100);
    out = READ(106, 0, 5, 5, 0);
    WRITE(97, 0, 8, 2, 2, 0);
    WRITE(106, 0, 4, 0, 0, 0);
    return out;
}
