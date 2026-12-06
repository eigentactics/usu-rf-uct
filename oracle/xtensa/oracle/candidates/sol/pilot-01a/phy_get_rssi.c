#include <stdint.h>

extern uint32_t phy_get_noise_floor(void);

uint32_t phy_get_rssi(void)
{
    uint32_t noise_floor = phy_get_noise_floor();
    uint32_t reg = *(volatile const uint32_t *)(uintptr_t)0x6001c06cu;

    /* Reproduce the arithmetic right shift using unsigned operations. */
    uint32_t scaled_noise = noise_floor >> 2;
    if (noise_floor & 0x80000000u)
        scaled_noise |= 0xc0000000u;

    uint32_t rssi = (scaled_noise + ((reg >> 8) & 0xffu)) & 0xffffu;

    /* Sign-extend bit 15 into the 32-bit return value. */
    return (rssi ^ 0x8000u) - 0x8000u;
}
