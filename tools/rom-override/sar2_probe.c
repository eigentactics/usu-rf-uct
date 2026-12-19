// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
//
// C3_SAR2_PROBE (opt-in, with C3_COVERAGE and C3_ROM_OVERRIDE; evidence/c3-snowball-08/libphy):
// whether rom1_phy_i2c_init1 takes its ADC_SAR2_INITIAL_CODE fallback (rom_i2c_sar2_init_code) on a
// cold boot. Linked with --wrap=rom1_phy_i2c_init1 and --wrap=rom_i2c_sar2_init_code, so the graded
// sources are compiled unchanged. On the first rom1_phy_i2c_init1 call it records the HIGH field of
// ADC_SAR2_INITIAL_CODE (I2C_SAR_ADC block, reg 4 [3:0], the value the graded body tests) before the
// body runs, and whether the body then called rom_i2c_sar2_init_code. It prints one line,
//     SAR2 field=0x<high> fallback=<0|1>
// after that first call and again every 2 s for 60 s, so a serial port opened after the first boot's
// early output still sees it.
#include <stdint.h>
#include "esp_private/regi2c_ctrl.h"
#include "esp_rom_sys.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define SAR2_BLOCK 0x69u
#define SAR2_HOSTID 0u
#define SAR2_HIGH_REG 4u

uint32_t __real_rom1_phy_i2c_init1(void);
uint32_t __real_rom_i2c_sar2_init_code(uint32_t code);

static volatile int sar2_recorded;
static volatile uint8_t sar2_field;
static volatile uint8_t sar2_fallback;
static volatile uint8_t sar2_in_first_call;

uint32_t __wrap_rom_i2c_sar2_init_code(uint32_t code)
{
    if (sar2_in_first_call) {
        sar2_fallback = 1;
    }
    return __real_rom_i2c_sar2_init_code(code);
}

static void sar2_task(void *arg)
{
    (void)arg;
    for (int i = 0; i < 30; i++) {
        esp_rom_printf("SAR2 field=0x%x fallback=%d\n", sar2_field, sar2_fallback);
        vTaskDelay(pdMS_TO_TICKS(2000));
    }
    vTaskDelete(NULL);
}

uint32_t __wrap_rom1_phy_i2c_init1(void)
{
    if (sar2_recorded) {
        return __real_rom1_phy_i2c_init1();
    }
    sar2_recorded = 1;
    sar2_field = regi2c_ctrl_read_reg_mask(SAR2_BLOCK, SAR2_HOSTID, SAR2_HIGH_REG, 3, 0);
    sar2_in_first_call = 1;
    uint32_t result = __real_rom1_phy_i2c_init1();
    sar2_in_first_call = 0;
    esp_rom_printf("SAR2 field=0x%x fallback=%d\n", sar2_field, sar2_fallback);
    xTaskCreate(sar2_task, "sar2", 2048, NULL, 1, NULL);
    return result;
}
