#include <stdint.h>

struct phy_function_table {
    uint8_t reserved_0x000[0x004];
    void (*slot_0x004)(void);
    uint8_t reserved_0x008[0x02c - 0x008];
    void (*slot_0x02c)(uint32_t, uint32_t, uint32_t);
    uint8_t reserved_0x030[0x248 - 0x030];
    void (*slot_0x248)(void);
};

extern volatile uint8_t phy_param[];
extern const volatile struct phy_function_table *volatile g_phyFuns;

void phy_rx_table_init(void)
{
    phy_param[0x1f6] = 82;
    phy_param[0x1f5] = 76;

    for (uint32_t index = 0; index < 82; ++index) {
        g_phyFuns->slot_0x02c(UINT32_C(0x00010080),
                             UINT32_C(0x40200000), index);
    }

    g_phyFuns->slot_0x248();
    g_phyFuns->slot_0x004();
}
