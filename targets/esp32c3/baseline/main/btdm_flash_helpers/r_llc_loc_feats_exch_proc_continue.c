/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *volatile llc_env[];

extern void *r_llc_proc_get(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_llc_proc_state_get(void *proc);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern void llc_ll_feature_req_pdu_send(uint32_t link_id);
extern void r_llc_hci_feats_info_send(uint32_t link_id, uint32_t status,
                                     const void *features);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_assert_param(uint32_t link_id, uint32_t state,
                           const char *site, uint32_t line);

/* These declarations capture the raw RV32 a0 result of either tail call. */
extern uint32_t r_llc_proc_timer_set(uint32_t link_id, uint32_t proc_id,
                                     uint32_t enabled);
extern uint32_t r_llc_proc_unreg(uint32_t link_id, uint32_t proc_id);

/*
 * The listing does not contain the bytes of .LC0. Valid states (0 and 1)
 * do not reference it. To reproduce the unexpected-state diagnostic as
 * well, export the original constant as .LC0 when linking.
 */
extern const char assert_site[] __asm__("w59_llc_feat_exch_LC0") __attribute__((weak));

typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_llc_loc_feats_exch_proc_continue(uint32_t link_id, uint32_t status)
{
    unsigned char *env = llc_env[link_id];
    void *proc = r_llc_proc_get(link_id, 0);
    uint32_t state = r_llc_proc_state_get(proc);

    switch (state) {
    case 0:
        if ((*(const volatile alias_u16 *)(env + 66) & 0x0080u) == 0) {
            llc_ll_feature_req_pdu_send(link_id);
            r_llc_proc_state_set(proc, link_id, 1);
            return r_llc_proc_timer_set(link_id, 0, 1);
        }
        break;

    case 1:
        (void)r_llc_proc_timer_set(link_id, 0, 0);
        break;

    default:
        state = r_llc_proc_state_get(proc);
        r_ble_log_internal_x1(UINT32_C(0x804f00aa), (state << 8) | link_id);
        state = r_llc_proc_state_get(proc);
        r_assert_param(link_id, state, assert_site, 260);
        status = 31;
        break;
    }

    if (((const volatile unsigned char *)proc)[8] != 0) {
        r_llc_hci_feats_info_send(link_id, status, env + 48);
        ((volatile unsigned char *)env)[69] &= 0xfbu;
    }

    return r_llc_proc_unreg(link_id, 0);
}
