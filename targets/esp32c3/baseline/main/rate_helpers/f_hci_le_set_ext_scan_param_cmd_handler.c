/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t word32 __attribute__((__may_alias__));

static uint8_t *activity_table(void)
{
    uint8_t *env = (uint8_t *)p_llm_env;
    return (uint8_t *)(uintptr_t)*(const word32 *)(env + 8);
}

static uint8_t *activity_at(uint8_t index)
{
    return activity_table() + 68u * index;
}

static unsigned read_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

uint32_t f_hci_le_set_ext_scan_param_cmd_handler(uint32_t param,
                                                uint32_t opcode)
{
    typedef const uint8_t *(*get_config_fn)(void);
    typedef uint32_t (*alloc_activity_fn)(uint8_t *);
    typedef void (*release_fn)(void *);
    typedef void (*complete_fn)(uint32_t, uint32_t);

    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    uint8_t *env = (uint8_t *)p_llm_env;
    uint8_t index = 0;
    uint32_t status = 12;
    uint32_t retained = 0;
    unsigned count;

    if (env[215] == 1)
        goto complete;
    env[215] = 2;

    for (;;) {
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
        if (index >= config[13])
            break;
        if ((uint8_t)(activity_at(index)[64] - 6) <= 2)
            break;
        ++index;
    }

    {
        const uint8_t *config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
        if (index >= config[13]) {
            status = ((alloc_activity_fn)r_ip_funcs_p[1196 / 4])(&index);
            if (status != 0)
                goto complete;
        } else if (activity_at(index)[64] != 6) {
            goto complete;
        }
    }

    status = 18;
    switch (cmd[2]) {
    case 1:
    case 4:
        count = 1;
        break;
    case 5:
        count = 2;
        break;
    default:
        goto complete;
    }

    for (unsigned i = 0; i < count; ++i) {
        const uint8_t *phy = cmd + 4 + 6u * i;
        unsigned window = read_le16(phy + 4);
        unsigned interval = read_le16(phy + 2);
        if (interval < window || phy[0] > 1 || window < 4 || interval < 4)
            goto complete;
    }
    if (cmd[0] > 3 || cmd[1] > 3)
        goto complete;

    {
        uint32_t old_param = *(const word32 *)activity_at(index);
        if (old_param != 0) {
            ((release_fn)r_modules_funcs_p[216 / 4])(
                (void *)(uintptr_t)(old_param - 12u));
            *(word32 *)activity_at(index) = 0;
        }
    }

    {
        uint8_t *table = activity_table();
        *(word32 *)(table + 68u * index) = param;
        table[68u * index + 64] = 6;
    }
    status = 0;
    retained = 1;

complete:
    ((complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return retained;
}
