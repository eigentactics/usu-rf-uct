/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t MESH_ZERO_ADDR[6];

extern const char *mesh_ie_type2str(unsigned);
extern int mesh_printf(const char *, ...);

/* Keep these as external calls rather than compiler builtins. */
extern void *scan_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int scan_memcmp(const void *, const void *, size_t) __asm__("memcmp");

static unsigned load_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

#define MAC_FORMAT "%02x:%02x:%02x:%02x:%02x:%02x"
#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

uint32_t scan_result_print(uint32_t, uint32_t);

/*
 * The retail entry also consumes a2 on the non-null path. Bind the
 * three-register implementation to the public symbol so it reads a2
 * directly from its caller.
 */
uint32_t scan_result_print_entry(uint32_t mode, uint32_t record_addr,
                                 uint32_t index) __asm__("scan_result_print");

uint32_t scan_result_print_entry(uint32_t mode, uint32_t record_addr,
                                 uint32_t index)
{
    static const char function_name[] = "scan_result_print";
    static const char tag[] = "mesh";
    const uint8_t *record = (const uint8_t *)(uintptr_t)record_addr;
    const uint8_t *ie = record
        ? (const uint8_t *)(uintptr_t)load_le32(record + 92)
        : NULL;

    if (ie == NULL) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                typedef void (*log_fn)(unsigned, const char *,
                                       const char *, ...);
                typedef uint32_t (*timestamp_fn)(void);
                log_fn log_write = (log_fn)osi[83];
                uint32_t timestamp = ((timestamp_fn)osi[85])();

                log_write(3, tag, "I (%d) %s: %s %u null args\n",
                          (int)timestamp, tag, "mesh_parent.c",
                          record ? 0x1700u : 0x16ffu);
            }
        }
        return 0x4008u;
    }

    unsigned type = ie[7];
    uint8_t address[6] = {0};

    if (type == 0)
        scan_memcpy(address, ie + 31, sizeof address);
    else if (ie[30] & 2)
        scan_memcpy(address, ie + 38, sizeof address);

    const char *type_name = mesh_ie_type2str(type);

    mesh_printf("[%s%d]%s[%s, layer(cap:%d/%d), chain(cap:%d/%d), "
                "assoc(cap:%d/%d), rssi:%d, scan_num:%d%s\n",
                mode ? "V" : "S", (int)index, (const char *)(record + 6),
                type_name, (int)ie[14], (int)ie[15],
                (int)load_le16(record + 100), (int)load_le16(record + 102),
                (int)ie[16], (int)ie[17], (int)(int8_t)record[44],
                (int)load_le16(ie + 26), (ie[30] & 8) ? "[FREE]" : "");

    if (ie[30] & 1)
        mesh_printf("%s,%d child[" MAC_FORMAT "]\n",
                    function_name, 0x172d, MAC_ARGS(ie + 51));

    if (mode != 0 && !(ie[30] & 2))
        return 0;

    unsigned ttl = ie[45];
    if (ttl == 128) {
        if (scan_memcmp(address, MESH_ZERO_ADDR, sizeof address) == 0)
            return 0;
        if (scan_memcmp(record, address, sizeof address) == 0)
            return 0;

        mesh_printf("%s,%d ttl error, rc[" MAC_FORMAT
                    "] not itself, bssid[" MAC_FORMAT "]\n",
                    function_name, 0x1737, MAC_ARGS(address), MAC_ARGS(record));
    } else if (ttl > 128) {
        mesh_printf("%s,%d ttl error[%d], vote[" MAC_FORMAT
                    "], bssid[" MAC_FORMAT "]\n",
                    function_name, 0x1739, (int)ttl,
                    MAC_ARGS(address), MAC_ARGS(record));
    }

    return 0;
}
