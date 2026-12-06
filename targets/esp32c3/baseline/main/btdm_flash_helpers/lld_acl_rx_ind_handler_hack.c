/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The word at llc_hci.o's .LANCHOR0 is that member's global
   ble_acl_data_rx_cb (.bss.ble_acl_data_rx_cb, 4 bytes). */
typedef void (*acl_rx_callback_t)(uint32_t, uintptr_t, uint32_t);
extern acl_rx_callback_t volatile ble_acl_data_rx_cb;

extern void *llc_env[];
extern const void *r_llc_enc_state_get(void);
extern const void *r_sdk_config_get_opts(void);
extern const void *r_sdk_config_get_opts_ext(void);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_util_buf_rx_free(uint32_t, uint32_t);
extern void r_llc_disconnect(uint32_t, uint32_t, uint32_t);
extern void *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern void r_hci_send_2_host(void *);
extern void r_llc_le_ping_restart_hack(uint32_t);

/* Native little-endian accesses to aligned firmware fields. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t load8(const void *base, unsigned offset)
{
    return ((const volatile unsigned char *)base)[offset];
}

static uint16_t load16(const void *base, unsigned offset)
{
    return *(const volatile alias_u16 *)((const unsigned char *)base + offset);
}

static uint32_t load32(const void *base, unsigned offset)
{
    return *(const volatile alias_u32 *)((const unsigned char *)base + offset);
}

static void store16(void *base, unsigned offset, uint16_t value)
{
    *(volatile alias_u16 *)((unsigned char *)base + offset) = value;
}

static void store32(void *base, unsigned offset, uint32_t value)
{
    *(volatile alias_u32 *)((unsigned char *)base + offset) = value;
}

int lld_acl_rx_ind_handler_hack(uint32_t msg_id, const void *ind,
                               uint32_t dest_id, uint32_t src_id)
{
    (void)msg_id;
    (void)src_id;

    const uint32_t link = dest_id >> 8;
    void *volatile *const slot = &llc_env[link];
    const void *const saved_env = *slot;
    const void *const enc_state = r_llc_enc_state_get();
    const void *const opts = r_sdk_config_get_opts();

    const void *current_env;
    if (link >= load8(opts, 13) ||
        (current_env = *slot) == 0 ||
        (load8(current_env, 68) & 3u) == 3u) {
        const uint32_t length = load16(ind, 8);
        r_ble_log_internal_x1(UINT32_C(0x608f00ae), (length << 8) | link);
    } else {
        const uint32_t flags = load8(saved_env, 68);
        /* RV32 register shifts use the low five bits of the shift count. */
        if ((flags & 3u) != 0 &&
            (((uint32_t)load16(enc_state, 0) >> (link & 31u)) & 1u) == 0) {
            r_ble_log_internal_x1(UINT32_C(0x808f00af), (flags << 8) | link);
            r_llc_disconnect(link, 61, 1);
        } else {
            void *const msg = r_ke_msg_alloc(0x1106, link, 0, 12);
            uint32_t header = load16(msg, 0);
            const uint32_t llid = load8(ind, 10);

            header &= 0xf000u;
            header |= link;
            header &= 0x0fffu;
            header |= llid == 2 ? 0x2000u : 0x1000u;

            const uint16_t rx_offset = load16(ind, 0);
            store16(msg, 0, (uint16_t)header);
            const uint16_t length = load16(ind, 8);
            store16(msg, 4, rx_offset);
            store16(msg, 2, length);

            const uintptr_t data = r_emi_get_mem_addr_by_offset(rx_offset);
            store32(msg, 8, (uint32_t)data);
            r_hci_send_2_host(msg);

            const void *const opts_ext = r_sdk_config_get_opts_ext();
            if (load8(opts_ext, 32) != 0)
                r_llc_le_ping_restart_hack(link);

            const acl_rx_callback_t callback = ble_acl_data_rx_cb;
            if (callback != 0) {
                const uint32_t kind = load8(ind, 10) == 2 ? 2u : 1u;
                const uint32_t callback_length = load16(ind, 8);
                const uintptr_t callback_data = load32(msg, 8);
                callback(kind, callback_data, callback_length);
            }
            return 0;
        }
    }

    const uint32_t buffer = load32(ind, 4);
    const uint32_t rx_offset = load16(ind, 0);
    r_ble_util_buf_rx_free(rx_offset, buffer);
    return 0;
}
