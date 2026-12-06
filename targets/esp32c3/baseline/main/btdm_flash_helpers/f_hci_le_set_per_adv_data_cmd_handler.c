/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

struct coex_per_adv_data {
    uint32_t interval;
    uint16_t data_length;
    uint8_t phy;
    uint8_t reserved_byte;
    uint32_t reserved_word;
};

typedef void (*coex_update_fn)(uint8_t, uint32_t,
                               struct coex_per_adv_data *);

struct coex_hooks {
    uint32_t slot0;
    coex_update_fn volatile update;
};

extern unsigned char *volatile p_llm_env;
extern struct coex_hooks *volatile bt_rf_coex_hooks_p;

extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern uint8_t r_llm_adv_hdl_to_id(uint8_t handle, uint8_t flags);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t arg);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t arg1,
                                  uint32_t arg2);
extern void r_ble_util_buf_adv_tx_free(uint16_t offset);
extern uint16_t r_ble_util_buf_adv_tx_alloc(uint16_t size);
extern void *r_emi_get_mem_addr_by_offset(uint16_t offset);
extern void r_lld_per_adv_data_update_hack(uint8_t id, uint8_t length,
                                          uint16_t offset);
extern int lld_phy_coded_500k_get(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t read8(const void *p)
{
    return *(const volatile unsigned char *)p;
}

static uint16_t read16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t read32(const void *p)
{
    return *(const volatile alias_u32 *)p;
}

static void write8(void *p, uint8_t value)
{
    *(volatile unsigned char *)p = value;
}

static void write16(void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static void write32(void *p, uint32_t value)
{
    *(volatile alias_u32 *)p = value;
}

static unsigned char *read_ptr(const void *p)
{
    return (unsigned char *)(uintptr_t)read32(p);
}

static unsigned char *adv_entry(uint32_t offset)
{
    return read_ptr(p_llm_env + 8) + offset;
}

int f_hci_le_set_per_adv_data_cmd_handler(const void *param, uint16_t opcode)
{
    const unsigned char *cmd = param;
    unsigned char *env = p_llm_env;
    uint8_t status;

    if (read8(env + 215) == 1) {
        status = 12;
        goto complete;
    }

    write8(env + 215, 2);
    uint8_t handle = read8(cmd);
    status = 18;
    if (handle > 239)
        goto complete;

    uint8_t adv_id = r_llm_adv_hdl_to_id(handle, 0);
    if (adv_id == 255) {
        r_ble_log_internal_x1(0x802e01a2u, 0xff42u);
        status = 66;
        goto complete;
    }

    uint32_t adv_offset = 68u * adv_id;
    unsigned char *table = read_ptr(p_llm_env + 8);
    uint8_t per_id = read8(table + adv_offset + 61);
    if (per_id == 255) {
        r_ble_log_internal_x1(0x802e01a3u,
                              0xff000cu | ((uint32_t)adv_id << 8));
        status = 12;
        goto complete;
    }

    uint8_t op = read8(cmd + 1);
    if (op > 3)
        goto complete;

    uint8_t length = read8(cmd + 2);
    if (length > 252)
        goto complete;

    uint32_t per_offset = 68u * per_id;
    unsigned char *per = table + per_offset;
    if (op != 3) {
        if (length == 0)
            goto complete;
        if (read8(per + 64) == 12) {
            status = 12;
            goto complete;
        }
    }

    uint16_t pending_length = read16(per + 46);
    uint16_t capacity = read16(per + 48);
    if ((uint32_t)pending_length + length > capacity) {
        r_ble_log_internal_x2(0x802e01a4u,
                              pending_length | ((uint32_t)length << 16),
                              ((uint32_t)per_id << 8) | 7u);
        uint16_t pending = read16(adv_entry(per_offset) + 44);
        if (pending != 0) {
            r_ble_util_buf_adv_tx_free(pending);
            write32(adv_entry(per_offset) + 44, 0);
        }
        status = 7;
        goto complete;
    }

    if (op == 1 || op == 3) {
        uint16_t pending = read16(per + 44);
        if (pending != 0) {
            r_ble_util_buf_adv_tx_free(pending);
            write16(adv_entry(per_offset) + 46, 0);
        }

        env = p_llm_env;
        op = read8(cmd + 1);
        unsigned char *alloc_entry = read_ptr(env + 8) + per_offset;
        uint16_t allocated;
        int empty_complete = 0;

        if (op == 3) {
            uint8_t size = read8(cmd + 2);
            if (size == 0) {
                allocated = 0;
                empty_complete = 1;
            } else {
                allocated = r_ble_util_buf_adv_tx_alloc(size);
            }
        } else {
            allocated = r_ble_util_buf_adv_tx_alloc(read16(alloc_entry + 48));
        }

        env = p_llm_env;
        write16(alloc_entry + 44, allocated);
        per = read_ptr(env + 8) + per_offset;
        if (read16(per + 44) == 0 && !empty_complete) {
            r_ble_log_internal_x1(0x802e01a5u,
                                  ((uint32_t)per_id << 8) | 7u);
            status = 7;
            goto complete;
        }
    }

    length = read8(cmd + 2);
    if (length != 0) {
        per = adv_entry(per_offset);
        uint16_t offset = read16(per + 44);
        uint16_t used = read16(per + 46);
        void *dst = r_emi_get_mem_addr_by_offset((uint16_t)(offset + used));
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(dst, cmd + 3, length);

        env = p_llm_env;
        length = read8(cmd + 2);
        per = read_ptr(env + 8) + per_offset;
        used = read16(per + 46);
        write16(per + 46, (uint16_t)(used + length));
    }

    op = read8(cmd + 1);
    status = 0;
    if (op != 2 && op != 3)
        goto complete;

    per = adv_entry(per_offset);
    if (read8(per + 64) == 12) {
        uint16_t offset = read16(per + 44);
        uint8_t used = read8(per + 46);
        r_lld_per_adv_data_update_hack(per_id, used, offset);
    } else {
        uint16_t active = read16(per + 40);
        if (active != 0)
            r_ble_util_buf_adv_tx_free(active);
    }

    table = read_ptr(p_llm_env + 8);
    per = table + per_offset;
    uint32_t pending_word = read32(per + 44);
    uint16_t committed_length = read16(per + 46);
    write32(per + 44, 0);
    write32(per + 40, pending_word);

    struct coex_hooks *hooks = bt_rf_coex_hooks_p;
    if (hooks != 0 && hooks->update != 0) {
        unsigned char *per_params = read_ptr(per);
        unsigned char *adv_params = read_ptr(table + adv_offset);
        struct coex_per_adv_data info = {0};
        info.interval = read16(per_params + 4);
        uint8_t phy = read8(adv_params + 23);
        info.data_length = committed_length;
        if (phy > 2 && lld_phy_coded_500k_get() != 0)
            info.phy = read8(adv_params + 23);
        else
            info.phy = (uint8_t)(read8(adv_params + 23) - 1);

        hooks = bt_rf_coex_hooks_p;
        hooks->update(per_id, 4, &info);
    }

complete:
    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
