/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Wave 59 (libbtdm_app_flash.a) link aliases.
 *
 * This file used to define zero-filled weak arrays (and four return-0
 * stubs for retail .part.0/.isra.0 bodies) under the names candidates gave
 * to compiler-local strings and anchors. In firmware those names resolved
 * only here, so a body that read one got zeros instead of retail data. Every
 * body now names the retail storage itself (a member global, or the
 * w59_<member>_LANCHORn / _LCn export of the member rewrite), and no
 * rewritten member references the stubs. The file stays empty so that a new
 * unresolved name fails the firmware link instead of linking to zeros; it is
 * kept because the flash integration lists it.
 */
typedef int w59_link_aliases_empty_translation_unit;
