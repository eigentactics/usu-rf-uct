#include <stdint.h>

struct phy_function_table {
    uint32_t reserved[0x270 / sizeof(uint32_t)];
    void (*slot_270)(uint32_t);
};

extern const volatile struct phy_function_table *volatile g_phyFuns;
extern uint8_t phy_param[];
extern void bt_txpwr_freq(uint8_t *calibration);

void ram_tester_bt_cali(uint32_t a0)
{
    uint8_t *calibration = phy_param + 0x179;
    volatile uint8_t *destination = calibration;

    for (uint32_t i = 0; i < 3; ++i) {
        const volatile uint8_t *source =
            (const volatile uint8_t *)(uintptr_t)(a0 + i);
        uint8_t current = destination[i];
        uint8_t adjustment = *source;
        destination[i] = (uint8_t)(current + adjustment);
    }

    g_phyFuns->slot_270(0);
    bt_txpwr_freq(calibration);
}
