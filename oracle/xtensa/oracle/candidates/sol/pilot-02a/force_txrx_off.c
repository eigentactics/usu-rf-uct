#include <stdint.h>

extern void ets_delay_us(uint32_t microseconds);

uint32_t force_txrx_off(uint32_t enable)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60006110u;
    const uint32_t mask = 0xfffff0ffu;
    uint32_t value = *reg;

    enable &= 0xffu;
    *reg = (value & mask) | (enable ? 0x800u : 0x200u);
    ets_delay_us(1u);

    value = *reg;
    *reg = (value & mask) | (enable ? 0xa00u : 0u);
    ets_delay_us(1u);

    return enable;
}
