/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void phy_set_mac_data(uint32_t data, uint32_t version);
typedef uint32_t (*word_fn)(uint32_t);

uint32_t phy_rfcal_data_check(uint32_t check, uint8_t *data, uint32_t unused, uint32_t version)
{
    uint32_t sum = 0, offset, stored;

    (void)unused;
    phy_set_mac_data((uint32_t)data, version);
    for (offset = 0; offset != 752; offset += 4) {
        sum += SLOT(0x98, word_fn)((uint32_t)data + offset);
    }
    sum = ~sum;
    stored = SLOT(0x98, word_fn)((uint32_t)data + 752);
    if ((uint8_t)check != 0) {
        return sum - stored != 0;
    }
    data[752] = (uint8_t)sum;
    data[753] = (uint8_t)(sum >> 8);
    data[754] = (uint8_t)(sum >> 16);
    data[755] = (uint8_t)(sum >> 24);
    return 0;
}
