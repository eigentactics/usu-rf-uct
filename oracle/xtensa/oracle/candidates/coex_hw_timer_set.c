/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

void coex_hw_timer_set(uint32_t index, uint32_t mode, uint32_t pti, uint32_t delay, uint32_t duration)
{
    uint32_t control = ((uint8_t)index + 0x0c006a15u) << 3;
    uint32_t value = REG(control);

    if ((uint8_t)mode == 0)
        value |= 1u << 30;
    else
        value &= ~(1u << 30);
    REG(control) = value;
    value = REG(control);
    REG(control) = (value & 0xf0ffffffu) | ((pti << 24) & 0x0f000000u);
    value = REG(control);
    REG(control) = (value & 0xff000000u) | (duration & 0x00ffffffu);
    REG(control + 4) = REG(0x60035000) + delay;
}
