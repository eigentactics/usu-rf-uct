/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * tx_gain_set (libphy.a phy_tx_gain.o). */
#include <stdint.h>
#include <string.h>

extern uint8_t phy_param[];
extern uint8_t rodata[];   /* retail static storage: .rodata (rodata, 166 bytes) */

void tx_gain_set(void)
{
    uint8_t gain_bytes[18];
    uint16_t gain_words[18];
    int16_t gain_db[18];
    uint16_t alt_bytes[18];
    uint16_t alt_words[18];
    int16_t alt_db[18];
    uint8_t mode;
    uint8_t ref_index;
    int16_t ref;
    int i;

    memcpy(gain_bytes, rodata + 0x4, 18);
    memcpy(gain_words, rodata + 0x16, 36);
    memcpy(gain_db, rodata + 0x3a, 36);
    memcpy(alt_bytes, rodata + 0x5e, 36);
    memset(alt_words, 0, 36);
    alt_words[0] = 32;
    alt_words[1] = 0x100;
    alt_words[2] = 128;
    memcpy(alt_db, rodata + 0x82, 36);

    mode = phy_param[0x20d];
    for (i = 0; i < 18; i++) {
        phy_param[14 + i] = mode == 1 ? (uint8_t)alt_bytes[i] : gain_bytes[i];
        *(uint16_t *)(phy_param + 32 + 2 * i) = mode == 1 ? alt_words[i] : gain_words[i];
        *(int16_t *)(phy_param + 68 + 2 * i) = mode == 1 ? alt_db[i] : gain_db[i];
    }
    ref_index = mode != 1 ? 8 : 6;
    phy_param[0x20c] = ref_index;
    ref = *(int16_t *)(phy_param + 68 + 2 * ref_index);
    for (i = 0; i < 18; i++) {
        uint16_t *entry = (uint16_t *)(phy_param + 68 + 2 * i);
        *entry = (uint16_t)(*entry - ref);
    }
}
