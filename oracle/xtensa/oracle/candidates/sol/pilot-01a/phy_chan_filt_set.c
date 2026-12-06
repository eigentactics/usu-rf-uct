#include <stdint.h>

uint32_t phy_chan_filt_set(uint32_t filter, uint32_t mode)
{
    volatile uint32_t *const filter_reg0 = (volatile uint32_t *)(uintptr_t)0x6001cd04u;
    volatile uint32_t *const filter_reg1 = (volatile uint32_t *)(uintptr_t)0x6001cd08u;
    volatile uint32_t *const mode_reg = (volatile uint32_t *)(uintptr_t)0x6001c074u;
    const uint32_t filter_bit = UINT32_C(0x10000000);
    const uint32_t mode_bit = UINT32_C(0x00002000);
    uint32_t value;

    filter &= UINT32_C(0xff);
    mode &= UINT32_C(0xff);

    value = *filter_reg0;
    if (filter != 0) {
        *filter_reg0 = value & ~filter_bit;
        value = *filter_reg1;
        *filter_reg1 = value & ~filter_bit;
    } else {
        *filter_reg0 = value | filter_bit;
        value = *filter_reg1;
        *filter_reg1 = value | filter_bit;

        value = *filter_reg1;
        *filter_reg1 = value & ~UINT32_C(7);
        value = *filter_reg0;
        *filter_reg0 = value & ~UINT32_C(7);
    }

    value = *mode_reg;
    *mode_reg = mode != 0 ? value & ~mode_bit : value | mode_bit;

    return filter;
}
