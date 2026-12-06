/* Written by a Claude subagent (s3-lane writer batch B) from the ESP32-S3 retail disassembly of
 * libphy.a phy_tsens.o .text.ram_tsens_temp_read. */
#include <stdint.h>

/* external function, prototype not recovered: phy_get_tsens_value */
extern uint32_t phy_get_tsens_value(void);
/* external storage, type not recovered: phy_param */
extern uint16_t phy_param[]; /* halfword view; byte offset 146 = index 73 */

uint32_t ram_tsens_temp_read(void)
{
    uint32_t v = phy_get_tsens_value();

    phy_param[146 / 2] = (uint16_t)v;
    return v;
}
