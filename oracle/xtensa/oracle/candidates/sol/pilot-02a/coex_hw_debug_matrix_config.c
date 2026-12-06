#include <stdint.h>

extern char dram1_4[];
extern int coexist_printf(const char *format, ...);
extern void **g_coa_funcs_p;

int coex_hw_debug_matrix_config(uint32_t event)
{
    /* Xtensa uses the same representation for data and function pointers. */
    union {
        void *slot;
        int32_t (*configure)(uint32_t, uint32_t, uint32_t);
        int64_t (*get_time)(void);
    } adapter;
    void **table = g_coa_funcs_p;
    int status = 0x102;

    if (event <= 1) {
        adapter.slot = table[68 / 4];
        status = adapter.configure(event, 33, event == 0);
        if (status == 0) {
            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)UINT32_C(0x600350a4);
            *reg |= UINT32_C(7);
            return status;
        }
    }

    adapter.slot = g_coa_funcs_p[44 / 4];
    uint32_t timestamp = (uint32_t)adapter.get_time();
    coexist_printf(dram1_4, timestamp, event, status);
    return status;
}
