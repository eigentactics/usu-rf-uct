/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint8_t g_mesh_ext_vote_state[28];
extern void **g_osi_funcs_p;

extern int32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern int __eqsf2(float, float);
extern double __extendsfdf2(float);

/* Keep the archive's calls rather than expanding compiler builtins. */
extern void *mesh_waive_memset(void *, int, size_t) __asm__("memset");
extern void *mesh_waive_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_main.c";

static float mesh_waive_float(uint32_t bits)
{
    union {
        uint32_t bits;
        float value;
    } repr;

    repr.bits = bits;
    return repr.value;
}

uint32_t mesh_process_mgmt_root_waive(void *arg0, void *arg1,
                                    uint32_t arg2, uint32_t arg3)
{
    uint32_t event[46];
    void **osi;
    mesh_log_fn log;
    uint32_t timestamp;

    (void)arg2;
    (void)arg3;

    if (!g_is_mesh_started) {
        if (g_log_level > 2) {
            osi = g_osi_funcs_p;
            if (osi && (log = (mesh_log_fn)osi[83]) != 0) {
                timestamp = ((mesh_timestamp_fn)osi[85])();
                log(3, mesh_tag, "I (%d) %s: mesh is not started\n",
                    timestamp, mesh_tag);
            }
        }
        return UINT32_C(0x4004);
    }

    if (!arg0 || !arg1) {
        if (g_log_level > 2) {
            osi = g_osi_funcs_p;
            if (osi && (log = (mesh_log_fn)osi[83]) != 0) {
                timestamp = ((mesh_timestamp_fn)osi[85])();
                log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                    timestamp, mesh_tag, mesh_file, arg0 ? 1232u : 1231u);
            }
        }
        return UINT32_C(0x4008);
    }

    mesh_waive_memset(event, 0, sizeof event);
    mesh_waive_memcpy(event + 1, arg1, 24);

    if ((g_mesh_ext_vote_state[0] & 1u) && event[5] != 2u)
        return UINT32_C(0x4016);

    event[0] = 31;
    event[6] = 1;
    (void)esp_mesh_push_to_nwk_queue(event, 0);

    if (__eqsf2(mesh_waive_float(event[1]), 0.0f) != 0)
        return 0;

    osi = g_osi_funcs_p;
    if (osi && (log = (mesh_log_fn)osi[83]) != 0) {
        const char *rc;
        int32_t reason;
        double threshold;

        timestamp = ((mesh_timestamp_fn)osi[85])();
        rc = ((const unsigned char *)event)[8] ? "rc specified, " : "";
        reason = (int32_t)event[5];
        threshold = __extendsfdf2(mesh_waive_float(event[1]));
        log(2, mesh_tag,
            "W (%d) %s: [%s,%d] <MESH_NEW_ROOT_VOTE_START>"
            "%sattempts:%d, percentage threshold:%f, reason:%d\n",
            timestamp, mesh_tag, mesh_file, 1244, rc,
            (int32_t)event[3], threshold, reason);
    }

    osi = g_osi_funcs_p;
    if (osi && (log = (mesh_log_fn)osi[83]) != 0) {
        timestamp = ((mesh_timestamp_fn)osi[85])();
        log(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
            timestamp, mesh_tag, mesh_file, 1249);
    }

    return 0;
}
