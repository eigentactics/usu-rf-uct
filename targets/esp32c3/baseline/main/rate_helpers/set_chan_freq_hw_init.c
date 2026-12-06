#include <stdint.h>
#include "phy/regs.h"

#include "phy/phy_param.h"

extern uint32_t get_bias_ref_code(void);
extern void get_rf_freq_init(void);
extern uint32_t freq_i2c_data_write(void);

typedef uint16_t alias_uint16_t __attribute__((__may_alias__));

uint32_t set_chan_freq_hw_init(uint32_t arg0, uint32_t arg1)
{
    volatile uint32_t *const reg_3509c =
        (volatile uint32_t *)(uintptr_t)0x6003509cu;
    volatile uint32_t *const reg_0e0c4 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);

    uint32_t bias = get_bias_ref_code();
    *(alias_uint16_t *)(void *)(PHY_PARAM_BYTES + 0xde) = (uint16_t)bias;

    get_rf_freq_init();
    uint32_t result = freq_i2c_data_write();

    *reg_3509c = (*reg_3509c & 0x0000ffffu) | 0x0c800000u;

    *reg_0e0c4 = (*reg_0e0c4 & 0xfff0ffffu) | ((arg0 & 0x0fu) << 16);
    *reg_0e0c4 = (*reg_0e0c4 & 0xff0fffffu) | ((arg1 & 0x0fu) << 20);
    *reg_0e0c4 = *reg_0e0c4 | 0x01000000u;
    *reg_0e0c4 = *reg_0e0c4 | 0x40000000u;
    *reg_0e0c4 = *reg_0e0c4 & 0xdfffffffu;

    return result;
}
