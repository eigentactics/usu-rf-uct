#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ESP32-C3 offsets, names and argument counts of `wifi_osi_funcs_t`, read from ESP-IDF's
components/esp_wifi/include/esp_private/wifi_os_adapter.h. The C3 build's conditionals are
evaluated: blocks for ESP32/ESP32-S2, C6/C5/C61/S31, S31 and HE support are left out, and the
`!CONFIG_IDF_TARGET_ESP32` block is kept (C3 has no HE: SOC_WIFI_HE_SUPPORT is unset).
Cross-check: offset 372 must be `_wifi_zalloc` and 176 `_free` (they match the retail
g_wifi_osi_funcs table of a C3 build).

  python3 osi_arity.py IDF_PATH > osi_arity.json     {offset: [name, nargs, variadic]}

pt-stack: `--coex` reads `coex_adapter_funcs_t` from components/esp_coex/include/private/esp_coexist_adapter.h
the same way (the ESP32-only and ESP32-C2-only blocks are left out). Cross-check: offset 36 must be
`_malloc_internal` and 40 `_free`.

  python3 osi_arity.py IDF_PATH --coex > coa_arity.json"""
import json, re, sys

def main():
    coex = '--coex' in sys.argv[2:]
    if coex:
        h = open(sys.argv[1] + '/components/esp_coex/include/private/esp_coexist_adapter.h').read()
        end = h.index('} coex_adapter_funcs_t'); body = h[h.rindex('typedef struct', 0, end):end]
    else:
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
        # pt-stack fix: the slot is the first `(* name)`; its parameter list is the balanced group after it (a callback
        # parameter such as `int (* cb)(int)` has its own parentheses, which a greedy match took for the slot)
        m = re.match(r'[^(]*\(\s*\*\s*(\w+)\s*\)\s*\(', s)
        if not m: continue
        depth, i, parts, cur = 1, m.end(), [], ''
        while i < len(s) and depth:
            c = s[i]; i += 1
            if c == '(': depth += 1
            elif c == ')':
                depth -= 1
                if not depth: break
            if c == ',' and depth == 1: parts.append(cur); cur = ''
            else: cur += c
        parts.append(cur)
        params = ','.join(parts).strip()
        variadic = any(p.strip() == '...' for p in parts)
        n = 0 if params in ('void', '') else len([p for p in parts if p.strip() != '...'])
        out[off] = [m[1], n, variadic]; off += 4
    if coex: assert out[36][0] == '_malloc_internal' and out[40][0] == '_free', (out.get(36), out.get(40))
    else: assert out[372][0] == '_wifi_zalloc' and out[176][0] == '_free', (out.get(372), out.get(176))
    json.dump({str(k): v for k, v in sorted(out.items())}, sys.stdout, indent=1)

if __name__ == '__main__':
    main()
