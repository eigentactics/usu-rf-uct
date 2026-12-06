#include <stdint.h>

typedef uint32_t (*phy_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

struct phy_function_table {
    uint8_t reserved[0x190];
    phy_write_fn write;
};

extern const volatile struct phy_function_table *volatile g_phyFuns;

uint32_t write_rfpll_sdm(uint32_t addr)
{
    const volatile uint8_t *const bytes = (const volatile uint8_t *)(uintptr_t)addr;
    const volatile struct phy_function_table *table = g_phyFuns;
    table->write(99, 1, 0, 7);

    table = g_phyFuns;
    uint32_t value = bytes[0];
    table->write(99, 1, 3, value);

    table = g_phyFuns;
    value = bytes[1];
    table->write(99, 1, 4, value);

    table = g_phyFuns;
    value = bytes[2];
    table->write(99, 1, 5, value);

    table = g_phyFuns;
    return table->write(99, 1, 0, 23);
}
