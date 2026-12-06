/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly identifies the two log strings but does not include their
 * bytes. To link this unit, extract those strings from rpr_cli.c.o and expose
 * them under the names below. The original .LC14 and .LC15 labels are local
 * and cannot ordinarily be referenced from a separate object.
 */

extern uint8_t  bt_mesh_ext_buf_simple_pull_u8(void *buf);
extern void    *bt_mesh_ext_buf_simple_pull_mem(void *buf, size_t len);
extern uint16_t bt_mesh_ext_buf_simple_pull_le16(void *buf);
extern uint32_t bt_mesh_ext_buf_simple_pull_le32(void *buf);
extern const void *bt_mesh_ext_funcs_get(void);

/* Both logging paths forward the value left in RV32 register a0. */
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int rpr_client_recv(void *model, void *ctx, void *report, size_t len);

/* Keep the external memcpy call rather than allowing builtin expansion. */
extern void *rpr_scan_report_memcpy(void *dst, const void *src, size_t len)
    __asm__("memcpy");

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef int (*uuid_check_fn)(uint8_t *);
typedef uuid_check_fn __attribute__((__may_alias__)) alias_uuid_check_fn;

struct scan_report {
    uint8_t first;
    uint8_t uuid[16];
    uint8_t reserved;
    uint16_t field16;
    uint32_t field32;
};

_Static_assert(sizeof(void *) == 4 && sizeof(size_t) == 4, "RV32 ILP32");
_Static_assert(sizeof(uuid_check_fn) == 4, "RV32 function pointer");
_Static_assert(offsetof(struct scan_report, uuid) == 1, "UUID offset");
_Static_assert(offsetof(struct scan_report, field16) == 18, "16-bit field offset");
_Static_assert(offsetof(struct scan_report, field32) == 20, "32-bit field offset");
_Static_assert(sizeof(struct scan_report) == 24, "report size");

static uint16_t buf_len(const void *buf)
{
    return *(const alias_u16 *)((const unsigned char *)buf + 4);
}

int rpr_scan_report(void *model, void *ctx, void *buf)
{
    uint16_t len = buf_len(buf);
    struct scan_report report = {0};

    if ((len & ~4u) != 19u)
        return bt_mesh_lib_log_error("Invalid RP Scan Report (len %d)", (int)len);

    report.first = bt_mesh_ext_buf_simple_pull_u8(buf);
    const void *uuid = bt_mesh_ext_buf_simple_pull_mem(buf, 16);
    rpr_scan_report_memcpy(report.uuid, uuid, 16);

    uint16_t field16 = bt_mesh_ext_buf_simple_pull_le16(buf);
    uint16_t remaining = buf_len(buf);
    report.field16 = field16;
    if (remaining != 0)
        report.field32 = bt_mesh_ext_buf_simple_pull_le32(buf);

    const unsigned char *funcs = bt_mesh_ext_funcs_get();
    uuid_check_fn check_uuid = *(const alias_uuid_check_fn *)(funcs + 580);
    if (check_uuid(report.uuid) != 0)
        return bt_mesh_lib_log_info("This uuid is already being provisioning, drop\n");

    return rpr_client_recv(model, ctx, &report, sizeof(report));
}
