/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 initialization.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct ieee802154_init {
    const void *addresses;
    uint32_t ack_config[2];
    uint32_t timings[7];
};

extern uint32_t sli_rail_a77723a7d20772fe7f5c5bac377eb770(void *handle, const void *config);
extern void sl_rail_set_state_timing(void *handle, const uint32_t *timings);
extern uint32_t sli_rail_78eaa84173e85419c123802d17d70cee(void *handle, const uint32_t *ack);
extern uint32_t sli_rail_c141602218ed06e17bb09de10ef4b9a3(void *handle, const void *options);
extern uint32_t sli_rail_bd523e50f8dd0476bd448bb4ab0a0bba(void *handle);
extern void sli_rail_7ccc3c14971040883cbefc15a5cc66b4(void *handle, const void *addresses);
extern const uint8_t sli_rail_c31703a7fdcc05c41a79c5dab844e34f[];

uint32_t sl_rail_ieee802154_init(void *handle, const struct ieee802154_init *config)
{
    uint32_t status = sli_rail_a77723a7d20772fe7f5c5bac377eb770(handle, config);
    if (status) {
        return status;
    }

    uint32_t timings[7];
    const volatile uint32_t *source = config->timings;
    for (unsigned i = 0; i < 7; ++i) {
        timings[i] = source[i];
    }
    sl_rail_set_state_timing(handle, timings);
    status = sli_rail_78eaa84173e85419c123802d17d70cee(handle, config->ack_config);
    if (!status) {
        status = sli_rail_c141602218ed06e17bb09de10ef4b9a3(handle, sli_rail_c31703a7fdcc05c41a79c5dab844e34f);
        if (!status) {
            status = sli_rail_bd523e50f8dd0476bd448bb4ab0a0bba(handle);
        }
    }
    sli_rail_7ccc3c14971040883cbefc15a5cc66b4(handle, config->addresses);
    return status;
}

extern __typeof__(sl_rail_ieee802154_init) RAIL_IEEE802154_Init __attribute__((alias("sl_rail_ieee802154_init")));
