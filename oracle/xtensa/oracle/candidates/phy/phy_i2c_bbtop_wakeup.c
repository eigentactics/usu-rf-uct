/* Written by a Claude subagent (s3-lane writer batch B) from the ESP32-S3 retail disassembly of
 * libphy.a phy_i2c.o .iram1. */
#include <stdint.h>

typedef uint32_t (*phy_i2c_read_fn)(uint32_t block, uint32_t host, uint32_t reg);

/* external function, prototype not recovered: phy_i2c_init2 */
extern void phy_i2c_init2(void);
/* external storage, type not recovered: g_phyFuns (pointer to a table of function pointers) */
extern phy_i2c_read_fn *g_phyFuns;

void phy_i2c_bbtop_wakeup(void)
{
    /* slot 0x188 / 4 = 98 */
    uint32_t r4 = g_phyFuns[98](103, 0, 4);
    uint32_t r6 = g_phyFuns[98](103, 0, 6);

    if (r4 == 16 && r6 == 16)
        phy_i2c_init2();
}
