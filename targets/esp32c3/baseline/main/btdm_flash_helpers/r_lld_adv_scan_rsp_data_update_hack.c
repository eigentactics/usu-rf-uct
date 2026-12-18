/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * ABI-level declarations for the pinned RV32IMC build. A uint32_t
 * result represents the word left in a0, not necessarily the original
 * source-level return type. Compile this unit separately, without LTO.
 */
typedef void (*osi_enter_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*osi_leave_fn)(uint32_t);

struct osi_dispatch {
    uint32_t unused[5];
    osi_enter_fn enter;
    osi_leave_fn leave;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct osi_dispatch, enter) == 20, "bad enter offset");
_Static_assert(offsetof(struct osi_dispatch, leave) == 24, "bad leave offset");

extern const struct osi_dispatch *volatile r_osi_funcs_p;
extern unsigned char *volatile lld_adv_env[];

extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
/* Retail passes the env[137] byte it just tested as a fifth argument (lbu a4,137(a5); 0 on this path),
 * which r_lld_adv_scan_rsp_data_set reads (argfix batch, 2026-12-17). */
extern uint32_t r_lld_adv_scan_rsp_data_set_hack(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_ble_util_buf_adv_tx_free(uint32_t);
extern uint32_t ke_msg_is_in_queue(uint32_t);
extern uint32_t r_assert_param(uint32_t, uint32_t, const char *, uint32_t);

/*
 * In the retained lld_adv.o, export aliases at the exact addresses of
 * .LANCHOR3 and .LC0 under the names below. The first must refer to
 * the original writable storage, not a copy. The disassembly alone
 * supplies neither a linkable name for that storage nor the .LC0 bytes.
 */
extern volatile unsigned char lld_adv_scan_rsp_anchor3[] __asm__("w59_lld_adv_LANCHOR3");
extern const char lld_adv_scan_rsp_assert_lc0[] __asm__("w59_lld_adv_LC0");

typedef uint16_t env_halfword __attribute__((__may_alias__));

uint32_t r_lld_adv_scan_rsp_data_update_hack(
    uint32_t index, uint32_t length, uint32_t buffer)
{
    unsigned char *volatile *slot = &lld_adv_env[index];
    unsigned char *env;
    uint32_t a0;

    r_osi_funcs_p->enter(index, length, buffer);
    env = *slot;

    if (env == NULL) {
        a0 = ke_msg_is_in_queue(519);
        if (a0 == 0)
            a0 = r_assert_param(index, 0, lld_adv_scan_rsp_assert_lc0, 0xe66);
    } else {
        uint32_t state = env[137];

        r_ble_log_internal_x2(UINT32_C(0x40c000f0),
                             (state << 24) | (index << 16) | buffer,
                             length);

        env = *slot;
        uint32_t pending = env[137];
        if (pending == 0) {
            a0 = r_lld_adv_scan_rsp_data_set_hack(index, length, buffer, 1, pending);
        } else {
            a0 = *(volatile env_halfword *)(env + 38);
            if (a0 != 0)
                a0 = r_ble_util_buf_adv_tx_free(a0);

            env = *slot;
            *(volatile env_halfword *)(env + 42) = (uint16_t)length;
            *(volatile env_halfword *)(env + 38) = (uint16_t)buffer;

            if (length == 0)
                lld_adv_scan_rsp_anchor3[index] = 1;
        }
    }

    return r_osi_funcs_p->leave(a0);
}
