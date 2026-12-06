/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void get_fm_sar_dout(int16_t *first, int16_t *second);
typedef int32_t (*to_db_fn)(int32_t, uint32_t);

uint32_t get_power_db(uint32_t power)
{
    int16_t dout[2];
    int32_t first, second;

    get_fm_sar_dout(&dout[1], &dout[0]);
    first = SLOT(0x104, to_db_fn)(dout[1], 3);
    second = SLOT(0x104, to_db_fn)(dout[0], 3);
    return (uint32_t)(int16_t)((uint16_t)power + first - second);
}
