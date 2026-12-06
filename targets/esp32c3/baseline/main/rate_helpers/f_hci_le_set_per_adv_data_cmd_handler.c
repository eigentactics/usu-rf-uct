/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern bool lld_phy_coded_500k_get(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*lookup_fn)(uint32_t, uint32_t);
typedef void (*complete_fn)(uint32_t, uint32_t);
typedef uint16_t (*allocate_fn)(uint16_t);
typedef void (*release_fn)(uint16_t);
typedef void *(*buffer_address_fn)(uint16_t);
typedef void (*update_fn)(uint8_t, uint8_t, uint16_t);
typedef void (*coex_fn)(uint8_t, uint32_t, void *);

#define U16(base, offset) (*(alias_u16 *)((base) + (offset)))
#define U32(base, offset) (*(alias_u32 *)((base) + (offset)))

static uint8_t *adv_table(void)
{
    return (uint8_t *)(uintptr_t)U32((uint8_t *)p_llm_env, 8);
}

struct coex_update {
    uint32_t interval;
    uint16_t data_length;
    uint8_t phy;
    uint8_t reserved_byte;
    uint32_t reserved_word;
};

uint32_t f_hci_le_set_per_adv_data_cmd_handler(void *parameters,
                                              uint32_t opcode)
{
    uint8_t *cmd = parameters;
    uint8_t *env = p_llm_env;
    uint8_t *table;
    uint8_t *periodic;
    uint32_t adv_offset;
    uint32_t periodic_offset;
    uint32_t status;
    uint32_t adv_id;
    uint8_t periodic_id;
    uint8_t operation;
    uint8_t length;

    if (env[215] == 1) {
        status = 12;
        goto complete;
    }
    env[215] = 2;

    if (cmd[0] > 239) {
        status = 18;
        goto complete;
    }

    adv_id = ((lookup_fn)r_ip_funcs_p[1348 / 4])(cmd[0], 0);
    if (adv_id == 255) {
        status = 66;
        goto complete;
    }

    table = adv_table();
    adv_offset = adv_id * 68u;
    periodic_id = table[adv_offset + 61];
    if (periodic_id == 255) {
        status = 12;
        goto complete;
    }

    operation = cmd[1];
    if (operation > 3) {
        status = 18;
        goto complete;
    }

    length = cmd[2];
    if (length > 252 || (operation != 3 && length == 0)) {
        status = 18;
        goto complete;
    }

    periodic_offset = periodic_id * 68u;
    periodic = table + periodic_offset;
    if (operation != 3 && periodic[64] == 12) {
        status = 12;
        goto complete;
    }

    if ((uint32_t)U16(periodic, 46) + length > U16(periodic, 48)) {
        uint16_t pending = U16(periodic, 44);
        if (pending != 0) {
            ((release_fn)r_ip_funcs_p[216 / 4])(pending);
            periodic = adv_table() + periodic_offset;
            U32(periodic, 44) = 0;
        }
        status = 7;
        goto complete;
    }

    if (operation == 1 || operation == 3) {
        uint16_t pending = U16(periodic, 44);
        uint16_t replacement;
        bool empty_complete = false;

        if (pending != 0) {
            ((release_fn)r_ip_funcs_p[216 / 4])(pending);
            periodic = adv_table() + periodic_offset;
            U16(periodic, 46) = 0;
        }

        periodic = adv_table() + periodic_offset;
        if (cmd[1] == 3) {
            uint8_t requested = cmd[2];
            if (requested != 0) {
                replacement = ((allocate_fn)r_ip_funcs_p[212 / 4])(requested);
            } else {
                replacement = 0;
                empty_complete = true;
            }
        } else {
            replacement = ((allocate_fn)r_ip_funcs_p[212 / 4])(U16(periodic, 48));
        }

        U16(periodic, 44) = replacement;
        periodic = adv_table() + periodic_offset;
        if (U16(periodic, 44) == 0 && !empty_complete) {
            status = 7;
            goto complete;
        }
    }

    length = cmd[2];
    if (length != 0) {
        uint16_t destination;
        void *data;

        periodic = adv_table() + periodic_offset;
        destination = (uint16_t)(U16(periodic, 44) + U16(periodic, 46));
        data = ((buffer_address_fn)r_plf_funcs_p[188 / 4])(destination);
        memcpy(data, cmd + 3, length);

        periodic = adv_table() + periodic_offset;
        U16(periodic, 46) = (uint16_t)(U16(periodic, 46) + cmd[2]);
    }

    if ((uint8_t)(cmd[1] - 2) <= 1) {
        uint32_t pending_pair;
        uint16_t data_length;

        periodic = adv_table() + periodic_offset;
        if (periodic[64] == 12) {
            ((update_fn)r_ip_funcs_p[728 / 4])(
                periodic_id, periodic[46], U16(periodic, 44));
        } else {
            uint16_t active = U16(periodic, 40);
            if (active != 0)
                ((release_fn)r_ip_funcs_p[216 / 4])(active);
        }

        table = adv_table();
        periodic = table + periodic_offset;
        pending_pair = U32(periodic, 44);
        data_length = U16(periodic, 46);
        U32(periodic, 44) = 0;
        U32(periodic, 40) = pending_pair;

        if (bt_rf_coex_hooks_p != NULL && bt_rf_coex_hooks_p[1] != NULL) {
            uint8_t *periodic_config =
                (uint8_t *)(uintptr_t)U32(periodic, 0);
            uint8_t *adv_config =
                (uint8_t *)(uintptr_t)U32(table + adv_offset, 0);
            struct coex_update info = {0};

            info.interval = U16(periodic_config, 4);
            info.data_length = data_length;
            if (adv_config[23] > 2 && lld_phy_coded_500k_get())
                info.phy = adv_config[23];
            else
                info.phy = (uint8_t)(adv_config[23] - 1);

            ((coex_fn)bt_rf_coex_hooks_p[1])(periodic_id, 4, &info);
        }
    }

    status = 0;

complete:
    ((complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
