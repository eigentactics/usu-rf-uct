/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4,
               "This implementation requires the RV32 ILP32 ABI");
_Static_assert(__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__,
               "This implementation requires little-endian byte order");

extern uint8_t *volatile p_llm_env;

/*
 * These relocations refer to objects local to llm_scan.o. When linking this
 * translation unit separately, expose linker-visible aliases at the original
 * addresses and set these macros to their assembler names if necessary.
 * Do not substitute private copies of either object.
 */
#ifndef LLM_SCAN_ANCHOR0_SYMBOL
#define LLM_SCAN_ANCHOR0_SYMBOL "w59_llm_scan_LANCHOR0"
#endif
#ifndef LLM_SCAN_LC0_SYMBOL
#define LLM_SCAN_LC0_SYMBOL "w59_llm_scan_LC0"
#endif

extern volatile uint8_t llm_scan_anchor0[] __asm__(LLM_SCAN_ANCHOR0_SYMBOL);
extern const char llm_scan_lc0[] __asm__(LLM_SCAN_LC0_SYMBOL);

extern void r_sch_plan_rem(void *);
extern uint32_t r_llm_dev_list_search(const void *, uint32_t);
extern void r_lld_per_adv_list_add(uint32_t, const void *, uint32_t, uint32_t);
extern void r_llm_cmd_cmp_send(uint32_t, uint32_t);
extern void *r_ke_msg_alloc(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_ke_msg_send(void *);
extern void r_ke_msg_free(void *);
extern void r_hci_send_2_host(void *);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);

/* Keep the external memcpy call even when the copy length is constant. */
extern void *llm_scan_memcpy(void *, const void *, uint32_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t load16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static inline void store8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline void store16(void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static inline void store32(void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static inline uint8_t *activity_at(const uint8_t *env, uint32_t offset)
{
    return (uint8_t *)((uintptr_t)load32(env + 8) + offset);
}

static inline uint8_t *current_activity(uint32_t offset)
{
    return activity_at(p_llm_env, offset);
}

int f_lld_per_adv_rx_end_ind_handler_hack(uint32_t msgid, const void *param)
{
    (void)msgid;
    const uint8_t *ind = param;
    const uint32_t index = load8(ind);
    const uint32_t offset = 68u * index;
    uint8_t *activity = current_activity(offset);
    uint8_t state = load8(activity + 64);
    const uint8_t addr_type = load8(activity + 65);

    if (state == 14) {
        const uint8_t status = load8(ind + 1);

        if (status == 0 || status == 8) {
            llm_scan_anchor0[0] = 0xff;
            if (status == 0)
                r_llm_cmd_cmp_send(0x2045, 0);

            uint8_t *evt = r_ke_msg_alloc(0x1104, 0, 0x3e, 18);
            store16(evt, status == 0 ? 0x440e : 0x3e0e);
            const uint8_t *env = p_llm_env;
            store16(evt + 2, (uint16_t)index);
            activity = activity_at(env, offset);
            store8(evt + 4, load8(activity + 40));
            store8(evt + 5, load8(activity + 65));
            llm_scan_memcpy(evt + 6, activity + 4, 6);
            store8(evt + 12, 1);
            store16(evt + 14, 6);
            store8(evt + 16, 0);
            r_hci_send_2_host(evt);
        } else {
            r_assert_param(index, status, llm_scan_lc0, 0xbe4);
        }

        activity = current_activity(offset);
        r_ke_msg_free((void *)((uintptr_t)load32(activity) - 12u));
        store32(current_activity(offset), 0);
    } else if (state == 15 || state == 16) {
        uint8_t *saved_addr = activity + 4;
        r_sch_plan_rem(activity + 12);
        const uint32_t entry = r_llm_dev_list_search(saved_addr, addr_type);

        if (entry <= 11) {
            const uint8_t *env = p_llm_env;
            const uint8_t *dev = env + 10u * entry;

            if (load8(dev + 45) & 4u) {
                activity = activity_at(env, offset);
                const uint32_t mask = load16(dev + 42);
                const uint32_t sid = load8(activity + 40);
                /* RV32 register shifts use only the low five count bits. */
                if ((mask >> (sid & 31u)) & 1u)
                    r_lld_per_adv_list_add(entry, saved_addr, addr_type, sid);
            }
        }

        state = load8(current_activity(offset) + 64);
        if (state == 16) {
            r_llm_cmd_cmp_send(0x2046, 0);
        } else if (state == 15) {
            uint8_t *evt = r_ke_msg_alloc(0x1104, 0, 0x3e, 4);
            store8(evt, 16);
            store16(evt + 2, (uint16_t)index);
            r_hci_send_2_host(evt);
        }

        const uint16_t dest = load16(current_activity(offset) + 42);
        if (dest != 0xff) {
            uint8_t *msg = r_ke_msg_alloc(1, dest, 0, 8);
            const uint8_t *env = p_llm_env;
            store16(msg, (uint16_t)index);
            activity = activity_at(env, offset);
            store8(msg + 2, load8(activity + 64) == 16 ? 22 : 8);
            const uint8_t value = load8(activity + 41);
            store16(msg + 4, 0);
            store8(msg + 6, 0);
            store8(msg + 3, value);
            r_ke_msg_send(msg);
        }
    } else {
        r_assert_err(0, llm_scan_lc0, 0xbef);
    }

    store8(current_activity(offset) + 64, 0);
    r_ble_log_internal_x1(0x404e021e, index);
    return 0;
}
