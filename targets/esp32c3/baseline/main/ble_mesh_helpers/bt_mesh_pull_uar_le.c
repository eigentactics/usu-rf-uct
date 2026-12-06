/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
typedef const unsigned char *uar_data_ptr __attribute__((__may_alias__));
typedef unsigned short uar_halfword __attribute__((__may_alias__));

extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, unsigned int len);
extern unsigned int bt_mesh_ext_get_le16(const void *src);

unsigned int bt_mesh_pull_uar_le(void *buf, void *out)
{
    const unsigned char *data = *(const volatile uar_data_ptr *)buf;
    unsigned int len = 2u + (data[0] & 1u);
    const volatile unsigned char *pulled =
        bt_mesh_ext_buf_simple_pull_mem(buf, len);
    volatile uar_halfword *field = (volatile uar_halfword *)out;
    unsigned int old = *field;
    unsigned int flag = pulled[0];

    *field = (uar_halfword)((old & ~1u) | (flag & 1u));

    unsigned int value = bt_mesh_ext_get_le16((const void *)pulled);
    unsigned int retained = *field & 1u;
    value &= ~1u;
    *field = (uar_halfword)(value | retained);

    if (retained != 0u)
        ((volatile unsigned char *)out)[2] = pulled[2];

    return value;
}
