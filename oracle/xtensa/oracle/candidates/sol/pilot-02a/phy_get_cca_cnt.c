#include <stdint.h>

uint32_t phy_get_cca_cnt(uint32_t output_addr)
{
    const volatile uint32_t *const first_counter =
        (const volatile uint32_t *)(uintptr_t)0x6001d05cu;
    const volatile uint32_t *const second_counter =
        (const volatile uint32_t *)(uintptr_t)0x6001d060u;
    const uint32_t count_mask = 0x07ffffffu;

    *(volatile uint32_t *)(uintptr_t)output_addr =
        *first_counter & count_mask;
    *(volatile uint32_t *)(uintptr_t)(output_addr + 4u) =
        *second_counter & count_mask;

    return (*first_counter >> 27) & 1u;
}
