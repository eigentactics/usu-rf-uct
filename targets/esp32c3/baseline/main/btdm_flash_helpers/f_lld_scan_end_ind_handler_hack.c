/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint8_t *byte_ptr;
typedef byte_ptr alias_byte_ptr __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef void (*coex_callback)(uint32_t, uint32_t, uint32_t);

extern byte_ptr volatile p_llm_env;
extern coex_callback volatile *volatile bt_rf_coex_hooks_p;

extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_assert_err(const char *condition, const char *file, int line);
extern void r_llm_env_adv_dup_filt_deinit_eco(void);
extern void r_ke_timer_set(uint16_t id, uint16_t task, uint32_t delay);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                            uint16_t size);
extern void r_hci_send_2_host(void *message);

/*
 * The disassembly does not include the bytes of the archive-local .LC0.
 * To reproduce the assertion path, export those bytes under this name.
 * The symbol is not needed when the asserted invariant holds.
 */
static const char f_lld_scan_end_ind_handler_hack_assert_file[] = "llm_scan.c"; /* retail .LC0 */

static inline uint8_t load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t load16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline void store8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline byte_ptr scan_entry(byte_ptr env, uint32_t offset)
{
    return *(const volatile alias_byte_ptr *)(env + 8) + offset;
}

int f_lld_scan_end_ind_handler_hack(uint16_t msgid, const void *param,
                                   uint16_t dest_id, uint16_t src_id)
{
    (void)msgid;
    (void)dest_id;
    (void)src_id;

    const uint32_t index = load8((const uint8_t *)param + 1);
    const uint32_t offset = index * 68u;
    byte_ptr env = p_llm_env;
    byte_ptr entry = scan_entry(env, offset);
    const uint8_t mode = load8(env + 215);
    uint8_t state = load8(entry + 64);

    if (state == 8) {
        r_llm_cmd_cmp_send(mode == 1 ? 0x200c : 0x2042, 0);
        store8(scan_entry(p_llm_env, offset) + 64, 6);
        r_ble_log_internal_x1(mode == 1 ? 0x404e0218u : 0x404e0219u,
                             index | 0x600u);
    } else if (mode == 1) {
        r_assert_err(0, f_lld_scan_end_ind_handler_hack_assert_file, 0x87b);
    } else {
        const uint32_t period = load16(entry + 42);

        if (period != 0) {
            const uint32_t duration = load16(entry + 40);
            r_ke_timer_set(3, 0, (period << 7) - duration);
        } else {
            void *message = r_ke_msg_alloc(0x1104, 0, 62, 1);
            store8(message, 17);
            r_hci_send_2_host(message);
            store8(scan_entry(p_llm_env, offset) + 64, 6);
            r_ble_log_internal_x1(0x404e021au, index | 0x600u);
        }

        coex_callback volatile *hooks = bt_rf_coex_hooks_p;
        if (hooks != 0) {
            coex_callback callback = hooks[0];
            if (callback != 0)
                callback(index, 3, 0);
        }
    }

    env = p_llm_env;
    state = load8(scan_entry(env, offset) + 64);
    if (state == 6 || (load8(env + 212) & 2u) != 0) {
        store8(env + 210, 0);
        store8(env + 209, 0);

        if (state == 6)
            r_llm_env_adv_dup_filt_deinit_eco();

        env = p_llm_env;
        const uint32_t flags = load8(env + 212);
        const uint32_t value = load8(env + 210);
        const uint32_t current_state = load8(scan_entry(env, offset) + 64);
        r_ble_log_internal_x1(0x40c1021bu,
                             (value << 24) | (flags << 16) |
                             (current_state << 8) | index);
    }

    return 0;
}
