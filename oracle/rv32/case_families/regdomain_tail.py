# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Cases for the final known-reached ieee80211_regdomain.o bodies."""
from itertools import product
from struct import pack

import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    slots = arena + 0x870
    # valid, min, max, AP min, AP max, chan-in-range return.  Deliberately
    # include non-boolean values because check_ap_channel returns validity.
    def fixture(valid=2, minimum=6, maximum=14, ap_min=6, ap_max=11, in_range=1):
        return [(slots, pack("<IIIIII", valid, minimum, maximum,
                             ap_min, ap_max, in_range))]

    channels = (0, 1, 5, 6, 11, 12, 14, 15, 255, 256, 0xffffffff)
    if name == "ieee80211_regdomain_chan_in_range":
        for channel, minimum, maximum in product(channels, (0, 1, 6, 14),
                                                 (0, 11, 14, 255)):
            yield case((channel,), fixture(minimum=minimum, maximum=maximum))
    elif name == "ieee80211_regdomain_check_channel":
        for channel, valid, in_range in product(channels, (0, 1, 2, 0xffffffff),
                                                (0, 1, 2, 0xffffffff)):
            yield case((channel,), fixture(valid=valid, in_range=in_range))
    else:
        for channel, valid, ap_min, ap_max in product(
                channels, (0, 1, 2, 0xffffffff), (0, 1, 6, 14),
                (0, 11, 14, 255)):
            yield case((channel,), fixture(valid=valid, ap_min=ap_min, ap_max=ap_max))
    return
