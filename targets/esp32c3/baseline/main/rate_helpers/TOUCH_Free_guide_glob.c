/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pETGuideGlob;
extern void *pCHListHead;
extern void *pCHListTral;
extern void **g_osi_funcs_p;

typedef void (*osi_free_fn)(void *);

uint32_t TOUCH_Free_guide_glob(void)
{
    void *guide = pETGuideGlob;
    if (guide != NULL) {
        ((osi_free_fn)g_osi_funcs_p[44])(guide);
        pETGuideGlob = NULL;
    }

    void *node = pCHListHead;
    while (node != NULL) {
        void *next;
        const unsigned char *src = (const unsigned char *)node + 12;
        unsigned char *dst = (unsigned char *)&next;
        for (size_t i = 0; i < sizeof next; ++i)
            dst[i] = src[i];

        pCHListTral = next;
        ((osi_free_fn)g_osi_funcs_p[44])(node);
        node = pCHListTral;
    }

    pCHListTral = NULL;
    pCHListHead = NULL;
    return 0;
}
