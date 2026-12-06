/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * get_tx_gain_value (libphy.a phy_tx_gain.o).  The retail body takes eleven arguments: six in
 * registers (a3/a4 sign-extended 16-bit) and five on the caller's stack. */
#include <stdint.h>

uint32_t get_tx_gain_value(uint8_t index, int16_t offset, int16_t target, uint8_t *byte_out,
                           uint16_t *halfword_out, int16_t *difference_out,
                           const uint8_t *byte_table, const uint16_t *halfword_table,
                           const int16_t *threshold_table, uint8_t count, int8_t limit)
{
    uint8_t step = 0;
    int16_t difference;

    while (step != count) {
        const int16_t *entry = &threshold_table[index];
        if (target < entry[0]) {
            if (index == count - 1) {
                break;
            }
            index++;
            if (target >= entry[1]) {
                break;
            }
        } else {
            if (index == 0) {
                break;
            }
            if (target < entry[-1]) {
                break;
            }
            index--;
        }
        step++;
    }

    difference = (int16_t)((uint16_t)target - (uint16_t)threshold_table[index]);
    *difference_out = difference;
    if (difference + offset > limit && index != 0) {
        index--;
    }
    *difference_out = (int16_t)((uint16_t)target - (uint16_t)threshold_table[index]);
    *byte_out = byte_table[index];
    *halfword_out = halfword_table[index];
    return index;
}
