/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_delivery_toSelf(void *, void *, uint32_t, uint32_t);
extern uint32_t mesh_process_mgmt_root_switch(void *, void *);
extern uint32_t mesh_process_mgmt_routing_table(void *, void *, void *, void *);
extern const char *opt_type2str(unsigned int);

typedef void (*mesh_log_fn)(unsigned int, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

static mesh_log_fn get_logger(void ***table)
{
    if (g_log_level <= 2)
        return NULL;

    *table = g_osi_funcs_p;
    if (*table == NULL)
        return NULL;

    return (mesh_log_fn)(*table)[83];
}

static void log_null_argument(unsigned int line)
{
    void **table;
    mesh_log_fn log = get_logger(&table);

    if (log != NULL) {
        uint32_t time = ((mesh_timestamp_fn)table[85])();
        log(3, "mesh", "I (%d) %s: %s %u null args\n",
            (int32_t)time, "mesh", "mesh_main.c", line);
    }
}

uint32_t esp_mesh_process_options(void *arg0, void *arg1,
                                  uint32_t arg2, uint32_t arg3)
{
    uint8_t *descriptor = arg0;
    uint8_t *frame;
    uint8_t *option;
    uint32_t base;
    uint32_t flags;
    int has_option = 0;

    if (!g_is_mesh_started) {
        void **table;
        mesh_log_fn log = get_logger(&table);

        if (log != NULL) {
            uint32_t time = ((mesh_timestamp_fn)table[85])();
            log(3, "mesh", "I (%d) %s: mesh is not started\n",
                (int32_t)time, "mesh");
        }
        return 0x4004;
    }

    if (descriptor == NULL) {
        log_null_argument(74);
        return 0x4008;
    }

    frame = (uint8_t *)(uintptr_t)load_le32(descriptor);
    if (frame == NULL) {
        log_null_argument(75);
        return 0x4008;
    }

    base = g_mesh_topology == 0 ? 28u : 33u;
    flags = load_le32(frame + 18);
    option = frame + 14 + base;

    /* Preserve the argument registers left live at the delivery tail call. */
    arg3 = flags;
    if ((flags & 0x01000000u) != 0) {
        arg2 = 3;
        has_option = ((uint32_t)frame[15] * 4u - base) > 3u;
    }
    if (!has_option) {
        arg3 = flags & 0x00800000u;
        if (arg3 != 0)
            has_option = ((uint32_t)frame[15] * 4u - base) > 2u;
    }

    if (has_option) {
        switch (option[0]) {
        case 8:
            return esp_mesh_delivery_toSelf(arg0, arg1, arg2, arg3);
        case 1:
            if (load_le16(option + 1) == 8u)
                return mesh_process_mgmt_root_switch(option, option + 3);
            break;
        case 5:
            return mesh_process_mgmt_routing_table(option, option + 3,
                                                   frame + 28, descriptor + 12);
        default:
            break;
        }
    }

    {
        void **table;
        mesh_log_fn log = get_logger(&table);

        if (log != NULL) {
            uint32_t time = ((mesh_timestamp_fn)table[85])();
            const char *direction =
                (load_le32(descriptor + 40) & 1u) ? "xmit" : "forward";
            unsigned int src0 = frame[28];
            unsigned int src1 = frame[29];
            unsigned int src2 = frame[30];
            unsigned int src3 = frame[31];
            unsigned int src4 = frame[32];
            unsigned int src5 = frame[33];
            unsigned int type = option[0];
            const char *name = opt_type2str(type);
            int length = (int)load_le16(option + 1);

            log(3, "mesh",
                "I (%d) %s: [option]unexpected, "
                "%s[SRC]%02x:%02x:%02x:%02x:%02x:%02x, opt:%d(%s), len:%d\n",
                (int32_t)time, "mesh", direction,
                src0, src1, src2, src3, src4, src5,
                (int)type, name, length);
        }
    }

    return 0x4015;
}
