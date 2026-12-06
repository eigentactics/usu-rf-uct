#include <stdint.h>

extern const uint8_t rodata_CSWTCH_26[42];

uint32_t coex_core_timer_idx_get(uint32_t event)
{
    uint32_t index = event - 1u;

    if (index > 41u) {
        return 255u;
    }

    return rodata_CSWTCH_26[index];
}
