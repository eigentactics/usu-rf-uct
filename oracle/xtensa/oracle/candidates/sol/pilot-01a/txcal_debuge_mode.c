#include <stdint.h>

struct phy_function_table {
    unsigned char reserved_000[0x44];
    uint32_t (*slot_044)(uint32_t);
    unsigned char reserved_048[0xdc - 0x48];
    uint32_t (*slot_0dc)(uint32_t);
    unsigned char reserved_0e0[0xe8 - 0xe0];
    uint32_t (*slot_0e8)(uint32_t);
    unsigned char reserved_0ec[0x1b0 - 0xec];
    uint32_t (*slot_1b0)(uint32_t);
    unsigned char reserved_1b4[0x1c8 - 0x1b4];
    uint32_t (*slot_1c8)(uint32_t, uint32_t);
    uint32_t (*slot_1cc)(const uint16_t *);
};

extern unsigned char phy_param[];
extern const volatile struct phy_function_table *volatile g_phyFuns;

uint32_t txcal_debuge_mode(uint32_t arg0, uint32_t arg1,
                           uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    uint32_t index = *(const volatile uint8_t *)(phy_param + 0x20c);
    uint32_t setting = *(const volatile uint8_t *)(phy_param + 0x0e + index);
    uint32_t value =
        *(const volatile uint16_t *)(phy_param + 0x20 + 2u * index);

    uint32_t result = g_phyFuns->slot_044(1);
    (void)g_phyFuns->slot_1b0(result);
    (void)g_phyFuns->slot_1c8(setting, value);
    uint32_t dco_index = (uint16_t)g_phyFuns->slot_0dc(value);

    const volatile struct phy_function_table *table = g_phyFuns;
    const uint16_t *dco_entry =
        (const uint16_t *)(phy_param + 0x124 + 8u * dco_index);
    result = table->slot_1cc(dco_entry);

    uint32_t (*final_call)(uint32_t) = g_phyFuns->slot_0e8;
    (void)final_call(result);
    return (uint32_t)(uintptr_t)final_call;
}
