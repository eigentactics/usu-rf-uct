#include <stdint.h>

void phy_chan_dump_cfg(uint32_t a0, uint32_t a1, uint32_t a2,
                       uint32_t a3, uint32_t a4)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x6001cd0c;
    uint32_t value;

    value = *reg;
    *reg = (value & ~UINT32_C(0x08)) | ((a0 & UINT32_C(1)) << 3);

    value = *reg;
    *reg = (value & ~UINT32_C(0xf0)) | ((a1 & UINT32_C(0x0f)) << 4);

    value = *reg;
    *reg = (value & ~UINT32_C(0x02)) | ((a2 & UINT32_C(1)) << 1);

    value = *reg;
    *reg = (value & ~UINT32_C(0x01)) | (a3 & UINT32_C(1));

    value = *reg;
    *reg = (value & ~UINT32_C(0x04)) | ((a4 & UINT32_C(1)) << 2);
}
