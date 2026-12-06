/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/*
 * The disassembly supplies relocations to .LC0–.LC3 but not their bytes.
 * To reproduce the original key lookup and logging, provide the exact
 * NUL-terminated contents of those literals under these four link symbols.
 */
static const char bt_mesh_recovery_dft_lc0[] = "mesh/dft/%04x";

extern uint16_t bt_mesh_ext_sub_get_net_idx(void *sub);
extern void *bt_mesh_ext_funcs_get(void);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern void *bt_mesh_ext_buf_simple_pull_mem(void *buf, size_t len);
extern void *bt_mesh_ext_calloc(size_t size);
extern void bt_mesh_ext_mutex_create(void *mutex);
extern void forwarding_table_entry_timer_init(void *entry);
extern void bt_mesh_ext_r_mutex_lock(void *mutex);
extern void bt_mesh_ext_r_mutex_unlock(void *mutex);
extern void bt_mesh_ext_free_buf(void *buf);
extern void bt_mesh_lib_log_debug(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/* Aligned ABI fields in objects owned by the binary library. */
typedef uint16_t abi_u16 __attribute__((__may_alias__));
typedef uint32_t abi_u32 __attribute__((__may_alias__));
typedef unsigned char *abi_link __attribute__((__may_alias__));
typedef void *(*storage_get_fn)(const char *) __attribute__((__may_alias__));
typedef void *(*sub_get_fn)(void *) __attribute__((__may_alias__));
typedef void (*sub_set_fn)(void *, uint16_t) __attribute__((__may_alias__));

static inline uint16_t read_le16(const unsigned char *p)
{
    return (uint16_t)((unsigned)p[0] | ((unsigned)p[1] << 8));
}

static inline uint16_t remaining(const void *buf)
{
    return *(const abi_u16 *)((const unsigned char *)buf + 4);
}

static inline void put_u16(unsigned char *p, uint16_t value)
{
    *(abi_u16 *)p = value;
}

static inline void put_zero_word(unsigned char *p)
{
    *(abi_u32 *)p = 0;
}

static inline unsigned char *get_link(const unsigned char *p)
{
    return *(const abi_link *)p;
}

static inline void put_link(unsigned char *p, unsigned char *value)
{
    *(abi_link *)p = value;
}

int bt_mesh_recovery_directed_forwarding_table(void *sub)
{
    _Alignas(4) char key[16] = {0};
    unsigned int net_idx = bt_mesh_ext_sub_get_net_idx(sub);
    sprintf(key, bt_mesh_recovery_dft_lc0, net_idx);

    const unsigned char *ops = bt_mesh_ext_funcs_get();
    void *buf = (*(const storage_get_fn *)(ops + 316))(key);
    if (buf == NULL) {
        net_idx = bt_mesh_ext_sub_get_net_idx(sub);
        bt_mesh_lib_log_debug("dft 0x%04x data is null", net_idx);
        return 0;
    }

    uint16_t count = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t state = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint32_t extra = (uint32_t)remaining(buf) - 18u * count;

    if ((extra & 3u) != 0) {
        bt_mesh_lib_log_error("Invalid number of dependent node");
        bt_mesh_ext_free_buf(buf);
        return -1;
    }

    /* The RV32 slli/srli pair retains bits 2 through 17 of extra. */
    unsigned char *entry =
        bt_mesh_ext_calloc(68u * count + 8u * ((extra << 14) >> 16));
    if (entry == NULL) {
        bt_mesh_lib_log_error("Out of memory");
        return -1;
    }

    unsigned char *first = NULL;
    unsigned char *last = NULL;

    while (remaining(buf) != 0) {
        const unsigned char *rec = bt_mesh_ext_buf_simple_pull_mem(buf, 18);
        unsigned char *next = entry + 68;

        entry[16] = (unsigned char)((entry[16] & 0xf8u) | (rec[0] & 7u));
        put_u16(entry + 24, read_le16(rec + 1));
        entry[26] = rec[3];
        put_u16(entry + 36, read_le16(rec + 6));
        entry[38] = rec[8];
        put_u16(entry + 48, read_le16(rec + 11));
        entry[50] = rec[13];
        put_u16(entry + 52, read_le16(rec + 14));
        uint16_t field54 = read_le16(rec + 16);
        put_zero_word(entry + 40);
        put_u16(entry + 54, field54);
        put_zero_word(entry + 44);
        put_link(entry + 28, NULL);
        put_link(entry + 32, NULL);

        bt_mesh_ext_mutex_create(entry + 20);
        forwarding_table_entry_timer_init(entry);

        for (unsigned int offset = 4; offset <= 9; offset += 5) {
            for (uint16_t i = 0; i < read_le16(rec + offset); ++i) {
                const unsigned char *item =
                    bt_mesh_ext_buf_simple_pull_mem(buf, 4);
                unsigned char b2 = item[2];
                unsigned char b0 = item[0];
                unsigned char b1 = item[1];
                next[6] = b2;
                next[4] = b0;
                next[5] = b1;
                unsigned char b3 = item[3];
                put_link(next, NULL);
                next[7] = b3;

                unsigned char *tail = get_link(entry + 32);
                if (tail != NULL) {
                    put_link(tail, next);
                    put_link(entry + 32, next);
                } else {
                    put_link(entry + 32, next);
                    put_link(entry + 28, next);
                }
                next += 8;
            }
        }

        put_link(entry, NULL);
        if (last != NULL)
            put_link(last, entry);
        else
            first = entry;
        last = entry;
        entry = next;
    }

    ops = bt_mesh_ext_funcs_get();
    bt_mesh_ext_r_mutex_lock((*(const sub_get_fn *)(ops + 536))(sub));

    ops = bt_mesh_ext_funcs_get();
    unsigned char *list = (*(const sub_get_fn *)(ops + 540))(sub);
    unsigned char *old_tail = get_link(list + 4);
    if (old_tail != NULL)
        put_link(old_tail, first);
    else
        put_link(list, first);
    put_link(list + 4, last);

    ops = bt_mesh_ext_funcs_get();
    bt_mesh_ext_r_mutex_unlock((*(const sub_get_fn *)(ops + 536))(sub));

    ops = bt_mesh_ext_funcs_get();
    (*(const sub_set_fn *)(ops + 528))(sub, state);
    bt_mesh_ext_free_buf(buf);
    return 0;
}
