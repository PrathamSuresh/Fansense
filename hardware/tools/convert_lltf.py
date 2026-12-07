"""Export ESP32-S3 HT20 LLTF packets as 52 real/imaginary subcarrier pairs.

The native buffer order is 0..31,-32..-1. Keep +1..+26,-26..-1, excluding
DC and guard bins. Preserve source recordings; write conversions separately.
This establishes the model's shape contract, not cross-domain accuracy.
"""

import argparse
import ast
import csv
import json
import math
from pathlib import Path

LLTF_ACTIVE_INDICES = tuple(range(1, 27)) + tuple(range(38, 64))
MAPPING = "esp32s3_ht20_lltf_positive_then_negative_real_imag_v1"
SOURCE = "https://docs.espressif.com/projects/esp-idf/en/v5.5.6/esp32s3/api-guides/wifi.html#wi-fi-channel-state-information"


def convert_packet(row):
    if int(row.get("len", 0)) != 128:
        raise ValueError("Conversion requires the validated 128-value LLTF-only firmware")
    if int(row.get("bandwidth", row.get("cwb", -1))) != 0:
        raise ValueError("Conversion supports 20 MHz packets only")
    if int(row.get("first_word", row.get("first_word_invalid", 0))) != 0:
        raise ValueError("Invalid first word affects a selected subcarrier; retain raw data for review")
    values = ast.literal_eval(row["data"]) if isinstance(row["data"], str) else row["data"]
    if (not isinstance(values, list) or len(values) != 128
            or any(type(x) not in (int, float) or not math.isfinite(x) for x in values)):
        raise ValueError("Expected 128 finite numerical CSI values")
    # ESP buffer pairs are imaginary,real; FanSense decoder expects real,imaginary.
    selected = [value for index in LLTF_ACTIVE_INDICES
                for value in (values[2 * index + 1], values[2 * index])]
    return {**row, "native_len": row["len"], "len": 104, "data": json.dumps(selected, separators=(",", ":"))}


def convert_file(source, output):
    source, output = Path(source), Path(output)
    if source.resolve() == output.resolve():
        raise ValueError("Keep the native recording; select a separate output path")
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = [convert_packet(row) for row in csv.DictReader(stream)]
    if not rows:
        raise ValueError("No packets to convert")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with output.with_suffix(".mapping.json").open("x", encoding="utf-8") as stream:
        json.dump({"source_csv": str(source.resolve()), "mapping": MAPPING,
                   "raw_pair_indices": LLTF_ACTIVE_INDICES, "input_pair_order": "imaginary,real",
                   "output_pair_order": "real,imaginary", "subcarriers": 52,
                   "reference": SOURCE, "wifall_exact_physical_order_verified": False,
                   "note": "Documented buffer mapping; WiFall does not publish its acquisition-side index map. Validate transfer on labelled pilot data."}, stream, indent=2)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(convert_file(args.source, args.output))


if __name__ == "__main__":
    main()
