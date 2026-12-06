/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly does not include the bytes of .LC49. Bind the reference
 * below to the original format string, not a guessed replacement. If
 * .LC49 or any of the solic_* objects are local to proxy_solic.c.o, they
 * must be made visible to this replacement at link time.
 */

extern const void *bt_mesh_ext_config_get(void);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void bt_mesh_timer_free(void *timer);
extern void bt_mesh_ext_free(void *ptr);

extern unsigned char solic_timer[];
extern void *volatile solic_rx_rpl;
extern volatile uint16_t solic_adv_net_idx;
extern void *volatile solic_tx_src;

typedef uint32_t config_word_t __attribute__((__may_alias__));

static uint32_t solic_config_word(void)
{
    const void *config = bt_mesh_ext_config_get();
    return *(const volatile config_word_t *)config;
}

int bt_mesh_proxy_solic_deinit(void)
{
    int rx_enabled = (int)((solic_config_word() >> 8) & 1u);
    int tx_enabled = (int)((solic_config_word() >> 9) & 1u);

    bt_mesh_lib_log_debug("ProxySolicDeinit, Rx %u Tx %u", rx_enabled, tx_enabled);

    if (solic_config_word() & (1u << 8)) {
        bt_mesh_timer_free(solic_timer);

        void *rpl = solic_rx_rpl;
        solic_adv_net_idx = UINT16_MAX;
        bt_mesh_ext_free(rpl);
        solic_rx_rpl = 0;
    }

    if (solic_config_word() & (1u << 9)) {
        bt_mesh_ext_free(solic_tx_src);
        solic_tx_src = 0;
    }

    return 0;
}
