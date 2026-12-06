/* Simplified from candidates/phy/phy_rfcal_data_check_value.c (eeba3971c): frame-layout workarounds removed: the
 * check_frame struct (iq[4] + padding + six loop-state words written only to reproduce the retail frame next to the
 * get_iq_value buffers); the two I/Q pairs are separate 2-byte locals. */
/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_init.o .text.phy_rfcal_data_check_value. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_phyFuns;
extern void rf_cal_data_recovery(uint32_t arg);
extern void get_iq_value(int8_t *out, uint32_t packed, uint32_t wide);

#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef int32_t (*abs_fn)(int32_t value);

#define P16(off) (*(const uint16_t *)&phy_param[off])

static inline uint16_t count_if_far(uint16_t count, int32_t diff)
{
    if (SLOT(236, abs_fn)(diff) >= 5)
        count++;
    return count;
}

uint32_t phy_rfcal_data_check_value(uint32_t recovery_arg, uint32_t data_addr, uint32_t check)
{
    uint8_t *data = (uint8_t *)data_addr;
    uint16_t *data16 = (uint16_t *)data_addr;
    int8_t stored[2], ref[2];
    uint16_t count = 0;
    uint32_t b, j, k, m;

    if ((uint8_t)check == 0) {
        rf_cal_data_recovery(recovery_arg);
        for (j = 0; j < 20; j++)
            data16[j] = P16(0x124 + 2 * j);
        for (j = 0; j < 12; j++)
            data16[20 + j] = P16(0x182 + 2 * j);
        data16[32] = P16(0x14c);
        data16[33] = P16(0x14e);
        data16[34] = P16(0x150);
        data16[35] = P16(0x152);
        data16[36] = P16(0x154);
        data16[37] = P16(0x156);
        data16[38] = P16(0x180);
        data[78] = phy_param[0x172];
        data[79] = phy_param[0x173];
        data[80] = phy_param[0x174];
        data[81] = phy_param[0x176];
        data[82] = phy_param[0x177];
        data[83] = phy_param[0x178];
        for (k = 0; k < 9; k++)
            data[84 + k] = phy_param[0x158 + k];
        return 0;
    }

    for (b = 0; b < 5; b++) {
        for (j = 0; j < 2; j++) {
            count = count_if_far(count, data16[4 * b + j] - P16(0x124 + 8 * b + 2 * j));
        }
    }
    for (b = 0; b < 3; b++) {
        for (j = 0; j < 2; j++) {
            count = count_if_far(count, data16[20 + 4 * b + j] - P16(0x182 + 8 * b + 2 * j));
        }
    }
    for (j = 0; j < 2; j++) {
        get_iq_value(stored, data16[32 + j], 0);
        get_iq_value(ref, P16(0x14c + 2 * j), 0);
        for (m = 0; m < 2; m++) {
            count = count_if_far(count, (int8_t)stored[m] - (int8_t)ref[m]);
        }
    }
    for (j = 0; j < 4; j++) {
        get_iq_value(stored, data16[34 + j], 1);
        get_iq_value(ref, P16(0x150 + 2 * j), 1);
        for (m = 0; m < 2; m++) {
            count = count_if_far(count, (int8_t)stored[m] - (int8_t)ref[m]);
        }
    }
    get_iq_value(stored, data16[38], 0);
    get_iq_value(ref, P16(0x180), 0);
    for (m = 0; m < 2; m++) {
        count = count_if_far(count, (int8_t)stored[m] - (int8_t)ref[m]);
    }
    for (k = 0; k < 3; k++) {
        count = count_if_far(count, (int8_t)data[78 + k] - (int8_t)phy_param[0x172 + k]);
    }
    for (k = 0; k < 3; k++) {
        count = count_if_far(count, (int8_t)data[81 + k] - (int8_t)phy_param[0x176 + k]);
    }
    for (k = 0; k < 9; k++)
        count = count_if_far(count, data[84 + k] - phy_param[0x158 + k]);
    return count;
}
