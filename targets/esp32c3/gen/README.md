<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Generated retail data (bring your own SDK)

The reconstructed C refers to about 700 retail `.data`/`.rodata`/`.bss` objects of the pinned
archives. Those bytes are Espressif's, so this repository does not carry them.
`regen-data.py` writes them into `data/` (git-ignored) from your ESP-IDF v6.1.1:

```sh
. $IDF_PATH/export.sh
sdk/fetch-and-verify.sh                # archives must match the pins
targets/esp32c3/gen/regen-data.py      # writes targets/esp32c3/gen/data/ (123 files)
```

`data-manifest.json` lists, per output file, the archive member and the object names and
input sections to transcribe; `tools/gen-data-c.py` does the transcription and
`tools/data_verify.py` grades the linked image against retail.

Check against the development tree's checked-in copies: 97 of 123 files regenerate byte for
byte; the other 26 differ only in object order and in how extern targets are declared
(`extern char x[]` instead of a function prototype, because no linked ELF is passed for
types). The bytes, sections and sizes are the same.
