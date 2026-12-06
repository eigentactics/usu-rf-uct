/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Which controller archive a shared btdm source is built for.
 *
 * Most bodies of libbtdm_app.a (IRAM build) and libbtdm_app_flash.a
 * (CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY) are the same code and share one C file
 * under rate_helpers/. A few differ between the two retail objects; those
 * files select the flash body with BTDM_FLASH_VARIANT. The firmware build
 * takes the option from sdkconfig.h; verify_btdm_flash.py defines it on the
 * command line, the libbtdm_app.a verifier does not.
 */
#ifndef BTDM_VARIANT_H
#define BTDM_VARIANT_H

#if defined(__has_include)
#if __has_include("sdkconfig.h")
#include "sdkconfig.h"
#endif
#endif

#if defined(CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY) && CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY
#define BTDM_FLASH_VARIANT 1
#else
#define BTDM_FLASH_VARIANT 0
#endif

#endif
