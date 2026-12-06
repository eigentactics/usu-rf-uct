/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

/*
 * The retail relocations in llc_llcp.o name:
 *   .LANCHOR1 = llcp_pdu_handler (member-local, 35 x 12-byte entries:
 *               handler, expected length, flags), exported by the member
 *               rewrite as w59_llc_llcp_LANCHOR1;
 *   .LANCHOR0 = llc_enc_state (global uint16 pending-encryption mask);
 *   .LC0      = "llc_llcp.c" (w59_llc_llcp_LC0).
 */
extern const unsigned char llcp_rx_opcode_table[] __asm__("w59_llc_llcp_LANCHOR1");
extern volatile uint16_t llc_enc_state;
extern const char llcp_rx_assert_file[] __asm__("w59_llc_llcp_LC0");

extern unsigned char *llc_env[];

typedef uint32_t (*llcp_rx_overwrite_fn)(uint32_t, unsigned char *, uint32_t);

extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_ble_util_buf_rx_free(uint32_t, const void *);
extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern void r_llc_le_ping_restart_hack(uint32_t);
extern uint32_t r_co_util_unpack(unsigned char *, const unsigned char *,
                                 uint16_t *, uint32_t, const void *);
extern uint32_t r_llc_llcp_pdu_handler_pre(uint32_t, unsigned char *, uint32_t);
extern llcp_rx_overwrite_fn r_llc_llcp_pdu_handler_get_overwrite(uint32_t);
extern void llc_ll_unknown_rsp_pdu_send(uint32_t, uint32_t);
extern void r_llc_ll_reject_ind_pdu_send(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_llc_disconnect(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_hex(uint32_t, uint32_t, const void *);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);

/* Use a separate C identifier so the 27-byte copy remains an external call. */
extern void *llcp_rx_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t rx_u16 __attribute__((__may_alias__));
typedef uint32_t rx_u32 __attribute__((__may_alias__));

static inline uint32_t rx_load8(const void *p)
{
    return *(const volatile unsigned char *)p;
}

static inline uint32_t rx_load16(const void *p)
{
    return *(const volatile rx_u16 *)p;
}

static inline uint32_t rx_load32(const void *p)
{
    return *(const volatile rx_u32 *)p;
}

int r_lld_llcp_rx_ind_handler_hack(uint32_t unused,
                                  const void *message,
                                  uint32_t destination)
{
    struct {
        uint16_t pad;
        uint16_t unpacked_length;
        _Alignas(4) unsigned char packed[27];
        _Alignas(4) unsigned char unpacked[48];
    } work;
    const unsigned char *msg = message;
    uint32_t link = destination >> 8;
    unsigned char *env = llc_env[link];
    uint32_t status;
    uint32_t opcode;
    uint32_t state;
    uint32_t logged_response = 0;

    (void)unused;

    if (env == NULL) {
        r_assert_param(link, 0, llcp_rx_assert_file, 254);
        goto release;
    }
    if (rx_load16(env + 66) & 64u)
        goto release;

    llcp_rx_memcpy(work.packed,
                   (const void *)(uintptr_t)rx_load32(msg + 8), 27);
    opcode = work.packed[0];
    work.unpacked[0] = (unsigned char)opcode;
    r_ble_log_internal_x1(UINT32_C(0x408f00b2), (opcode << 8) | link);
    r_ble_log_internal_hex(UINT32_C(0x408f00b3), rx_load8(msg + 2),
                           work.packed);

    opcode = work.unpacked[0];
    status = 25;
    if (opcode > 34) {
        state = rx_load8(env + 68) & 3u;
        if (state == 3)
            goto log_result;
        if (state == 0)
            goto dispatch;
        goto disconnect_disallowed;
    }

    {
        const unsigned char *entry = llcp_rx_opcode_table + 12u * opcode;
        uint32_t length = rx_load8(msg + 2);
        uint32_t flags;

        if (rx_load16(entry + 8) != length)
            goto dispatch;

        work.unpacked_length = 48;
        status = r_co_util_unpack(
            work.unpacked, work.packed, &work.unpacked_length, length,
            (const void *)(uintptr_t)rx_load32(entry + 4));
        if (status != 0)
            status = 30;

        state = rx_load8(env + 68) & 3u;
        if (state == 2)
            goto dispatch;

        opcode = work.unpacked[0];
        flags = rx_load8(llcp_rx_opcode_table + 12u * opcode + 10u);
        if (state == 1) {
            if ((flags & 4u) == 0)
                goto disconnect_disallowed;
        } else if ((flags & (state == 3 ? 8u : 1u)) == 0) {
            goto log_result;
        }
    }

dispatch:
    {
        const unsigned char *opts = r_sdk_config_get_opts_ext();
        uint32_t extended = rx_load8(opts + 24);

        opcode = work.unpacked[0];
        if ((!extended && opcode > 21) || status == 25) {
            llc_ll_unknown_rsp_pdu_send(link, opcode);
            goto release;
        }
    }

    if (status != 0) {
        status = 30;
        goto reject;
    }

    if (opcode > 34)
        r_assert_param(destination, opcode, llcp_rx_assert_file, 402);

    status = r_llc_llcp_pdu_handler_pre(link, work.unpacked, rx_load16(msg));
    if (status == 0) {
        llcp_rx_overwrite_fn overwrite =
            r_llc_llcp_pdu_handler_get_overwrite(work.unpacked[0]);
        if (overwrite != NULL)
            status = overwrite(link, work.unpacked, rx_load16(msg));
    }

    if (status == 0) {
        if (work.unpacked[0] == 6 && (rx_load16(env + 66) & 1u) == 0) {
            uint32_t mask = UINT32_C(1) << (link & 31u);
            llc_enc_state = (uint16_t)(llc_enc_state | mask);
        }
        goto release;
    }

    if (status == 40 || status == 61) {
        r_llc_disconnect(link, status, 1);
        logged_response = 1;
        goto log_result;
    }

reject:
    r_llc_ll_reject_ind_pdu_send(link, work.unpacked[0], status, 0);
    logged_response = 1;
    goto log_result;

disconnect_disallowed:
    r_llc_disconnect(link, 61, 1);

log_result:
    {
        uint32_t detail = ((uint32_t)work.unpacked[0] << 24) |
                          (status << 16) | (logged_response << 8) | link;
        r_ble_log_internal_x2(UINT32_C(0x808f00b4), detail, rx_load8(msg + 2));
    }

release:
    {
        const void *buffer = (const void *)(uintptr_t)rx_load32(msg + 8);
        r_ble_util_buf_rx_free(rx_load16(msg + 4), buffer);
    }
    if (rx_load8(r_sdk_config_get_opts_ext() + 32) != 0)
        r_llc_le_ping_restart_hack(link);
    return 0;
}
