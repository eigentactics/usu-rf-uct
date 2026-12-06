#include <stddef.h>
#include <stdint.h>

extern uint8_t coex_schm_env[64];
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);
extern char dram1_6[];
extern const char rodata___func___0[];
extern int coexist_printf(const char *format, ...);
extern void **g_coa_funcs_p;

int coex_wifi_channel_get(uint8_t *primary, uint8_t *secondary)
{
    if (primary == NULL || secondary == NULL) {
        int (*is_in_isr)(void) = (int (*)(void))g_coa_funcs_p[44 / 4];
        int in_isr = is_in_isr();

        coexist_printf(dram1_6, in_isr, rodata___func___0);
        return 0x102;
    }

    if (coex_schm_lock() != 0) {
        return -1;
    }

    volatile uint8_t *env = coex_schm_env;
    uint8_t primary_channel = env[24];
    *(volatile uint8_t *)primary = primary_channel;
    uint8_t secondary_channel = env[25];
    *(volatile uint8_t *)secondary = secondary_channel;

    coex_schm_unlock();
    return 0;
}
