/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint32_t lld_phy_coded_500k_get(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint8_t *alias_byte_ptr __attribute__((__may_alias__));

typedef uint32_t (*lookup_fn)(uint32_t, uint8_t **);
typedef void (*complete_fn)(uint32_t, uint32_t);
typedef uint32_t (*alloc_fn)(uint32_t);
typedef void (*free_fn)(uint32_t);
typedef void *(*resolve_fn)(uint32_t);
typedef void (*update_fn)(uint32_t, uint32_t, uint32_t);

enum {
    SET_SIZE = 68,
    COEX_FIELD = 42,
    ACTIVE_BUF = 50,
    ACTIVE_LEN = 52,
    PENDING_BUF = 54,
    PENDING_LEN = 56,
    CAPACITY = 58,
    SET_STATE = 64
};

struct coex_scan_rsp_info {
    uint32_t interval;
    uint16_t set_field;
    uint16_t data_len;
    uint8_t channel_map;
    uint8_t primary_phy;
    uint8_t secondary_phy;
    uint8_t secondary_skip;
};

typedef void (*coex_fn)(uint32_t, uint32_t, struct coex_scan_rsp_info *);

static inline uint16_t read16(const uint8_t *p, unsigned offset)
{
    return *(const alias_u16 *)(p + offset);
}

static inline void write16(uint8_t *p, unsigned offset, uint16_t value)
{
    *(alias_u16 *)(p + offset) = value;
}

static inline uint8_t *get_set(uint32_t offset)
{
    uint8_t *env = p_llm_env;
    return *(alias_byte_ptr *)(env + 8) + offset;
}

uint32_t f_hci_le_set_ext_scan_rsp_data_cmd_handler(void *command,
                                                   uint32_t completion_id)
{
    uint8_t *cmd = command;
    uint8_t *env = p_llm_env;
    uint8_t *params;
    uint8_t *set;
    uint32_t status = 12;

    if (env[215] == 1)
        goto complete;
    env[215] = 2;

    uint32_t id = ((lookup_fn)r_ip_funcs_p[1348 / 4])(cmd[0], &params);
    if (id == 255) {
        status = 66;
        goto complete;
    }

    unsigned op = cmd[1];
    status = 18;
    if (op > 3 || cmd[2] > 1)
        goto complete;

    unsigned len = cmd[3];
    if (len > 251)
        goto complete;

    unsigned props = read16(params, 2);
    unsigned legacy = props & 16;
    unsigned scannable = props & 2;
    if (legacy) {
        if (op != 3 || len > 31)
            goto complete;
    } else if (op != 3 && len == 0) {
        goto complete;
    }
    if (!scannable && len != 0)
        goto complete;

    uint32_t offset = id * SET_SIZE;
    set = get_set(offset);
    if (set[SET_STATE] != 1) {
        if (op != 3 || (scannable && len == 0 && !legacy)) {
            status = 12;
            goto complete;
        }
        if ((props & 18) == 18 && len > 31)
            goto complete;
    }

    if (read16(set, PENDING_LEN) + len > read16(set, CAPACITY)) {
        uint16_t pending = read16(set, PENDING_BUF);
        if (pending != 0) {
            ((free_fn)r_ip_funcs_p[216 / 4])(pending);
            set = get_set(offset);
            write16(set, PENDING_BUF, 0);
            write16(set, PENDING_LEN, 0);
        }
        status = 7;
        goto complete;
    }

    if (op == 1 || op == 3) {
        uint16_t pending = read16(set, PENDING_BUF);
        if (pending != 0) {
            ((free_fn)r_ip_funcs_p[216 / 4])(pending);
            set = get_set(offset);
            write16(set, PENDING_LEN, 0);
        }

        uint8_t *alloc_set = get_set(offset);
        unsigned alloc_op = cmd[1];
        uint32_t size = alloc_op == 3 ? cmd[3] : read16(alloc_set, CAPACITY);
        int empty_complete = alloc_op == 3 && size == 0;
        uint16_t buf = 0;
        if (!empty_complete)
            buf = (uint16_t)((alloc_fn)r_ip_funcs_p[212 / 4])(size);
        write16(alloc_set, PENDING_BUF, buf);
        if (read16(get_set(offset), PENDING_BUF) == 0 && !empty_complete) {
            status = 7;
            goto complete;
        }
    }

    len = cmd[3];
    if (len != 0) {
        set = get_set(offset);
        uint16_t address = (uint16_t)(read16(set, PENDING_BUF) +
                                      read16(set, PENDING_LEN));
        void *dst = ((resolve_fn)r_plf_funcs_p[188 / 4])(address);
        memcpy(dst, cmd + 4, len);
        set = get_set(offset);
        write16(set, PENDING_LEN, (uint16_t)(read16(set, PENDING_LEN) + cmd[3]));
    }

    op = cmd[1];
    if (op == 2 || op == 3) {
        set = get_set(offset);
        if (set[SET_STATE] == 2) {
            ((update_fn)r_ip_funcs_p[476 / 4])(id, set[PENDING_LEN],
                                              read16(set, PENDING_BUF));
        } else {
            uint16_t active = read16(set, ACTIVE_BUF);
            if (active != 0)
                ((free_fn)r_ip_funcs_p[216 / 4])(active);
        }

        set = get_set(offset);
        uint16_t pending = read16(set, PENDING_BUF);
        uint16_t pending_len = read16(set, PENDING_LEN);
        write16(set, PENDING_BUF, 0);
        write16(set, ACTIVE_BUF, pending);
        void **hooks = bt_rf_coex_hooks_p;
        write16(set, ACTIVE_LEN, pending_len);
        write16(set, PENDING_LEN, 0);

        if (hooks != 0 && hooks[1] != 0) {
            struct coex_scan_rsp_info info;
            info.set_field = read16(set, COEX_FIELD);
            info.data_len = pending_len;
            info.interval = (uint32_t)params[7] |
                            ((uint32_t)params[8] << 8) |
                            ((uint32_t)params[9] << 16);
            info.channel_map = params[10];

            if (params[21] > 2 && lld_phy_coded_500k_get() != 0)
                info.primary_phy = params[21];
            else
                info.primary_phy = (uint8_t)(params[21] - 1);

            if (params[23] > 2 && lld_phy_coded_500k_get() != 0)
                info.secondary_phy = params[23];
            else
                info.secondary_phy = (uint8_t)(params[23] - 1);

            info.secondary_skip = params[22];
            ((coex_fn)bt_rf_coex_hooks_p[1])(id, 2, &info);
        }
    } else if (op == 4) {
        ((update_fn)r_ip_funcs_p[476 / 4])(id, 0, 0);
    }
    status = 0;

complete:
    ((complete_fn)r_ip_funcs_p[1208 / 4])(completion_id, status);
    return 0;
}
