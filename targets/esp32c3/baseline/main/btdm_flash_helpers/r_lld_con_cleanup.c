/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uintptr_t alias_addr __attribute__((__may_alias__));

extern uint8_t *volatile lld_con_env[];
extern volatile uint8_t g_event_empty[];
extern const volatile uint8_t sdk_cfg_priv_opts[];

extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_sch_slice_per_remove(uint32_t, uint32_t);
extern void r_ke_free(void *);
extern void r_bt_rtp_deregister_rule_cs_idx(uint32_t);
extern uint32_t r_bt_rma_deregister_rule_cs_idx(uint32_t);
extern void *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_ke_msg_send(void *);
extern void r_ke_msg_send_basic(uint32_t, uint32_t, uint32_t);
extern void *r_co_list_pop_front(void *);
extern void r_ble_util_buf_llcp_tx_free(uint32_t);
extern void r_ble_util_buf_acl_tx_free_in_isr(uint32_t);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);

/* .LC0 of lld_con.o (assert file name), exported by the archive rewrite. */
extern const char r_lld_con_cleanup_lc0[] __asm__("w59_lld_con_LC0");

static inline uint16_t load_u16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uintptr_t load_addr(const volatile uint8_t *p)
{
    return *(const volatile alias_addr *)p;
}

uint32_t r_lld_con_cleanup(uint32_t link, uint32_t notify, uint32_t reason)
{
    uint8_t *volatile *slot = &lld_con_env[link];
    uint8_t *env = *slot;
    volatile uint8_t *e = env;

    if (env == NULL)
        return link;

    uint32_t log_143 = e[143];
    uint32_t log_146 = e[146];
    uint32_t flags = load_u16((uintptr_t)(env + 132));
    uint32_t log_124 = load_u16((uintptr_t)(env + 124));

    r_ble_log_internal_x3(
        0x4003010au,
        (flags >> 1) & 1u,
        (notify << 24) | (link << 16) | log_124,
        (log_146 << 16) | (log_143 << 8) | reason);

    if (notify != 0) {
        uint32_t dest = (link << 8) | 1u;
        volatile uint8_t *msg = r_ke_msg_alloc(530, dest, 255, 1);
        *msg = (uint8_t)reason;
        r_ke_msg_send((void *)msg);

        void *list = env + 40;
        void *node = r_co_list_pop_front(list);

        while (e[146] != 0) {
            uint32_t group = e[142];
            uint32_t cursor = e[144];
            uint32_t offset = 14u * (uint8_t)(9u * group + cursor);
            uintptr_t base = r_emi_get_mem_addr_by_offset(0x1400);
            uint32_t kind = load_u16(base + offset + 2u) & 3u;

            if (kind == 3) {
                base = r_emi_get_mem_addr_by_offset(0x1400);
                r_ble_util_buf_llcp_tx_free(load_u16(base + offset + 4u));
                if (load_addr(e + 36) != 0)
                    r_assert_err(0, r_lld_con_cleanup_lc0, 2203);
            } else if (kind == 0) {
                r_assert_err(0, r_lld_con_cleanup_lc0, 2212);
            }

            e[146] = (uint8_t)(e[146] - 1u);
            e[144] = (uint8_t)((e[144] + 1u) & 1u);
        }

        uintptr_t pending = load_addr(e + 36);
        if (pending != 0)
            r_ble_util_buf_llcp_tx_free(load_u16(pending + 4u));

        while (node != NULL) {
            r_ble_util_buf_acl_tx_free_in_isr(
                load_u16((uintptr_t)node + 4u));
            if (sdk_cfg_priv_opts[65] != 0)
                r_ke_msg_send_basic(526, dest, 255);
            node = r_co_list_pop_front(list);
        }
    }

    r_sch_slice_per_remove(4, link);
    r_ke_free(*slot);
    *slot = NULL;
    g_event_empty[link] = 0;
    r_bt_rtp_deregister_rule_cs_idx(link);
    return r_bt_rma_deregister_rule_cs_idx(link);
}
