/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t bss_s_coex_rom_data_init;   /* retail static flag */
extern void *coex_env_ptr, *coex_schm_env_ptr, *coex_pti_tab_ptr, *g_coex_param_ptr;   /* ROM data */
extern uint32_t coex_env[4];
extern uint8_t coex_schm_env[64], coex_pti_tab[43];
extern uint32_t g_coex_param[5];

void coex_rom_data_init(void)
{
    if (bss_s_coex_rom_data_init)
        return;
    coex_env_ptr = coex_env;
    coex_schm_env_ptr = coex_schm_env;
    coex_pti_tab_ptr = coex_pti_tab;
    g_coex_param_ptr = g_coex_param;
    bss_s_coex_rom_data_init = 1;
}
