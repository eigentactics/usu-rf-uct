/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef C3_BTDM_PLACEMENT_H
#define C3_BTDM_PLACEMENT_H

/* The controller archives place some shared bodies in different sections. */
#ifdef C3_BTDM_FLASH_ONLY
#define C3_BTDM_SECTION(iram, flash) flash
#else
#define C3_BTDM_SECTION(iram, flash) iram
#endif

#endif
