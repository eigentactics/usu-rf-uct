/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef void (*alias_callback)(void) __attribute__((__may_alias__));

extern unsigned char *volatile llc_env[];
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_llc_cmd_stat_send(uint32_t, uint32_t, uint32_t);
extern void *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_llc_proc_state_set(void *, uint32_t, uint32_t);
extern void r_llc_loc_encrypt_proc_err_cb(void);
extern void r_ke_msg_send(void *);

/* Keep both copies as calls to the external memcpy symbol. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

static uint32_t load_u8(const void *p)
{
    return *(const volatile unsigned char *)p;
}

static uint16_t load_u16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

int f_hci_le_start_enc_cmd_handler(uint32_t link_id,
                                   const unsigned char *params,
                                   uint32_t opcode)
{
    unsigned char *volatile *slot = &llc_env[link_id];
    unsigned char *env = *slot;
    const unsigned char *opts = r_sdk_config_get_opts();
    const uint32_t link_bits = link_id << 8;
    unsigned char *current;
    uint32_t status;

    if (link_id >= load_u8(opts + 13) ||
        (current = *slot) == NULL ||
        (load_u8(current + 68) & 3u) == 3u ||
        (load_u16(env + 66) & 1u) == 0) {
        status = 12;
        r_ble_log_internal_x1(UINT32_C(0x800300a1), link_bits | status);
    } else {
        opts = r_sdk_config_get_opts();
        if (link_id >= load_u8(opts + 13) ||
            (current = *slot) == NULL ||
            (load_u8(current + 48) & 1u) == 0) {
            status = 26;
            r_ble_log_internal_x1(UINT32_C(0x800300a2), link_bits | status);
        } else {
            const uint32_t flags = load_u8(env + 69);
            if ((flags & 8u) != 0) {
                status = 58;
                r_ble_log_internal_x1(UINT32_C(0x800300a3),
                                      (flags << 16) | link_bits | status);
            } else {
                const uint32_t task = link_bits | 1u;
                unsigned char *msg = r_ke_msg_alloc(265, task, task, 60);

                *(volatile unsigned char *)(msg + 4) = 3;
                r_llc_proc_state_set(msg, link_id, 0);
                *(volatile alias_callback *)(msg + 0) =
                    r_llc_loc_encrypt_proc_err_cb;
                copy_bytes(msg + 8, params + 2, 8);
                *(volatile alias_u16 *)(msg + 56) = load_u16(params + 10);
                copy_bytes(msg + 16, params + 12, 16);
                *(volatile unsigned char *)(msg + 58) =
                    (unsigned char)((load_u16(env + 66) >> 5) & 1u);
                r_ke_msg_send(msg);
                *(volatile unsigned char *)(env + 69) =
                    (unsigned char)(load_u8(env + 69) | 8u);
                status = 0;
            }
        }
    }

    r_llc_cmd_stat_send(link_id, opcode, status);
    return 0;
}
