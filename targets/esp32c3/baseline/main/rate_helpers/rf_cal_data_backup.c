#include <stdint.h>

extern uint32_t phy_rfcal_data_sub(uint32_t base, uint32_t mode);

/* addr is the calibration data the phy_param image is saved to. */
uint32_t rf_cal_data_backup(uint32_t addr)
{
    phy_rfcal_data_sub(addr, 1);
    return 0;
}
