/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly gives relocations for the strings, not their contents.
 * When linking this replacement, expose the original objects under these
 * aliases: proxy_solic_lc44 through proxy_solic_lc48 for .LC44 through
 * .LC48, and proxy_solic_func_name for __func__.0. Likewise, expose the
 * original solicitation state and solic_timeout if they are local. Do not
 * create separate copies of the state.
 */
extern const char proxy_solic_lc44[];
static const char proxy_solic_lc45[] = "solic_rx_rpl";
static const char proxy_solic_lc46[] = "./core/proxy_solic.c";
static const char proxy_solic_lc48[] = "solic_tx_src";
static const char proxy_solic_func_name[] = "bt_mesh_proxy_solic_init";

extern void *solic_rx_rpl;
extern void *solic_tx_src;
extern uint16_t solic_adv_net_idx;

struct solic_timer_object;
extern struct solic_timer_object solic_timer;
extern void solic_timeout(void *);

/* ABI-facing declarations for the ESP32-C3 RV32 ILP32 target. */
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern void *bt_mesh_ext_calloc(size_t);
extern void bt_mesh_lib_log_debug(const char *, ...);
extern void bt_mesh_lib_log_error(const char *, ...);
extern int bt_mesh_timer_alloc(struct solic_timer_object *, void (*)(void *));
extern _Noreturn void __assert_func(const char *, int, const char *,
                                   const char *);

typedef uint32_t word_at_offset __attribute__((__may_alias__));
typedef uint16_t halfword_at_offset __attribute__((__may_alias__));
typedef void (*ext_slot_fn)(uintptr_t, uintptr_t, uintptr_t);
typedef ext_slot_fn slot_at_offset __attribute__((__may_alias__));

static uint32_t solic_config_flags(void)
{
    const void *config = bt_mesh_ext_config_get();
    return *(const volatile word_at_offset *)config;
}

static size_t solic_allocation_size(size_t offset)
{
    const unsigned char *config = bt_mesh_ext_config_get();
    return (size_t)*(const volatile halfword_at_offset *)(config + offset) * 8u;
}

int bt_mesh_proxy_solic_init(void)
{
    unsigned int rx_enabled = (solic_config_flags() >> 8) & 1u;
    unsigned int tx_enabled = (solic_config_flags() >> 9) & 1u;

    bt_mesh_lib_log_debug("ProxySolicInit, Rx %u Tx %u", rx_enabled, tx_enabled);

    if (solic_config_flags() & 0x100u) {
        void *rx = bt_mesh_ext_calloc(solic_allocation_size(16));
        solic_rx_rpl = rx;
        if (rx == NULL) {
            __assert_func(proxy_solic_lc46, 516, proxy_solic_func_name,
                          proxy_solic_lc45);
        }

        solic_adv_net_idx = UINT16_MAX;
        if (bt_mesh_timer_alloc(&solic_timer, solic_timeout) != 0) {
            bt_mesh_lib_log_error("Failed to create a solic timer");
            return -22;
        }

        if (solic_config_flags() & 0x2u) {
            const unsigned char *funcs = bt_mesh_ext_funcs_get();
            ext_slot_fn call = *(const volatile slot_at_offset *)(funcs + 280);
            call(0, 5, 0);
        }
    }

    if (solic_config_flags() & 0x200u) {
        void *tx = bt_mesh_ext_calloc(solic_allocation_size(18));
        solic_tx_src = tx;
        if (tx == NULL) {
            __assert_func(proxy_solic_lc46, 535, proxy_solic_func_name,
                          proxy_solic_lc48);
        }
    }

    return 0;
}
