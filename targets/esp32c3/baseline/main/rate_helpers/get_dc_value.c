#include <stdint.h>

uint32_t get_dc_value(uint32_t address, uint32_t value)
{
    *(volatile uint16_t *)(uintptr_t)address = (uint16_t)(value >> 16);
    *(volatile uint16_t *)(uintptr_t)(address + 2u) = (uint16_t)value;
    return address;
}
