#include <stdint.h>
#define REG(a) (*(volatile uint32_t *)(a))
extern void phy_i2c_enter_critical(void);
extern void phy_i2c_exit_critical(void);
static void reset_one(uint32_t address)
{
    if (REG(address) & (1u << 25)) {
        REG(address) = 1u << 26;
        while (REG(address) & (1u << 25)) {
        }
    }
}
void ram_i2c_master_reset(void)
{
    phy_i2c_enter_critical();
    reset_one(0x6000e000);
    reset_one(0x6000e004);
    phy_i2c_exit_critical();
}
