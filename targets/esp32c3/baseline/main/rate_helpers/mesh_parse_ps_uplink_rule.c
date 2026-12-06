/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

/* The routine accesses this symbol through byte offset 26. */
extern uint8_t esp_mesh_ps_duty[];
extern uint8_t esp_mesh_appie[64];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern int rule_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern const char *dutytype2str(unsigned int);
extern void ieee80211_mesh_quick_get(void *, unsigned int, void *);
extern void mesh_nwk_duty_post_event(unsigned int, void *, void *);

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned int, const char *, const char *, ...);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t mesh_parse_ps_uplink_rule(void *context, void *rule, uint32_t mode)
{
    uint8_t *const local = esp_mesh_ps_duty;
    const uint8_t *const incoming = rule;
    uint32_t result = 0;

    local[26] = 0;

    if (mode != 0) {
        int master_differs = rule_memcmp(local + 7, incoming + 7, 6);
        unsigned int local_duty = local[2];
        unsigned int incoming_duty = incoming[2];

        if (master_differs == 0) {
            if (incoming_duty != local_duty ||
                load_le32(incoming + 3) != load_le32(local + 3) ||
                incoming[13] != local[13] ||
                incoming[15] != local[15]) {
                result = 1;
            }
        } else if (incoming_duty != local_duty) {
            if (incoming_duty > local_duty)
                result = 2;
        } else {
            /* Bias the sign bit to reproduce RV32 signed comparison. */
            uint32_t incoming_value = load_le32(incoming + 3);
            uint32_t local_value = load_le32(local + 3);
            if ((incoming_value ^ UINT32_C(0x80000000)) >
                (local_value ^ UINT32_C(0x80000000))) {
                result = 3;
            }
        }
    } else {
        unsigned int incoming_seq = incoming[13];
        unsigned int local_seq = local[13];
        unsigned int delta = (incoming_seq - local_seq) & 0xffu;

        if (delta != 0 && delta < 0x80u) {
            if (g_log_level > 2u) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL && osi[83] != NULL) {
                    mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
                    uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    int sync_update = incoming[13];
                    int device_duty = local[2];
                    const char *device_type = dutytype2str(local[0]);
                    unsigned int parent_type_code = incoming[0];
                    int device_rule = local[15];
                    int parent_duty = incoming[2];
                    const char *parent_type = dutytype2str(parent_type_code);
                    int parent_rule = incoming[15];

                    write_log(3, "mesh",
                              "I (%d) %s: (uplink)from parent, receive uplink, "
                              "sync update:%d, device(%d, %s, rule:%d), "
                              "parent(%d, %s, rule:%d)\n\n\n",
                              (int)timestamp, "mesh", sync_update,
                              device_duty, device_type, device_rule,
                              parent_duty, parent_type, parent_rule);
                }
            }

            local[13] = incoming[13];
            if (load_le32(local + 3) == UINT32_C(0xfffffffe)) {
                uintptr_t appie = (uintptr_t)load_le32(esp_mesh_appie);
                ieee80211_mesh_quick_get((void *)(appie + 2u), 15, local + 7);
            }
        } else if (incoming_seq == local_seq && (local[0] & 0x80u) != 0) {
            mesh_nwk_duty_post_event(0, context, rule);
        }
    }

    local[25] = (uint8_t)result;
    return result;
}
