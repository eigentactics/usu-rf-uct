/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_parent_candidate_get_progress(void *);
extern int ieee80211_ioctl(void *);

typedef void *(*zalloc_fn)(size_t);

struct mesh_parent_candidate_request {
    uint8_t command;
    uint8_t reserved_1[3];
    int (*progress)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    void *candidate;
    uint8_t reserved_16[8];
};

_Static_assert(sizeof(struct mesh_parent_candidate_request) == 24,
               "Unexpected request size");
_Static_assert(offsetof(struct mesh_parent_candidate_request, progress) == 4,
               "Unexpected callback offset");
_Static_assert(offsetof(struct mesh_parent_candidate_request, field_8) == 8,
               "Unexpected field offset");
_Static_assert(offsetof(struct mesh_parent_candidate_request, field_10) == 10,
               "Unexpected field offset");
_Static_assert(offsetof(struct mesh_parent_candidate_request, candidate) == 12,
               "Unexpected argument offset");

int esp_mesh_get_parent_candidate(void *candidate)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    if (candidate == NULL)
        return 0x102;

    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / sizeof(void *)];
    struct mesh_parent_candidate_request *request = zalloc(sizeof *request);
    if (request != NULL) {
        request->command = 70;
        request->progress = wifi_mesh_parent_candidate_get_progress;
        request->field_8 = 0;
        request->field_10 = 0;
        request->candidate = candidate;
        (void)ieee80211_ioctl(request);
    }

    return 0;
}
