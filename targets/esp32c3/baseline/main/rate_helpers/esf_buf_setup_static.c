/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

#include "pp/esf_buf.h"

#define ESP_ERR_NO_MEM 0x101

extern void *esf_buf_alloc_dynamic(void *, uint32_t, const void *);
extern void esf_buf_recycle(void *);
extern void wifi_log(int, int, int, const char *, ...);

int esf_buf_setup_static(uint32_t index, uint32_t count, uint32_t size)
{
    struct esf_buf_list_desc *list = &g_eb_list_desc[index];

    list->static_num = (uint16_t)count;

    while (count != 0) {
        --count;
        void *buf = esf_buf_alloc_dynamic(list, size, NULL);
        if (buf == NULL) {
            wifi_log(1, 1024, 2, "esf_buf_setup_static: alloc eb fail(%d)",
                     (unsigned int)index);
            return ESP_ERR_NO_MEM;
        }
        esf_buf_recycle(buf);
    }

    return 0;
}
