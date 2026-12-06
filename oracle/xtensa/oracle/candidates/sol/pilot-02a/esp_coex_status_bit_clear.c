#include <stddef.h>
#include <stdint.h>

extern int coex_schm_status_bit_clear(uint32_t type, uint32_t status);
extern char dram1_5[], dram1_6[], dram1_7[], dram1_8[];
extern int coexist_printf(const char *format, ...);
extern void **g_coa_funcs_p;

int esp_coex_status_bit_clear(uint32_t type, uint32_t status)
{
    const char *format = NULL;

    switch (type) {
    case 0:
        format = dram1_5;
        break;
    case 1:
        if (status != 8 && status != 16 && status != 32)
            format = dram1_6;
        break;
    case 2:
        if (status != 16 && status != 32)
            format = dram1_7;
        break;
    case 4:
        if (status != 1)
            format = dram1_8;
        break;
    }

    if (format != NULL) {
        /* Xtensa uses the same representation for these pointer types. */
        union {
            void *slot;
            int (*is_in_isr)(void);
        } adapter = { .slot = g_coa_funcs_p[44 / 4] };

        int in_isr = adapter.is_in_isr();

        if (type == 0)
            coexist_printf(format, in_isr);
        else
            coexist_printf(format, in_isr, status);

        return 0x102;
    }

    coex_schm_status_bit_clear(type, status);
    return 0;
}
