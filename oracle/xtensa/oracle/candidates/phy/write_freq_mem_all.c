/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void wr_rf_freq_mem(uint32_t index, uint32_t *words);

/* the retail body returns its argument when it does nothing, else the new flags word */
uint32_t write_freq_mem_all(uint32_t address)
{
    uint32_t index;

    if ((phy_param[72] & 48) != 32)
        return address;
    for (index = 0; index != 85; index++) {
        uint32_t words[3];

        words[0] = SLOT(0x98, uint32_t (*)(uint32_t))(address);
        words[1] = SLOT(0x98, uint32_t (*)(uint32_t))(address + 4);
        words[2] = 0;
        wr_rf_freq_mem(index, words);
        address += 8;
    }
    phy_param[72] |= 16;
    return phy_param[72];
}
