/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdarg.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint32_t g_log_level;

typedef void (*log_write_fn)(uint32_t, const char *, const char *, ...);
typedef void (*log_writev_fn)(uint32_t, const char *, const char *, va_list);
typedef uint32_t (*log_timestamp_fn)(void);

enum {
    LOG_WRITE = 332 / 4,
    LOG_WRITEV = 336 / 4,
    LOG_TIMESTAMP = 340 / 4
};

void wifi_log(uint32_t unused0, uint32_t unused1, uint32_t level,
              const char *format, ...)
{
    static const char tag[] = "wifi";
    static const unsigned char letters[8] = "NEWIDV";
    void **osi = g_osi_funcs_p;
    va_list args;

    (void)unused0;
    (void)unused1;

    if (osi == 0 || osi[LOG_WRITEV] == 0 || g_log_level < level)
        return;

    int letter = letters[level];
    log_write_fn write_prefix = (log_write_fn)osi[LOG_WRITE];
    log_timestamp_fn timestamp = (log_timestamp_fn)osi[LOG_TIMESTAMP];
    uint32_t now = timestamp();

    write_prefix(level, tag, "%c (%d) %s:", letter, (int)now, tag, "");

    va_start(args, format);
    ((log_writev_fn)g_osi_funcs_p[LOG_WRITEV])(level, tag, format, args);
    va_end(args);

    ((log_write_fn)g_osi_funcs_p[LOG_WRITE])(level, tag, "%s", "\n");
}
