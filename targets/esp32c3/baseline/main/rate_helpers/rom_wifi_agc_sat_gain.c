#include <stdint.h>

uint32_t rom_wifi_agc_sat_gain(uint32_t gain)
{
    *(volatile uint32_t *)(uintptr_t)0x6001c064u = gain;
    *(volatile uint32_t *)(uintptr_t)0x6001c114u = gain;
    return gain;
}
