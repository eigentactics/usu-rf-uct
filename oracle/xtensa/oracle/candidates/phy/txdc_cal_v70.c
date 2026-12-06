/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_tx_cal.o .text.txdc_cal_v70. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
#define TXDC_REG 0x6000e04c

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*dc_write_fn)(uint32_t reg, uint32_t path, uint32_t value);
extern void ets_delay_us(uint32_t us);

void txdc_cal_v70(uint32_t output_addr)
{
    uint16_t *out = (uint16_t *)output_addr;
    uint32_t path;

    SLOT(0x1a8, dc_write_fn)(2, 2, 0x100);
    SLOT(0x1a8, dc_write_fn)(3, 2, 0x100);

    for (path = 1; path != 3; path++) {
        int32_t dc_i = 0x100, dc_q = 0x100;
        int32_t sum_i = 0, sum_q = 0;
        int32_t step = 124;
        uint8_t iter;

        for (iter = 0; iter != 12; iter++) {
            uint16_t cur_i = (uint16_t)dc_i;
            uint16_t cur_q = (uint16_t)dc_q;
            uint32_t sign_q, sign_i;

            SLOT(0x1a8, dc_write_fn)(3, path, cur_i);
            SLOT(0x1a8, dc_write_fn)(2, path, cur_q);
            ets_delay_us(2);
            REG(TXDC_REG) = (REG(TXDC_REG) & 0xff000000) | 0x00113cf1;
            REG(TXDC_REG) = (REG(TXDC_REG) & 0xff000000) | 0x00113cf3;
            while ((REG(TXDC_REG) & 0x01000000) == 0)
                ;
            sign_q = REG(TXDC_REG);
            sign_i = REG(TXDC_REG) & 0x40000000;

            if ((int32_t)sign_q >= 0) {
                dc_q = (int16_t)(cur_q + step);
                if (dc_q > 0x1ff)
                    dc_q = 0x1ff;
            } else {
                dc_q = (int16_t)(cur_q - step);
                if (dc_q < 0)
                    dc_q = 0;
            }
            if (sign_i == 0) {
                dc_i = (int16_t)(cur_i + step);
                if (dc_i > 0x1ff)
                    dc_i = 0x1ff;
            } else {
                dc_i = (int16_t)(cur_i - step);
                if (dc_i < 0)
                    dc_i = 0;
            }
            if (step == 2)
                step = 1;
            else
                step = (step >> 1) + 1;
            if (iter >= 8) {
                sum_q = (int16_t)(sum_q + dc_q);
                sum_i = (int16_t)(sum_i + dc_i);
            }
        }

        sum_i = (sum_i + 2) >> 2;
        SLOT(0x1a8, dc_write_fn)(3, path, (uint16_t)sum_i);
        sum_q = (sum_q + 2) >> 2;
        SLOT(0x1a8, dc_write_fn)(2, path, (uint16_t)sum_q);
        out[0] = (uint16_t)sum_q;
        out[1] = (uint16_t)sum_i;
        out += 2;
    }

    REG(TXDC_REG) = (REG(TXDC_REG) & 0xff000000) | 0x00113cf0;
}
