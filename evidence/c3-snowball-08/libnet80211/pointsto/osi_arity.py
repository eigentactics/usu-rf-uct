#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ESP32-C3 offsets, names and argument counts of `wifi_osi_funcs_t`, read from ESP-IDF's
components/esp_wifi/include/esp_private/wifi_os_adapter.h. The C3 build's conditionals are
evaluated: blocks for ESP32/ESP32-S2, C6/C5/C61/S31, S31 and HE support are left out, and the
`!CONFIG_IDF_TARGET_ESP32` block is kept (C3 has no HE: SOC_WIFI_HE_SUPPORT is unset).
Cross-check: offset 372 must be `_wifi_zalloc` and 176 `_free` (they match the retail
g_wifi_osi_funcs table of a C3 build).

  python3 osi_arity.py IDF_PATH > osi_arity.json     {offset: [name, nargs, variadic]}"""
import json, re, sys

def main():
    h = open(sys.argv[1] + '/components/esp_wifi/include/esp_private/wifi_os_adapter.h').read()
    body = h[h.index('typedef struct wifi_osi_funcs_t'):h.index('} wifi_osi_funcs_t')]
    keep = [True]; out = {}; off = 0
    for l in body.split('\n')[1:]:
        s = l.strip()
        if s.startswith('#if'):
            if '!CONFIG_IDF_TARGET_ESP32 ' in s + ' ' and '&&' in s: keep.append(True)
            elif 'CONFIG_IDF_TARGET_ESP32C3' in s: keep.append(True)
            else: keep.append(False)
            continue
        if s.startswith('#endif'): keep.pop(); continue
        if s.startswith('#else'): keep[-1] = not keep[-1]; continue
        if not all(keep) or not s or s.startswith('//') or s.startswith('/*') or s.startswith('*'): continue
        if s.startswith('int32_t _version'):
            out[off] = ['_version', 0, False]; off += 4; continue
        m = re.match(r'.*\(\s*\*\s*(\w+)\s*\)\s*\((.*)\)\s*;', s)
        if not m: continue
        params = m[2].strip()
        variadic = '...' in params
        n = 0 if params in ('void', '') else len([p for p in params.split(',') if p.strip() != '...'])
        out[off] = [m[1], n, variadic]; off += 4
    assert out[372][0] == '_wifi_zalloc' and out[176][0] == '_free', (out.get(372), out.get(176))
    json.dump({str(k): v for k, v in sorted(out.items())}, sys.stdout, indent=1)

if __name__ == '__main__':
    main()
