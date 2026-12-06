/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **bt_rf_coex_hooks_p;
extern uint8_t adv_evt_type2prop[];
extern uint8_t co_null_bdaddr[];

/* Keep these as external calls, even for a constant length of six. */
extern void *adv_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t adv_u16 __attribute__((__may_alias__));
typedef uint32_t adv_u32 __attribute__((__may_alias__));
typedef uint8_t *adv_ptr __attribute__((__may_alias__));

#define IP_ENTRY(offset)  (r_ip_funcs_p[(offset) / 4u])
#define PLF_ENTRY(offset) (r_plf_funcs_p[(offset) / 4u])

static inline uint16_t load16(const uint8_t *p)
{
    return *(const adv_u16 *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const adv_u32 *)p;
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return *(adv_ptr const *)p;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(adv_u16 *)p = value;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(adv_u32 *)p = value;
}

static inline uint8_t *adv_record(const uint8_t *env, uint32_t index)
{
    return load_ptr(env + 8) + 68u * index;
}

uint32_t hci_le_set_adv_param_cmd_handler(void *param, uint32_t opcode)
{
    const uint8_t *cmd = param;
    uint8_t index;
    uint32_t status = 12;
    uint8_t *env;
    uint8_t *record;

    if (((const uint8_t *)p_llm_env)[215] == 2)
        goto complete;

    const uint8_t *cfg = ((const uint8_t *(*)(void))PLF_ENTRY(240))();
    if (cfg[37] == 0)
        goto complete;

    ((uint8_t *)p_llm_env)[215] = 1;
    uint32_t found = ((uint32_t (*)(uint32_t, uint32_t))IP_ENTRY(1348))(255, 0);
    index = (uint8_t)found;

    if (found == 255) {
        status = ((uint32_t (*)(uint8_t *))IP_ENTRY(1196))(&index);
        if (status != 0)
            goto complete;
        ((void (*)(uint32_t))IP_ENTRY(1356))(index);
    } else if (adv_record(p_llm_env, found)[64] != 1) {
        goto complete;
    }

    adv_record(p_llm_env, index)[61] = 255;

    status = 18;
    uint8_t type = cmd[4];
    if (type > 4)
        goto complete;
    if (type != 1) {
        uint16_t min_interval = load16(cmd);
        uint16_t max_interval = load16(cmd + 2);
        if (max_interval < min_interval || min_interval < 8 ||
            max_interval > 0x4000)
            goto complete;
    }

    if ((uint8_t)(cmd[13] - 1u) > 6 || cmd[14] > 3 ||
        cmd[5] > 3 || cmd[6] > 1)
        goto complete;

    cfg = ((const uint8_t *(*)(void))PLF_ENTRY(240))();
    uint8_t supports_connectable = cfg[34];
    type = cmd[4];
    if (supports_connectable == 0 && (uint8_t)(type - 2u) > 1)
        goto complete;

    const uint8_t *peer_addr = cmd + 7;
    int directed = type == 1 || type == 4;
    if (directed &&
        ((uint32_t (*)(const uint8_t *, const uint8_t *))
            r_modules_funcs_p[0])(peer_addr, co_null_bdaddr) != 0)
        goto complete;

    env = p_llm_env;
    record = adv_record(env, index);
    uint8_t *adv = load_ptr(record);

    store16(adv + 2, adv_evt_type2prop[cmd[4]]);
    uint16_t max_interval = load16(cmd + 2);
    adv[9] = 0;
    adv[8] = (uint8_t)(max_interval >> 8);
    adv[7] = (uint8_t)max_interval;
    uint16_t min_interval = load16(cmd);
    adv[6] = 0;
    store16(adv + 4, min_interval);
    adv[10] = cmd[13];
    uint8_t own_addr_type = cmd[5];
    adv[11] = own_addr_type;
    adv[12] = cmd[6];
    adv_memcpy(adv + 13, peer_addr, 6);
    adv[19] = directed ? 0 : cmd[14];

    switch (own_addr_type) {
    case 0:
    case 2:
        store32(record + 4, load32(env + 12));
        store16(record + 8, load16(env + 16));
        break;
    case 1:
    case 3:
        adv_memcpy(record + 4, env + 18, 6);
        break;
    default:
        ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
            PLF_ENTRY(12))(own_addr_type, 0, "llm_adv.c", 244);
        break;
    }

    uint32_t active_index = index;
    record = adv_record(p_llm_env, active_index);
    record[64] = 1;
    void **hooks = bt_rf_coex_hooks_p;
    if (hooks != NULL && hooks[1] != NULL) {
        adv = load_ptr(record);
        uint32_t hook_data[3] = {0, 0, 0};
        hook_data[0] = (uint32_t)adv[7] |
                       ((uint32_t)adv[8] << 8) |
                       ((uint32_t)adv[9] << 16);
        ((uint8_t *)hook_data)[4] = adv[10];
        ((void (*)(uint32_t, uint32_t, void *))hooks[1])
            (active_index, 0, hook_data);
    }
    status = 0;

complete:
    ((void (*)(uint32_t, uint32_t))IP_ENTRY(1208))(opcode, status);
    return 0;
}
