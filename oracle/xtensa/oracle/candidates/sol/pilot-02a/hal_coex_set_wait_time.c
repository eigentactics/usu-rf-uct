#include <stdint.h>

void hal_coex_set_wait_time(uint32_t first, uint32_t second)
{
    volatile uint32_t *const first_reg = (volatile uint32_t *)(uintptr_t)0x60035098u;
    volatile uint32_t *const second_reg = (volatile uint32_t *)(uintptr_t)0x6003509cu;

    uint32_t value = *first_reg;
    *first_reg = (value & 0xffffu) | (first << 16);

    value = *second_reg;
    *second_reg = (value & 0xffffu) | (second << 16);
}
