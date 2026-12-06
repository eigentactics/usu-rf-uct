#include <stdint.h>

uint32_t phy_txpwr_backoff(uint32_t addr, uint32_t delta)
{
    for (uint32_t offset = 2; offset < 16; ++offset) {
        unsigned char *p = (unsigned char *)(uintptr_t)(addr + offset);
        *p = (unsigned char)((uint32_t)*p + delta);
    }

    return addr + UINT32_C(16);
}
