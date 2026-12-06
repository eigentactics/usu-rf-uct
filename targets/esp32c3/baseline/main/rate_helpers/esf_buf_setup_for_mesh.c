/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/esf_buf.h"

int esf_buf_setup_for_mesh(void)
{
    g_eb_list_desc[4].max = 64;
    g_eb_list_desc[ESF_BUF_TYPE_MGMT_SHORT].max = 128;
    g_eb_list_desc[2].max = 64;

    return 0;
}
