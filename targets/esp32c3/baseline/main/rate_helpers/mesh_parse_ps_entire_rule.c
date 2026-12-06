/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* The duty symbol is also the base of the state bytes at offsets 16, 25,
   and 26. Leave its extent unspecified here to cover those accesses. */
extern uint8_t esp_mesh_ps_duty[];
extern uint8_t esp_mesh_appie[64];
extern uint8_t MESH_BCAST_ADDR[6];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern int mesh_nwk_duty_master_is_root(const void *);
extern const char *dutytype2str(unsigned);
extern void ieee80211_mesh_quick_get(void *, unsigned, void *);
extern int compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static int sequence_delta(uint8_t incoming, uint8_t current)
{
    unsigned delta = (uint8_t)(incoming - current);
    return delta < 128 ? (int)delta : (int)delta - 256;
}

static void log_expiry(const uint8_t *incoming, const uint8_t *duty,
                       uint32_t child)
{
    static const char tag[] = "mesh";
    static const char format[] =
        "I (%d) %s: (entire)receive expire, from %s%d), "
        "diff master(income:%02x:%02x:%02x:%02x:%02x:%02x, "
        "dev:%02x:%02x:%02x:%02x:%02x:%02x), sync update:%d, "
        "device(%d, %s, rule:%d), income(%d, %s, rule:%d)\n\n\n";

    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
    const char *source = child ? "child(cidx:" : "parent(";
    int index = child ? (int)*(const uint8_t *)(uintptr_t)child - 1 : 0;

    unsigned i0 = incoming[7], i1 = incoming[8], i2 = incoming[9];
    unsigned i3 = incoming[10], i4 = incoming[11], i5 = incoming[12];
    unsigned d0 = duty[7], d1 = duty[8], d2 = duty[9];
    unsigned d3 = duty[10], d4 = duty[11], d5 = duty[12];
    int sync = incoming[13];
    int device_duty = duty[2];

    const char *device_type = dutytype2str(duty[0]);
    int device_rule = duty[15];
    int incoming_duty = incoming[2];
    const char *incoming_type = dutytype2str(incoming[0]);
    int incoming_rule = incoming[15];

    log(3, tag, format, timestamp, tag, source, index,
        i0, i1, i2, i3, i4, i5, d0, d1, d2, d3, d4, d5,
        sync, device_duty, device_type, device_rule,
        incoming_duty, incoming_type, incoming_rule);
}

uint32_t mesh_parse_ps_entire_rule(void *sender, void *rule,
                                  uint32_t child, uint32_t unused)
{
    const uint8_t *incoming = rule;
    uint8_t *duty = esp_mesh_ps_duty;
    uint32_t result = 0;

    (void)unused;
    duty[26] = 0;
    uint32_t duration = load_le32(incoming + 3);

    if (duration == UINT32_MAX) {
        if (incoming[2] != duty[2] ||
            load_le32(duty + 3) != duration ||
            incoming[13] != duty[13] ||
            incoming[15] != duty[15] ||
            compare_bytes(incoming + 7, duty + 7, 6) != 0 ||
            incoming[14] != duty[14])
            result = 1;
        goto done;
    }

    if (duration == UINT32_MAX - 1) {
        if (compare_bytes(incoming + 7, duty + 7, 6) == 0) {
            unsigned flags = duty[16];
            if (((flags & 1) && child != 0) ||
                ((flags & 2) && child == 0))
                goto done;

            if (incoming[2] != duty[2] ||
                load_le32(duty + 3) != UINT32_MAX - 1 ||
                incoming[13] != duty[13] ||
                incoming[15] != duty[15])
                result = 2;
        } else if (sequence_delta(incoming[13], duty[13]) > 0) {
            log_expiry(incoming, duty, child);
            duty[13] = incoming[13];
            if (load_le32(duty + 3) == UINT32_MAX - 1) {
                uintptr_t appie = load_le32(esp_mesh_appie);
                ieee80211_mesh_quick_get((void *)(appie + 2), 15, duty + 7);
            }
        }
        duty[26] = 2;
        goto done;
    }

    int master_is_root = mesh_nwk_duty_master_is_root(incoming + 7);
    unsigned incoming_duty = incoming[2];
    if (master_is_root &&
        (compare_bytes(sender, MESH_BCAST_ADDR, 6) == 0 || child == 0)) {
        if (incoming_duty != duty[2] ||
            load_le32(duty + 3) != duration ||
            incoming[13] != duty[13] ||
            incoming[15] != duty[15] ||
            compare_bytes(incoming + 7, duty + 7, 6) != 0)
            result = 3;
        goto done;
    }

    unsigned current_duty = duty[2];
    if ((incoming[0] & 0x80) ||
        compare_bytes(incoming + 7, duty + 7, 6) == 0) {
        unsigned current_rule = duty[15];
        if (current_rule == 1) {
            result = incoming_duty > current_duty ? 4 : 0;
        } else if (incoming_duty != current_duty ||
                   load_le32(duty + 3) != duration ||
                   incoming[13] != duty[13] ||
                   incoming[15] != current_rule ||
                   compare_bytes(incoming + 7, duty + 7, 6) != 0) {
            result = 5;
        }
    } else {
        uint32_t current_duration = load_le32(duty + 3);
        const uint32_t sign_bit = UINT32_C(0x80000000);

        if (incoming_duty == current_duty) {
            if ((current_duration ^ sign_bit) < (duration ^ sign_bit))
                result = 9;
            else if (incoming[13] != duty[13])
                result = 10;
        } else if (current_duration & sign_bit) {
            result = 6;
        } else if (incoming_duty > current_duty) {
            result = 7;
        } else if (duty[15] != 1 &&
                   sequence_delta(incoming[13], duty[13]) >= 5) {
            result = 8;
        }
    }

done:
    duty[25] = (uint8_t)result;
    return result;
}
