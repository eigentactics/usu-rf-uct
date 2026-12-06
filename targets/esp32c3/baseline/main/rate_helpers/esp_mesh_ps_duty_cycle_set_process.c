/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* The binary accesses this symbol through byte offset 26. */
extern uint8_t esp_mesh_ps_duty[];
extern uint8_t esp_mesh_remain_nwk_duty[15];
extern uint32_t g_mesh_is_root;
extern uint8_t g_is_root_fixed;
extern uint32_t g_mesh_init_ps_type;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_get_running_active_duty_cycle(void);
extern void mesh_nwk_duty_set_remaining(void *);
extern uint32_t mesh_nwk_duty_check_allowed(void *);
extern void mesh_nwk_duty_clr_remaining(void);
extern uint32_t mesh_nwk_duty_master_is_root(void *);
extern uint32_t mesh_nwk_duty_process_remaining(void *, void *, uint32_t);
extern void mesh_nwk_duty_set_master_identity(uint32_t, uint32_t, uint32_t,
                                             uint32_t, uint32_t);
extern uint32_t ieee80211_sta_is_connected(void);
extern uint32_t pm_is_open(void);
extern void pm_stop(uint32_t);
extern void ieee80211_vnd_mesh_update_beacon(uint32_t);

/* Keep this as an external call rather than an inlined builtin. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

static uint32_t load_duration(const volatile uint8_t *p)
{
    uint32_t b4 = p[4];
    uint32_t b3 = p[3];
    uint32_t b5 = p[5];
    uint32_t b6 = p[6];

    return b3 | (b4 << 8) | (b5 << 16) | (b6 << 24);
}

static uint8_t mesh_root_byte(void)
{
    return *(const volatile uint8_t *)&g_mesh_is_root;
}

uint32_t esp_mesh_ps_duty_cycle_set_process(uint32_t set_device,
                                           uint32_t set_network,
                                           uint32_t check_allowed,
                                           uint32_t flags,
                                           void *data)
{
    uint8_t *raw = data;
    const volatile uint8_t *p = raw;
    volatile uint8_t *duty = esp_mesh_ps_duty;
    uint8_t active = 0;

    if (data == NULL)
        return 258;

    if (set_device != 0) {
        duty[1] = p[1];
        uint8_t old = duty[0];
        uint8_t next = p[0];
        duty[0] = next | (old & 0x80u);
        active = (uint8_t)esp_mesh_get_running_active_duty_cycle();
        duty[26] = UINT8_MAX;
    }

    if (set_network != 0) {
        uint8_t flag1 = (uint8_t)(flags >> 8);
        uint8_t flag2 = (uint8_t)(flags >> 16);

        if (check_allowed != 0) {
            mesh_nwk_duty_set_remaining(data);
            uint32_t status = mesh_nwk_duty_check_allowed(data);
            if (status != 0)
                return (status == 0x4036u || status == 0x4037u) ? 0 : status;
        } else {
            uint32_t duration = load_duration(p);

            if (flag1 == 0) {
                if (duration == UINT32_MAX) {
                    mesh_nwk_duty_clr_remaining();
                } else if ((flags >> 24) == 0 ||
                           duration == UINT32_MAX - 1u ||
                           mesh_nwk_duty_master_is_root(raw + 7) == 0) {
                    if (esp_mesh_remain_nwk_duty[0] != 0 &&
                        (duration == UINT32_MAX - 1u ||
                         p[2] < esp_mesh_remain_nwk_duty[1])) {
                        if (mesh_nwk_duty_process_remaining(
                                esp_mesh_remain_nwk_duty, data, flag2 != 0) == 0)
                            return 0;
                    }
                }
            }
        }

        duty[2] = p[2];
        uint32_t duration = load_duration(p);
        duty[3] = (uint8_t)duration;
        duty[4] = (uint8_t)(duration >> 8);
        duty[6] = (uint8_t)(duration >> 24);
        uint8_t byte15 = p[15];
        duty[5] = (uint8_t)(duration >> 16);
        duty[15] = byte15;

        if ((mesh_root_byte() != 0 && g_is_root_fixed != 0) ||
            ieee80211_sta_is_connected() != 0 || flag2 != 0) {
            if (check_allowed != 0 || flag1 != 0) {
                uint32_t master_duration = load_duration(p);
                uint8_t master_byte15 = p[15];
                uint8_t master_duty = p[2];
                mesh_nwk_duty_set_master_identity(master_duty, master_duration,
                                                  master_byte15, 1, flag1 != 0);
            } else {
                uint8_t flag0 = (uint8_t)flags;
                if (flag0 != 0)
                    duty[14] = flag0;

                if (load_duration(p) != UINT32_MAX - 1u)
                    mesh_copy(esp_mesh_ps_duty + 7, raw + 7, 6);

                uint8_t incoming_seq = p[13];
                uint8_t current_seq = duty[13];
                uint8_t delta = (uint8_t)(incoming_seq - current_seq);
                if (delta != 0 && delta < 128u)
                    duty[13] = incoming_seq;

                uint64_t (*get_time)(void) =
                    (uint64_t (*)(void))g_osi_funcs_p[66];
                uint64_t time = get_time();

                duty[18] = (uint8_t)(time >> 8);
                duty[19] = (uint8_t)(time >> 16);
                duty[22] = (uint8_t)(time >> 40);
                duty[23] = (uint8_t)(time >> 48);
                uint8_t old = duty[0];
                duty[17] = (uint8_t)time;
                duty[21] = (uint8_t)(time >> 32);
                duty[20] = (uint8_t)(time >> 24);
                duty[24] = (uint8_t)(time >> 56);
                if ((old & 0x80u) != 0)
                    duty[0] = old & 0x7fu;
            }
        }

        active = (uint8_t)esp_mesh_get_running_active_duty_cycle();
    }

    if (g_mesh_init_ps_type != 0) {
        if (active == 100 && mesh_root_byte() == 0 && pm_is_open() != 0)
            pm_stop(0);
        ieee80211_vnd_mesh_update_beacon(1);
    }

    return 0;
}
