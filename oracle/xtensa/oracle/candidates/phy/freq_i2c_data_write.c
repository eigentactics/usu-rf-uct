/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_hw_freq.o .text.freq_i2c_data_write. */
#include <stdint.h>

extern void freq_get_i2c_data(uint8_t *a, uint8_t *b, uint8_t *c, uint8_t *d, uint8_t *e, uint8_t *f,
                              uint8_t *g, uint32_t n, uint8_t *h);
extern void freq_i2c_write_set(uint8_t *a, uint8_t *b, uint8_t *c, uint8_t *d, uint8_t *e, uint8_t *f,
                               uint8_t *g, uint32_t n, uint8_t *h);

/* eight 10-byte frame buffers, filled by freq_get_i2c_data and handed unchanged to freq_i2c_write_set */
void freq_i2c_data_write(void)
{
    uint8_t buf[8][10];

    freq_get_i2c_data(buf[7], buf[6], buf[5], buf[0], buf[3], buf[4], buf[2], 10, buf[1]);
    freq_i2c_write_set(buf[7], buf[6], buf[5], buf[0], buf[3], buf[4], buf[2], 10, buf[1]);
}
