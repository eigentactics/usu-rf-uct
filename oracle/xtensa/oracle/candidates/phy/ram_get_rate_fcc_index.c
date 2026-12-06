/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_tx_gain.o .text.ram_get_rate_fcc_index. */
#include <stdint.h>

static uint8_t clamp100(uint8_t v)
{
    return v < 100 ? v : 100;
}

void ram_get_rate_fcc_index(uint32_t rate, uint32_t output_addr, uint32_t table_addr, uint32_t extra_addr)
{
    uint8_t r = (uint8_t)rate;
    const uint8_t *t = (const uint8_t *)table_addr + r;
    const uint8_t *extra = (const uint8_t *)extra_addr;
    uint8_t *out = (uint8_t *)output_addr;
    uint8_t a = t[-1];
    uint8_t b = t[13];
    uint8_t c = t[27];
    uint8_t d;

    if ((uint8_t)(r - 3) <= 8)
        d = extra[r - 3];
    else if (r < 3)
        d = extra[0];
    else
        d = extra[8];

    out[0] = clamp100(a);
    out[1] = clamp100(b);
    out[2] = clamp100(c);
    out[3] = clamp100(d);
}
