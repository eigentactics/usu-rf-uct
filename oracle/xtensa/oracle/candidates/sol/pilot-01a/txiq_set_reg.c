#include <stdint.h>

uint32_t txiq_set_reg(uint32_t value, uint32_t selector)
{
    uint32_t result = value & UINT32_C(0xff);
    int32_t signed_value = (int32_t)result;
    int use_low_field = (selector & UINT32_C(0xff)) != 0;
    int32_t limit = use_low_field ? 15 : 31;

    if (signed_value >= 128)
        signed_value -= 256;

    if (signed_value > limit)
        result = (uint32_t)limit;
    else if (signed_value < -limit)
        result = (uint32_t)(-limit) & UINT32_C(0xff);

    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)UINT32_C(0x6000607c);
    uint32_t current = *reg;

    if (use_low_field)
        current = (current & UINT32_C(0xffffffe0)) | (result & UINT32_C(0x1f));
    else
        current = (current & UINT32_C(0xfffff81f)) | ((result & UINT32_C(0x3f)) << 5);

    *reg = current;
    return result;
}
