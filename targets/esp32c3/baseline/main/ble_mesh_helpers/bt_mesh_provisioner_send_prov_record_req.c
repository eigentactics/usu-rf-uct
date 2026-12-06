/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * The disassembly identifies the three format strings but does not show
 * their bytes. The defaults below preserve the logging calls and their
 * argument order, not the exact log text. Define these macros to the
 * original string literals to reproduce the log text exactly.
 */
#ifndef PROV_RECORD_REQ_LC25
#define PROV_RECORD_REQ_LC25 \
    "Provisioning record request: id=%u, offset=%u, fragment size=%u"
#endif

#ifndef PROV_RECORD_REQ_LC28
#define PROV_RECORD_REQ_LC28 "Invalid provisioning link index: %u"
#endif

#ifndef PROV_RECORD_REQ_LC30
#define PROV_RECORD_REQ_LC30 "Invalid provisioning record ID: %u"
#endif

extern const void *bt_mesh_ext_funcs_get(void);
extern uint32_t bt_mesh_ext_prov_link_test_bit(void *link, uint32_t bit);
extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);
extern void send_prov_record_req(void *link);

/* These types describe the register-level calls on the pinned RV32 ABI. */
typedef uint32_t (*get_limit_fn)(void);
typedef uintptr_t (*get_base_fn)(void);
typedef void (*link_action_fn)(void *, uint32_t);
typedef uint32_t (*link_get_fn)(void *);

_Static_assert(sizeof(uintptr_t) == 4 &&
               sizeof(get_limit_fn) == 4 &&
               sizeof(get_base_fn) == 4 &&
               sizeof(link_action_fn) == 4 &&
               sizeof(link_get_fn) == 4,
               "Expected the ESP32-C3 RV32 ILP32 ABI");

/* Read each slot without assuming a C type for the external table. */
#define DEFINE_SLOT_LOADER(name, type)                                  \
    static type name(unsigned int offset)                               \
    {                                                                   \
        const unsigned char *table = bt_mesh_ext_funcs_get();            \
        type fn;                                                        \
        memcpy(&fn, table + offset, sizeof fn);                         \
        return fn;                                                      \
    }

DEFINE_SLOT_LOADER(load_get_limit, get_limit_fn)
DEFINE_SLOT_LOADER(load_get_base, get_base_fn)
DEFINE_SLOT_LOADER(load_link_action, link_action_fn)
DEFINE_SLOT_LOADER(load_link_get, link_get_fn)

#undef DEFINE_SLOT_LOADER

int bt_mesh_provisioner_send_prov_record_req(uint32_t link_index,
                                             uint32_t record_id,
                                             uint32_t fragment_offset,
                                             uint32_t fragment_size)
{
    uint32_t limit = load_get_limit(32)();
    if (link_index >= limit) {
        bt_mesh_lib_log_error("Invalid provisioning link index %u", (unsigned int)link_index);
        return -22;
    }

    if (record_id > 18u) {
        bt_mesh_lib_log_error("Invalid provisioning record id %u", (unsigned int)record_id);
        return -22;
    }

    uintptr_t base = load_get_base(28)();
    void *link = (void *)(base + (uintptr_t)link_index);

    if (bt_mesh_ext_prov_link_test_bit(link, 3u) == 0u) {
        load_link_action(40)(link, 2u);
        return -22;
    }

    load_link_action(60)(link, record_id);
    load_link_action(68)(link, fragment_offset);
    load_link_action(76)(link, fragment_size);

    uint32_t stored_id = load_link_get(56)(link);
    uint32_t stored_offset = load_link_get(64)(link);
    uint32_t stored_size = load_link_get(72)(link);

    bt_mesh_lib_log_info("record_id: 0x%04x, offset: 0x%04x, max_size: 0x%04x",
                         (unsigned int)stored_id,
                         (unsigned int)stored_offset,
                         (unsigned int)stored_size);
    send_prov_record_req(link);
    return 0;
}
