/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *gWapiSm;
extern int wapi_sm_parse_wapi_ie(uint8_t *, uint32_t, uint8_t *);
extern int wapi_sm_set_param(void *, int, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

int wapi_parse_wapi_ie(uint8_t *ie, uint32_t len, uint8_t *out)
{
    void *sm = gWapiSm;

    if (out == 0)
        return -1;

    int ret = wapi_sm_parse_wapi_ie(ie, len, out);
    if (ret == 0 && sm != 0) {
        (void)wapi_sm_set_param(sm, 3, load_le32(out + 12));
        (void)wapi_sm_set_param(sm, 1, load_le32(out + 4));
        (void)wapi_sm_set_param(sm, 2, load_le32(out + 8));
    }

    return ret;
}
