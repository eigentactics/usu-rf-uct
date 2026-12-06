#include <stdint.h>

typedef uint32_t (*phy_cal_status_fn)(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t);

struct phy_function_table {
    unsigned char preceding_slots[0x194];
    phy_cal_status_fn status;
};

extern const volatile struct phy_function_table *volatile g_phyFuns;
extern void ets_delay_us(uint32_t us);
extern void phy_printf(const char *format, ...);

void wait_rfpll_cal_end(void)
{
    for (unsigned int attempt = 0; attempt < 100; ++attempt) {
        ets_delay_us(20);

        phy_cal_status_fn read_status = g_phyFuns->status;
        if (read_status(98, 1, 7, 1, 1) != 0) {
            return;
        }

        if (attempt == 99) {
            phy_printf("error: pll_cal exceeds 2ms!!!\n");
        }
    }
}
