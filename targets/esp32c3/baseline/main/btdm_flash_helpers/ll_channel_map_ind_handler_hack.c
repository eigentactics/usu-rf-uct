/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing references .LC1 but does not contain its bytes. To preserve
 * the ets_printf call exactly, define the symbol below with the original
 * NUL-terminated format string from llc_chmap_upd.o. Because .LC1 is local
 * to that object, it cannot be resolved by name from a separate object.
 */
extern const char ll_channel_map_ind_handler_hack_lc1[] __asm__("w59_llc_chmap_upd_LC1");

extern const uint8_t *llc_env[];
extern int32_t g_bt_plf_log_level;

extern uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t proc_type);
extern uint32_t r_co_nb_good_le_channels(const uint8_t *channel_map);
extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern int ets_printf(const char *format, ...);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t value,
                                uint32_t link_id);
extern uint8_t *r_ke_msg_alloc(uint32_t msg_id, uint32_t dest_id,
                              uint32_t src_id, uint32_t size);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id,
                                 uint32_t state);
extern void r_llc_ch_map_up_proc_err_cb(void);
extern void r_llc_proc_reg(uint32_t link_id, uint32_t proc_type, void *proc);
extern void r_llc_rem_ch_map_proc_continue(uint32_t link_id, uint32_t state,
                                          uint32_t status);

/* Use a separate C identifier so the compiler retains the memcpy call. */
extern void *chmap_memcpy(void *dest, const void *src, size_t size)
    __asm__("memcpy");

typedef uint16_t chmap_u16 __attribute__((__may_alias__));
typedef uint32_t chmap_u32 __attribute__((__may_alias__));

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4 && sizeof(long) == 4,
               "This translation unit requires the RV32 ILP32 ABI");

static inline uint16_t chmap_load_u16(const void *p)
{
    return *(const volatile chmap_u16 *)p;
}

uint32_t ll_channel_map_ind_handler_hack(uint32_t link_id,
                                        const uint8_t *ind,
                                        uint32_t event_counter)
{
    const uint8_t *env = llc_env[link_id];

    if ((chmap_load_u16(env + 66) & 1u) != 0u)
        return 36u;

    if (r_llc_proc_id_get(link_id, 1u) != 0u)
        return 36u;

    const uint8_t *channel_map = ind + 1;
    if (r_co_nb_good_le_channels(channel_map) <= 1u)
        return 32u;

    if ((*(const volatile uint8_t *)(ind + 5) & 0xe0u) != 0u)
        return 32u;

    if ((uint16_t)(event_counter - chmap_load_u16(ind + 6)) <= 0x7ffeu) {
        const uint8_t *opts = r_sdk_config_get_opts_ext();

        if ((*(const volatile uint8_t *)(opts + 29) & 2u) != 0u)
            return 40u;

        if (g_bt_plf_log_level > 2) {
            ets_printf(ll_channel_map_ind_handler_hack_lc1, link_id,
                       event_counter, (uint32_t)chmap_load_u16(ind + 6));
        }

        r_ble_log_internal_x2(
            0x804f0084u,
            ((uint32_t)chmap_load_u16(ind + 6) << 16) | event_counter,
            link_id);
    }

    uint32_t task_id = (link_id << 8) | 1u;
    uint8_t *proc = r_ke_msg_alloc(269u, task_id, task_id, 16u);

    *(volatile uint8_t *)(proc + 4) = 6u;
    r_llc_proc_state_set(proc, link_id, 3u);
    *(volatile chmap_u32 *)proc =
        (uint32_t)(uintptr_t)&r_llc_ch_map_up_proc_err_cb;
    chmap_memcpy(proc + 8, channel_map, 5u);
    *(volatile chmap_u16 *)(proc + 14) = chmap_load_u16(ind + 6);

    r_llc_proc_reg(link_id, 1u, proc);
    r_llc_rem_ch_map_proc_continue(link_id, 3u, 0u);
    return 0u;
}
