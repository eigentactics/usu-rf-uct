/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly names the assertion string as .LC0 but does not show
 * its bytes. Override this literal if .LC0 contains a different spelling
 * or a source path.
 */
#ifndef LLC_CHMAP_UPD_ASSERT_FILE
#define LLC_CHMAP_UPD_ASSERT_FILE "llc_chmap_upd.c"
#endif

extern unsigned char *llc_env[];

extern unsigned char *r_llc_proc_get(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_llc_proc_state_get(const void *proc);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t arg1, uint32_t arg2);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t arg1);
extern const unsigned char *r_llm_master_ch_map_get(void);
extern uint32_t r_co_nb_good_le_channels(const unsigned char *map);
extern uint32_t r_lld_con_event_counter_get(uint32_t link_id);
extern uint32_t r_lld_con_ch_map_update(uint32_t link_id,
                                      const unsigned char *map,
                                      uint32_t instant);
extern void llc_llcp_ch_map_update_ind_pdu_send(uint32_t link_id,
                                             uint32_t instant,
                                             const unsigned char *map);

/* These ABI declarations capture the a0 value left by each terminal call. */
extern uint32_t abi_proc_unreg(uint32_t, uint32_t)
    __asm__("r_llc_proc_unreg");
extern uint32_t abi_proc_state_set(void *, uint32_t, uint32_t)
    __asm__("r_llc_proc_state_set");
extern uint32_t abi_assert_param(uint32_t, uint32_t, const char *, uint32_t)
    __asm__("r_assert_param");

/* Keep the archive's external calls even for constant-size operations. */
extern void *abi_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int abi_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t halfword __attribute__((__may_alias__));

uint32_t r_llc_loc_ch_map_proc_continue_hack(uint32_t link_id,
                                            uint32_t expected_state,
                                            uint32_t status)
{
    unsigned char *env = llc_env[link_id];
    volatile halfword *flags = (volatile halfword *)(env + 66);
    unsigned char *proc = r_llc_proc_get(link_id, 0);
    uint32_t state;
    uint32_t result;

    r_ble_log_internal_x2(UINT32_C(0x404f007d),
                         (expected_state << 24) | (link_id << 16) | *flags,
                         status);

    if (r_llc_proc_state_get(proc) != expected_state) {
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(UINT32_C(0x804f007e),
                             (expected_state << 16) | (state << 8) | link_id);
        goto unregister;
    }

    state = r_llc_proc_state_get(proc);
    switch (state) {
    case 0: {
        _Alignas(8) unsigned char map[5];
        uint32_t good;
        uint32_t minimum;
        uint16_t saved_flags;
        uint32_t counter;
        uint16_t instant;
        unsigned char *proc_map = proc + 8;
        volatile halfword *proc_instant = (volatile halfword *)(proc + 14);
        int different;

        abi_memcpy(map, r_llm_master_ch_map_get(), sizeof map);
        good = r_co_nb_good_le_channels(map);
        minimum = env[31];

        if (good < minimum) {
            for (unsigned int channel = 0; channel < 37; ++channel) {
                unsigned char *byte = &map[channel >> 3];
                unsigned int bit = 1u << (channel & 7u);

                if ((*byte & bit) == 0) {
                    *byte = (unsigned char)(*byte | bit);
                    good = (uint8_t)(good + 1u);
                    if (good >= minimum)
                        break;
                }
            }
        }

        different = abi_memcmp(env + 8, map, sizeof map);
        saved_flags = *flags;
        if (different == 0)
            goto unregister;

        *flags = (uint16_t)(saved_flags | 0x0010u);
        counter = r_lld_con_event_counter_get(link_id);
        instant = (uint16_t)(counter + *(const halfword *)(env + 16) + 9u);
        *proc_instant = instant;
        abi_memcpy(proc_map, map, sizeof map);

        if (r_lld_con_ch_map_update(link_id, proc_map, instant) != 0) {
            r_ble_log_internal_x1(UINT32_C(0x804f007f), link_id);
            goto unregister;
        }

        llc_llcp_ch_map_update_ind_pdu_send(link_id, *proc_instant, proc_map);
        return abi_proc_state_set(proc, link_id, 1);
    }

    case 1:
        abi_memcpy(env + 8, proc + 8, 5);
        goto unregister;

    default:
        state = r_llc_proc_state_get(proc);
        return abi_assert_param(link_id, state, LLC_CHMAP_UPD_ASSERT_FILE, 210);
    }

unregister:
    *flags = (uint16_t)(*flags & 0xffefu);
    result = abi_proc_unreg(link_id, 0);
    *flags = (uint16_t)(*flags & 0xfeffu);
    return result;
}
