/*
 * Reconstructed EFR32xG21 RAIL transmit-power dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t address_field_t __attribute__((may_alias));
typedef int16_t power_field_t __attribute__((may_alias));

struct pa_power_setting {
    uint32_t setting;
    int16_t power_ddbm;
};

struct pa_config {
    uint8_t mode;
    uint8_t padding;
    uint16_t voltage;
    uint16_t ramp_time;
};

extern const volatile uint8_t sli_rail_3_pa;
extern uint32_t sl_railcb_convert_ddbm_to_power_setting_entry(void *handle, int16_t power,
                                                             uint8_t mode, int16_t maximum,
                                                             struct pa_power_setting *result);
extern uint32_t RAIL_GetTxPowerConfig(void *handle, struct pa_config *config);
extern uint8_t RAIL_ConvertDbmToRaw(void *handle, uint8_t mode, int16_t power);
extern uint32_t sli_rail_cd62b828417e3475c6b58e9a311685cc(void *handle, uint8_t level, uint32_t defer);
extern uint32_t sli_rail_63a89db964f651a01db7d72312883c55(void *handle, uint8_t level);

uint32_t sli_rail_984b4b7d4bcd6e72d28d953fbc3f5c82(void *handle, int16_t power,
                                                  uint32_t update_channel, uint32_t defer)
{
    const volatile unsigned char *cached = handle;
    if (sli_rail_3_pa) {
        uintptr_t channel = *(const volatile address_field_t *)(cached + 224);
        if (channel == 0) {
            return 0;
        }
        int16_t maximum = *(const volatile power_field_t *)(channel + 18);
        struct pa_power_setting setting;
        return sl_railcb_convert_ddbm_to_power_setting_entry(handle, power, 0, maximum, &setting);
    }
    _Alignas(uint32_t) struct pa_config config;
    RAIL_GetTxPowerConfig(handle, &config);
    uint8_t level = RAIL_ConvertDbmToRaw(handle, config.mode, power);
    if (update_channel) {
        return sli_rail_63a89db964f651a01db7d72312883c55(handle, level);
    }
    return sli_rail_cd62b828417e3475c6b58e9a311685cc(handle, level, defer);
}
