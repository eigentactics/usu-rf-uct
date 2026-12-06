<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Channel eligibility on the ESP32-C3

Three private entry points in the pinned `ieee80211_regdomain.o` accept a channel in `a0` and return a predicate. Retail `scan_next_channel` and `scan_parse_beacon` pass byte loads to `ieee80211_regdomain_chan_in_range`. The NVS caller similarly loads its configured AP channel with `lbu`. The station checker preserves the incoming channel for the range helper after validating it. The blind packets express these register values as 32-bit unsigned integers and specify the zero-extended byte input domain. [Packet generator](policy.py)

The verifier links two RV32IMC images per symbol. The reference uses the pinned original objects. In the candidate image the original function section is removed and its symbol becomes undefined in the archive member. This preserves relocations from other functions in the same member. The submitted C supplies the symbol in the final image. Each image runs the same original band, validity, country-selection and range-limit helpers. [Differential verifier](verify_policy.py)

| Function | Surviving retail caller exercised |
| --- | --- |
| `ieee80211_regdomain_chan_in_range` | `wifi_check_chan_param` calls the original `ieee80211_regdomain_check_channel`, which calls the replacement on valid channels |
| `ieee80211_regdomain_check_channel` | `wifi_check_chan_param` calls the replacement with a channel and uses its result to validate the requested secondary-channel mode |
| `ieee80211_regdomain_check_ap_channel` | `wifi_nvs_validate_ap_chan` reads the configured channel and calls the replacement. On rejection it requests the AP minimum through `wifi_nvs_set` |

Each direct suite supplies every byte from 0 through 255 under four NVS and station-state profiles. Manual policy uses configured ranges 1–11 and 6–11. Automatic policy covers an unassociated station and a station with an associated peer's country range. The caller suites repeat 13 boundary and representative channels per profile. The station caller also receives four secondary-channel modes. These executions use synthetic state and Unicorn RV32 emulation. The single storage spy intercepts `wifi_nvs_set`, records its three arguments and returns success.

A case compares ordered helper entries, arguments, return values, all 16 KiB of fixture memory and the top-level return. Each execution must preserve callee-saved registers and restore the stack pointer. A zeroed channel or band argument in a third, mutated reference image must be detected. The tests require both edges of every conditional branch in the three target bodies.

Regenerate a packet or replay any accepted source from the repository root. The commands use the cross tools from the sourced IDF environment or the locally installed Espressif toolchain.

```sh
name=ieee80211_regdomain_chan_in_range
python3 -B bench/channel-policy/policy.py "$name" > "local/$name.packet"
uv run --script bench/channel-policy/verify_policy.py "$name" \
    "targets/esp32c3/baseline/main/rate_helpers/$name.c" --receipt "local/$name.verdict.json"
```
