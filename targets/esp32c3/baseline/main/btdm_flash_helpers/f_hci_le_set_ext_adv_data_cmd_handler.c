/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint8_t *byte_ptr_alias __attribute__((__may_alias__));

typedef void (*coex_update_fn)(uint8_t, uint8_t, void *);
typedef coex_update_fn coex_fn_alias __attribute__((__may_alias__));

extern uint8_t *volatile p_llm_env;
extern uint8_t *volatile bt_rf_coex_hooks_p;

extern uint8_t r_llm_adv_hdl_to_id(uint8_t, uint8_t *volatile *);
extern uint32_t r_llm_adv_con_len_check(const uint8_t *, uint8_t);
extern void r_llm_cmd_cmp_send(uint16_t, uint8_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_util_buf_adv_tx_free(uint16_t);
extern uint16_t r_ble_util_buf_adv_tx_alloc(uint16_t);
extern void *r_emi_get_mem_addr_by_offset(uint16_t);
extern void r_lld_adv_adv_data_update_hack(uint8_t, uint8_t, uint16_t);
extern uint32_t lld_phy_coded_500k_get(void);

/* Keep the payload copy as an external call to the archive's memcpy. */
extern void *adv_data_memcpy(void *, const void *, size_t) __asm__("memcpy");

static inline uint8_t get8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t get16(const void *p)
{
    return *(const volatile u16_alias *)p;
}

static inline uint32_t get32(const void *p)
{
    return *(const volatile u32_alias *)p;
}

static inline void put8(void *p, uint8_t v)
{
    *(volatile uint8_t *)p = v;
}

static inline void put16(void *p, uint16_t v)
{
    *(volatile u16_alias *)p = v;
}

static inline void put32(void *p, uint32_t v)
{
    *(volatile u32_alias *)p = v;
}

static inline uint8_t *adv_table(uint8_t *env)
{
    return *(volatile byte_ptr_alias *)(env + 8);
}

static inline uint8_t *adv_set(size_t offset)
{
    return adv_table(p_llm_env) + offset;
}

static inline coex_update_fn coex_update_at(uint8_t *hooks)
{
    return *(volatile coex_fn_alias *)(hooks + 4);
}

int f_hci_le_set_ext_adv_data_cmd_handler(const uint8_t *cmd, uint16_t opcode)
{
    uint8_t *volatile params;
    uint8_t *env = p_llm_env;
    uint8_t *set;
    uint8_t id, op, len;
    uint16_t props, capacity, used, pending;
    size_t set_offset;
    uint8_t status = 0x0c;

    if (get8(env + 215) == 1)
        goto complete;

    put8(env + 215, 2);
    id = r_llm_adv_hdl_to_id(get8(cmd), &params);
    if (id == 0xff) {
        status = 0x42;
        goto complete;
    }

    status = 0x12;
    op = get8(cmd + 1);
    if (op > 4 || get8(cmd + 2) > 1)
        goto complete;
    len = get8(cmd + 3);
    if (len > 251)
        goto complete;

    props = get16(params + 2);
    set_offset = (size_t)id * 68;
    if (props & 0x10) {
        if (op != 3 || len > 31)
            goto complete;
    } else if (op == 4) {
        set = adv_set(set_offset);
        if (get8(set + 64) == 1 || get16(set + 40) == 0 || len != 0)
            goto complete;
    }

    if (op < 3 && len == 0)
        goto complete;
    if ((props & 0x12) == 2)
        goto complete;

    if (get8(adv_set(set_offset) + 64) != 1) {
        if (op < 3) {
            status = 0x0c;
            goto complete;
        }
        if ((props & 0x11) == 1 &&
            r_llm_adv_con_len_check(params, len) != 0) {
            const uint8_t *p = params;
            len = get8(cmd + 3);
            props = get16(p + 2);
            r_ble_log_internal_x1(UINT32_C(0x802e018e),
                                  UINT32_C(0x00120000) |
                                  ((uint32_t)len << 24) | props);
            goto complete;
        }

        const uint8_t *p = params;
        len = get8(cmd + 3);
        props = get16(p + 2);
        if ((props & 0x1c) == 0x10 && len > 31) {
            r_ble_log_internal_x1(UINT32_C(0x802e018f),
                                  UINT32_C(0x00120000) |
                                  ((uint32_t)len << 24) | props);
            goto complete;
        }
    }

    const uint8_t *p = params;
    len = get8(cmd + 3);
    props = get16(p + 2);
    if ((props & 0x11) == 1 && r_llm_adv_con_len_check(p, len) != 0) {
        status = 0x45;
        goto complete;
    }

    env = p_llm_env;
    len = get8(cmd + 3);
    set = adv_table(env) + set_offset;
    capacity = get16(set + 48);
    used = get16(set + 46);
    if ((unsigned)used + len > capacity) {
        r_ble_log_internal_x2(UINT32_C(0x802e0190),
                              ((uint32_t)capacity << 16) | used,
                              ((uint32_t)len << 16) | ((uint32_t)id << 8) | 7u);
        pending = get16(adv_set(set_offset) + 44);
        if (pending != 0) {
            r_ble_util_buf_adv_tx_free(pending);
            put32(adv_set(set_offset) + 44, 0);
        }
        status = 7;
        goto complete;
    }

    op = get8(cmd + 1);
    if ((op & 0xfd) == 1) {
        pending = get16(set + 44);
        if (pending != 0) {
            r_ble_util_buf_adv_tx_free(pending);
            put16(adv_set(set_offset) + 46, 0);
        }

        env = p_llm_env;
        op = get8(cmd + 1);
        set = adv_table(env) + set_offset;
        uint16_t size = op == 3 ? get8(cmd + 3) : get16(set + 48);
        int empty_complete = op == 3 && size == 0;
        pending = empty_complete ? 0 : r_ble_util_buf_adv_tx_alloc(size);

        env = p_llm_env;
        put16(set + 44, pending);
        if (get16(adv_table(env) + set_offset + 44) == 0 && !empty_complete) {
            status = 7;
            goto complete;
        }
    }

    len = get8(cmd + 3);
    if (len != 0) {
        set = adv_set(set_offset);
        pending = get16(set + 44);
        used = get16(set + 46);
        void *dst = r_emi_get_mem_addr_by_offset((uint16_t)(pending + used));
        adv_data_memcpy(dst, cmd + 4, len);

        env = p_llm_env;
        len = get8(cmd + 3);
        set = adv_table(env) + set_offset;
        used = get16(set + 46);
        put16(set + 46, (uint16_t)(used + len));
    }

    op = get8(cmd + 1);
    if (op == 2 || op == 3) {
        set = adv_set(set_offset);
        if (get8(set + 64) == 2) {
            pending = get16(set + 44);
            len = get8(set + 46);
            r_lld_adv_adv_data_update_hack(id, len, pending);
        } else {
            uint16_t previous = get16(set + 40);
            if (previous != 0)
                r_ble_util_buf_adv_tx_free(previous);
        }

        set = adv_set(set_offset);
        uint32_t packed_data = get32(set + 44);
        used = get16(set + 46);
        put32(set + 44, 0);
        put32(set + 40, packed_data);

        uint8_t *hooks = bt_rf_coex_hooks_p;
        if (hooks != NULL && coex_update_at(hooks) != NULL) {
            struct {
                uint32_t interval;
                uint16_t data_length;
                uint16_t field_52;
                uint8_t field_10;
                uint8_t phy_21;
                uint8_t phy_23;
                uint8_t field_22;
            } info;

            p = params;
            info.field_52 = get16(set + 52);
            info.data_length = used;
            uint32_t mid = get8(p + 8);
            uint32_t high = get8(p + 9);
            uint32_t low = get8(p + 7);
            uint8_t field_10 = get8(p + 10);
            info.interval = (high << 16) | (mid << 8) | low;
            uint8_t phy = get8(p + 21);
            info.field_10 = field_10;
            if (phy > 2 && lld_phy_coded_500k_get() != 0)
                info.phy_21 = get8(params + 21);
            else
                info.phy_21 = (uint8_t)(get8(params + 21) - 1);

            phy = get8(params + 23);
            if (phy > 2 && lld_phy_coded_500k_get() != 0)
                info.phy_23 = get8(params + 23);
            else
                info.phy_23 = (uint8_t)(get8(params + 23) - 1);

            info.field_22 = get8(params + 22);
            coex_update_at(bt_rf_coex_hooks_p)(id, 2, &info);
        }
    } else if (op == 4) {
        r_lld_adv_adv_data_update_hack(id, 0, 0);
    }

    status = 0;

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
