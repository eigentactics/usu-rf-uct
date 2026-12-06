/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The supplied disassembly uses six RV32 argument registers, not four.
 * It tests the incoming a4 and saves the incoming a5 before any call.
 * The definition below preserves the external symbol and the observed
 * six-argument ABI. A four-argument caller cannot supply those values.
 */

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t s_vote_rc_times;
extern uint32_t s_vote_ps_times;
extern uint8_t s_vote_invalid_list[8];
extern uint8_t s_mesh_last_rcandidate[12];
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t MESH_ZERO_ADDR[6];

extern void esp_mesh_ap_list_update_invalid(void *, void *, uint32_t);
extern void mesh_check_last_rcandidate(void *, void *, void *, void *, void *);
extern void mesh_init_rcandidate(void *, void *, uintptr_t);
extern void mesh_update_rcandidate_rssi(void *);
extern void _mesh_find_root_competitor(void *, void *, void *, void *,
                                       uintptr_t, uintptr_t);

/* Keep both comparisons as calls to the external memcmp symbol. */
extern int mesh_competitor_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef void *mesh_pointer_slot __attribute__((__may_alias__));
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static void *load_pointer(const void *base, size_t offset)
{
    return *(const mesh_pointer_slot *)((const uint8_t *)base + offset);
}

static int candidate_needs_init(void)
{
    return mesh_competitor_memcmp(s_mesh_rcandidate, MESH_ZERO_ADDR, 6) == 0
        || s_mesh_rcandidate[6] == 0x88;
}

uint32_t mesh_find_root_competitor(void *context, void *first_list,
                                   void *second_list, void *arg3,
                                   uintptr_t arg4, uintptr_t arg5)
{
    if (arg4 == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
                if (write_log != NULL) {
                    static const char tag[] = "mesh";
                    static const char format[] =
                        "I (%d) %s: %s %u null args\n";
                    static const char file[] = "mesh_parent.c";
                    uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    write_log(3, tag, format, (int32_t)timestamp,
                              tag, file, 6973u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    uint32_t times = context != NULL ? s_vote_rc_times : s_vote_ps_times;
    esp_mesh_ap_list_update_invalid(second_list, s_vote_invalid_list, times);
    esp_mesh_ap_list_update_invalid(first_list, s_vote_invalid_list, times);
    mesh_check_last_rcandidate(context, s_mesh_last_rcandidate,
                               first_list, second_list, s_vote_invalid_list);

    if (candidate_needs_init())
        mesh_init_rcandidate(context, second_list, arg5);
    else
        mesh_update_rcandidate_rssi(context);

    const uint8_t *first = first_list;
    void *node = load_pointer(first, 0);
    if (node != NULL && first[4] != 0) {
        uint8_t i = 0;
        do {
            const uint8_t *ie = load_pointer(node, 92);
            if (ie == NULL) {
                node = load_pointer(node, 112);
            } else if ((ie[30] & 2u) != 0) {
                _mesh_find_root_competitor(context, (void *)ie, node,
                                           arg3, arg4, arg5);
                node = load_pointer(node, 112);
            }
            /* A non-null IE without bit 1 set leaves the cursor unchanged. */
            ++i;
        } while (i < first[4]);
    }

    if (candidate_needs_init())
        mesh_init_rcandidate(context, second_list, arg5);

    const uint8_t *second = second_list;
    node = load_pointer(second, 0);
    if (node != NULL && second[4] != 0) {
        uint8_t i = 0;
        uint8_t count;
        do {
            void *ie = load_pointer(node, 92);
            if (ie != NULL)
                _mesh_find_root_competitor(context, ie, node,
                                           arg3, arg4, arg5);
            count = second[4];
            ++i;
            node = load_pointer(node, 112);
        } while (i < count);
    }

    return 0;
}
