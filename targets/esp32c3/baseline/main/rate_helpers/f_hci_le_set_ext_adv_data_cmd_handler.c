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

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint8_t *alias_byte_ptr __attribute__((__may_alias__));

#define U16_AT(p, off) (*(alias_u16 *)((p) + (off)))
#define U32_AT(p, off) (*(alias_u32 *)((p) + (off)))
#define IP_SLOT(off)   (r_ip_funcs_p[(off) / 4u])
#define PLF_SLOT(off)  (r_plf_funcs_p[(off) / 4u])

typedef uint32_t (*lookup_fn)(uint8_t, uint8_t **);
typedef uint32_t (*length_check_fn)(uint8_t *, uint8_t);
typedef void (*complete_fn)(uint32_t, uint8_t);
typedef uint16_t (*alloc_fn)(uint16_t);
typedef void (*release_fn)(uint16_t);
typedef void *(*map_fn)(uint16_t);
typedef void (*update_fn)(uint32_t, uint8_t, uint16_t);

struct adv_coex_info {
    uint32_t interval;
    uint16_t data_length;
    uint16_t auxiliary_value;
    uint8_t channel_map;
    uint8_t primary_phy;
    uint8_t secondary_phy;
    uint8_t secondary_skip;
};

typedef void (*coex_fn)(uint32_t, uint32_t, struct adv_coex_info *);

static uint8_t *adv_entry_from_env(void *env, uint32_t offset)
{
    return *(alias_byte_ptr *)((uint8_t *)env + 8) + offset;
}

static uint8_t *adv_entry(uint32_t offset)
{
    return adv_entry_from_env(p_llm_env, offset);
}

uint32_t f_hci_le_set_ext_adv_data_cmd_handler(void *message, uint32_t opcode)
{
    uint8_t *cmd = message;
    uint8_t *env = p_llm_env;
    uint8_t *params;
    uint8_t *entry;
    uint32_t id;
    uint32_t offset;
    uint16_t props;
    uint8_t operation;
    uint8_t length;
    uint8_t status;

    if (env[215] == 1u) {
        status = 12;
        goto complete;
    }

    env[215] = 2;
    id = ((lookup_fn)IP_SLOT(1348))(cmd[0], &params);
    if (id == 255u) {
        status = 66;
        goto complete;
    }

    operation = cmd[1];
    if (operation > 4u || cmd[2] > 1u)
        goto invalid;

    length = cmd[3];
    if (length > 251u)
        goto invalid;

    props = U16_AT(params, 2);
    offset = id * 68u;

    if (props & 16u) {
        if (operation != 3u || length > 31u)
            goto invalid;
    } else if (operation == 4u) {
        entry = adv_entry(offset);
        if (entry[64] == 1u || U16_AT(entry, 40) == 0u || length != 0u)
            goto invalid;
    }

    if (operation < 3u && length == 0u)
        goto invalid;
    if ((props & 18u) == 2u)
        goto invalid;

    entry = adv_entry(offset);
    if (entry[64] != 1u) {
        if (operation < 3u) {
            status = 12;
            goto complete;
        }

        if ((props & 17u) == 1u &&
            ((length_check_fn)IP_SLOT(1344))(params, length) != 0u)
            goto invalid;

        length = cmd[3];
        if ((U16_AT(params, 2) & 28u) == 16u && length > 31u)
            goto invalid;
    }

    length = cmd[3];
    if ((U16_AT(params, 2) & 17u) == 1u &&
        ((length_check_fn)IP_SLOT(1344))(params, length) != 0u) {
        status = 69;
        goto complete;
    }

    entry = adv_entry(offset);
    if ((uint32_t)U16_AT(entry, 46) + cmd[3] > U16_AT(entry, 48)) {
        uint16_t pending = U16_AT(entry, 44);
        if (pending != 0u) {
            ((release_fn)IP_SLOT(216))(pending);
            U32_AT(adv_entry(offset), 44) = 0;
        }
        goto no_space;
    }

    if ((cmd[1] & 253u) == 1u) {
        uint16_t pending = U16_AT(entry, 44);
        uint16_t allocated;
        int empty_complete = 0;

        if (pending != 0u) {
            ((release_fn)IP_SLOT(216))(pending);
            U16_AT(adv_entry(offset), 46) = 0;
        }

        entry = adv_entry(offset);
        if (cmd[1] == 3u) {
            length = cmd[3];
            if (length == 0u) {
                allocated = 0;
                empty_complete = 1;
            } else {
                allocated = ((alloc_fn)IP_SLOT(212))(length);
            }
        } else {
            allocated = ((alloc_fn)IP_SLOT(212))(U16_AT(entry, 48));
        }

        env = p_llm_env;
        U16_AT(entry, 44) = allocated;
        if (U16_AT(adv_entry_from_env(env, offset), 44) == 0u &&
            !empty_complete)
            goto no_space;
    }

    length = cmd[3];
    if (length != 0u) {
        uint16_t address;
        void *destination;

        entry = adv_entry(offset);
        address = (uint16_t)(U16_AT(entry, 44) + U16_AT(entry, 46));
        destination = ((map_fn)PLF_SLOT(188))(address);
        memcpy(destination, cmd + 4, length);

        entry = adv_entry(offset);
        U16_AT(entry, 46) = (uint16_t)(U16_AT(entry, 46) + cmd[3]);
    }

    operation = cmd[1];
    if (operation == 2u || operation == 3u) {
        uint32_t pending_word;
        uint16_t pending_length;

        entry = adv_entry(offset);
        if (entry[64] == 2u) {
            ((update_fn)IP_SLOT(384))(id, entry[46], U16_AT(entry, 44));
        } else {
            uint16_t previous = U16_AT(entry, 40);
            if (previous != 0u)
                ((release_fn)IP_SLOT(216))(previous);
        }

        entry = adv_entry(offset);
        pending_word = U32_AT(entry, 44);
        pending_length = U16_AT(entry, 46);
        U32_AT(entry, 44) = 0;
        U32_AT(entry, 40) = pending_word;

        if (bt_rf_coex_hooks_p != 0 && bt_rf_coex_hooks_p[1] != 0) {
            struct adv_coex_info info;

            info.interval = (uint32_t)params[7] |
                            ((uint32_t)params[8] << 8) |
                            ((uint32_t)params[9] << 16);
            info.data_length = pending_length;
            info.auxiliary_value = U16_AT(entry, 52);
            info.channel_map = params[10];

            if (params[21] > 2u && lld_phy_coded_500k_get() != 0u)
                info.primary_phy = params[21];
            else
                info.primary_phy = (uint8_t)(params[21] - 1u);

            if (params[23] > 2u && lld_phy_coded_500k_get() != 0u)
                info.secondary_phy = params[23];
            else
                info.secondary_phy = (uint8_t)(params[23] - 1u);

            info.secondary_skip = params[22];
            ((coex_fn)bt_rf_coex_hooks_p[1])(id, 2u, &info);
        }
    } else if (operation == 4u) {
        ((update_fn)IP_SLOT(384))(id, 0, 0);
    }

    status = 0;
    goto complete;

invalid:
    status = 18;
    goto complete;

no_space:
    status = 7;

complete:
    ((complete_fn)IP_SLOT(1208))(opcode, status);
    return 0;
}
