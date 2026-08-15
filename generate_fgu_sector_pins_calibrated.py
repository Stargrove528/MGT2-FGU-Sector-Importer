#!/usr/bin/env python3
"""
===============================================================================
FANTASY GROUNDS UNITY - TRAVELLER SECTOR MAP PIN GENERATOR
===============================================================================

ASSUMPTIONS
-------------------------------------------------------------------------------

1) You already have all the Location records in your campaign for the sector you
want to pin the Locations to.

2) You already have an existing full Sector map to pin Locations to. 

PURPOSE
-------------------------------------------------------------------------------
This script automatically creates Fantasy Grounds Unity (FGU) Location shortcut
pins on a standard Traveller sector map.

A standard Traveller sector contains a 32-column by 40-row hex grid. Location
records in the Fantasy Grounds db.xml contain a <hexlocation> value such as:

    <hexlocation type="string">0307</hexlocation>

This identifies the sector hex containing that Location.

Fantasy Grounds, however, stores map shortcut positions as X/Y translation
values inside a transformation matrix, for example:

    <matrix>1,0,0,0,0,1,0,0,0,0,1,0,-993,1203,0,1</matrix>

The script calculates the relationship between Traveller sector hex coordinates
and Fantasy Grounds map coordinates by using four temporary calibration pins.

Once calibrated, the script can automatically place every Location belonging
to the selected sector into its appropriate hex.


WHY CALIBRATION IS REQUIRED
-------------------------------------------------------------------------------
Different sector map images may have different resolutions, dimensions, margins,
or scaling within Fantasy Grounds.

Therefore, FGU X/Y coordinates from one sector map cannot safely be reused on
another sector map.

Instead, each sector map is calibrated independently using four temporary
shortcut pins placed at known Traveller hex locations.

The standard calibration hexes are:

    HEX 0101    Upper-left area of the sector
    HEX 3201    Upper-right area of the sector
    HEX 0140    Lower-left area of the sector
    HEX 3239    Lower-right area of the sector

These four locations span almost the entire sector grid and allow the script to
determine:

    - Horizontal hex-column spacing
    - Vertical hex-row spacing
    - Odd/even column vertical staggering
    - The position of the Traveller grid in FGU map coordinates

The calibration pins should be placed as accurately as possible at the CENTER
of their respective hexes.


===============================================================================
HOW TO USE THIS SCRIPT
===============================================================================

1. BACK UP THE FANTASY GROUNDS CAMPAIGN
-------------------------------------------------------------------------------
Before modifying db.xml, make a backup copy of the Fantasy Grounds campaign.

Fantasy Grounds should be CLOSED when manually replacing db.xml.


2. OPEN THE TARGET SECTOR MAP IN FANTASY GROUNDS
-------------------------------------------------------------------------------
Open the full 32 x 40 Traveller sector map that will receive the Location pins.

This script is intended for FULL SECTOR MAPS, not the individual 8 x 10
subsector maps.


3. CREATE FOUR TEMPORARY CALIBRATION PINS
-------------------------------------------------------------------------------
Create four temporary Location records for placement on the sector map.
    HEX 0101
    HEX 3201
    HEX 0140
    HEX 3239

    The "HEX " prefix is important because it allows the script to distinguish
calibration markers from existing Location shortcut pins.

Place pins for the locations at the CENTER or slightly OFFSET on these hexes:

    0101
    3201
    0140
    3239

4. SAVE THE CAMPAIGN
-------------------------------------------------------------------------------
Exit FGU to save the campaign so Fantasy Grounds writes the calibration pin positions into
db.xml.

It is safest to exit Fantasy Grounds before running the script against db.xml.


5. CONFIGURE THE SCRIPT
-------------------------------------------------------------------------------
Near the beginning of the script are these settings:

    SOURCE_DB = "db.xml"

    TARGET_SECTOR = "Dark Nebula"
    TARGET_MAP = "MAP-Dark Nebula-Sector Map"

    OUTPUT_DB = "db-sector-pins-generated.xml"

Change TARGET_SECTOR and TARGET_MAP for the sector being processed.

TARGET_SECTOR must exactly match the <sector> value stored in the Location
records.

For example:

    <sector type="string">Dark Nebula</sector>

TARGET_MAP must exactly match the Fantasy Grounds image record name for the
full sector map.

For example:

    TARGET_SECTOR = "Dark Nebula"
    TARGET_MAP = "MAP-Dark Nebula-Sector Map"

or:

    TARGET_SECTOR = "Reaver's Deep"
    TARGET_MAP = "MAP-Reavers Deep-Sector Map"


6. PLACE THE SCRIPT BESIDE db.xml
-------------------------------------------------------------------------------
Place this Python script in the Fantasy Grounds campaign directory containing
db.xml.

For example:

    campaign-folder\
        db.xml
        generate_fgu_sector_pins_calibrated.py


7. RUN THE SCRIPT
-------------------------------------------------------------------------------
From PowerShell or a command prompt opened in the campaign directory, run:

    python .\generate_fgu_sector_pins_calibrated.py

The script requires only the standard Python library. No additional Python
packages are required.


8. REVIEW THE CALIBRATION RESULTS
-------------------------------------------------------------------------------
The script will locate the four calibration pins and display their FGU
coordinates.

It will then calculate:

    - Column spacing
    - Row spacing
    - Even-column vertical offset

HEX 3239 is also used as an independent lower-right validation point.

The script will display something similar to:

    Independent lower-right validation using HEX 3239:

      Calculated: X=...
      Actual:     X=...
      Difference: X=..., Y=...

A very small difference indicates that the calibration pins and calculated
Traveller grid agree closely.

If the difference is unexpectedly large, check that all four calibration pins
were placed at the CENTER of the correct hexes.


9. LOCATION PIN GENERATION
-------------------------------------------------------------------------------
The script searches db.xml for Location records whose <sector> value matches
TARGET_SECTOR.

For each Location it reads:

    Location record ID
    Location name
    <hexlocation>

For example:

    <id-00269>
        ...
        <hexlocation type="string">0822</hexlocation>
        <name type="string">Nurnlin</name>
        ...
        <sector type="string">Dark Nebula</sector>
    </id-00269>

The script converts hex 0822 into the corresponding FGU map coordinate and
creates a shortcut layer pointing to:

    location.id-00269

The generated pin is placed at the calculated center of hex 0822.


10. EXISTING LOCATION PINS ARE PRESERVED
-------------------------------------------------------------------------------
If a Location already has a shortcut pin on the target sector map, the script
does NOT create another one.

Existing Location pins are preserved at their current positions.

This means manually adjusted pins can remain exactly where they were placed.


11. OUTPUT FILE
-------------------------------------------------------------------------------
The script DOES NOT overwrite the original db.xml.

Instead, it creates:

    db-sector-pins-generated.xml

This allows the generated result to be inspected before replacing the working
Fantasy Grounds database.


12. TEST THE GENERATED DATABASE
-------------------------------------------------------------------------------
With Fantasy Grounds CLOSED:

    1. Make sure the original db.xml is backed up.

    2. Rename:

           db-sector-pins-generated.xml

       to:

           db.xml

    3. Start Fantasy Grounds.

    4. Open the full sector map.

    5. Inspect generated pins near:

           Upper-left
           Upper-right
           Center
           Lower-left
           Lower-right

The pins should appear inside the correct Traveller hexes.


13. REMOVE THE TEMPORARY CALIBRATION PINS
-------------------------------------------------------------------------------
The four calibration pins are development aids only.

Before the campaign/module is finalized or exported for distribution, remove:

    HEX 0101
    HEX 3201
    HEX 0140
    HEX 3239

The generated Location pins do NOT depend on the calibration pins after they
have been created.

Deleting the calibration pins will therefore have no effect on the generated
Location shortcuts.


===============================================================================
PROCESSING ANOTHER SECTOR
===============================================================================

To process another full Traveller sector map:

    1. As before, place the four calibration Locations on the new sector map.

    2. Center or offset them carefully in their respective hexes.

    3. Save and exit Fantasy Grounds.

    4. Change:

           TARGET_SECTOR
           TARGET_MAP

       in this script.

    6. Run the script.

    6. Test the generated db.xml.

    8. Remove the four temporary calibration pins when finished.


===============================================================================
IMPORTANT NOTES
===============================================================================

* Traveller sector coordinates are assumed to use the standard 32 x 40 sector
  grid.

* The script does NOT use OCR or image recognition.

* The script does NOT need to know the map image's pixel dimensions.

* Each map is calibrated from its own FGU shortcut coordinates, so different
  map resolutions and dimensions are supported.

* Calibration pins should be placed at the CENTER of their hexes.

* Moving all calibration pins by the same amount would shift all generated
  Location pins by approximately the same amount.

* Existing Location shortcut pins are not repositioned.

* Location records without a valid four-digit Traveller <hexlocation> are
  skipped.

* Always, always, always make a backup before replacing Fantasy Grounds db.xml.

* Fantasy Grounds should be closed when manually replacing db.xml.


===============================================================================
SUMMARY
===============================================================================

Typical workflow:

    Place four HEX calibration pins
                |
                v
    Save and exit Fantasy Grounds
                |
                v
    Configure TARGET_SECTOR and TARGET_MAP
                |
                v
    Run this script
                |
                v
    Script reads Location <hexlocation> values
                |
                v
    Script calculates FGU coordinates
                |
                v
    Hundreds of Location pins are generated automatically
                |
                v
    Test generated db.xml in Fantasy Grounds
                |
                v
    Remove temporary HEX calibration pins
                |
                v
    Finalize/export module

===============================================================================
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

SOURCE_DB = "db.xml"

TARGET_SECTOR = "Reaver's Deep"
TARGET_MAP = "MAP-Reavers Deep-Sector Map"

OUTPUT_DB = "db-sector-pins-generated.xml"

REQUIRED_CALIBRATION_HEXES = ("0101", "3201", "0140", "3239")

MIN_COLUMN = 1
MAX_COLUMN = 32
MIN_ROW = 1
MAX_ROW = 40


# ============================================================
# HELPERS
# ============================================================

HEX_RE = re.compile(r"^(\d{2})(\d{2})$")
CALIBRATION_RE = re.compile(r"^\s*HEX\s+(\d{4})\s*$", re.IGNORECASE)


def parse_hex(hex_text):
    if not hex_text:
        return None

    m = HEX_RE.match(hex_text.strip())
    if not m:
        return None

    col = int(m.group(1))
    row = int(m.group(2))

    if not (MIN_COLUMN <= col <= MAX_COLUMN):
        return None
    if not (MIN_ROW <= row <= MAX_ROW):
        return None

    return col, row


def parse_matrix(matrix_text):
    values = [v.strip() for v in matrix_text.split(",")]

    if len(values) != 16:
        raise ValueError(
            f"Expected 16 values in FGU matrix, found {len(values)}."
        )

    return [float(v) for v in values]


def format_number(value):
    return str(int(round(value)))


def make_matrix(x, y):
    return (
        "1,0,0,0,"
        "0,1,0,0,"
        "0,0,1,0,"
        f"{format_number(x)},{format_number(y)},0,1"
    )


def find_sector_map(root):
    image_root = root.find("image")
    if image_root is None:
        raise RuntimeError("Could not find the <image> section in db.xml.")

    for image_record in image_root:
        if image_record.findtext("name") == TARGET_MAP:
            return image_record

    raise RuntimeError(f'Could not find map "{TARGET_MAP}".')


def get_layers(map_record):
    layers = map_record.find("image/layers")

    if layers is None:
        raise RuntimeError(
            f'Could not find image layers for map "{TARGET_MAP}".'
        )

    return layers


def build_location_index(root):
    location_root = root.find("location")

    if location_root is None:
        raise RuntimeError("Could not find the <location> section in db.xml.")

    by_record = {}
    sector_locations = []

    for record in location_root:
        data = {
            "tag": record.tag,
            "record": f"location.{record.tag}",
            "name": record.findtext("name") or record.tag,
            "hex": (record.findtext("hexlocation") or "").strip(),
            "sector": (record.findtext("sector") or "").strip(),
        }

        by_record[data["record"]] = data

        if data["sector"] == TARGET_SECTOR:
            sector_locations.append(data)

    return by_record, sector_locations


def find_calibration_pins(layers):
    found = {}

    for layer in layers.findall("layer"):
        name = layer.findtext("name") or ""
        match = CALIBRATION_RE.match(name)

        if not match:
            continue

        hex_number = match.group(1)
        parsed = parse_hex(hex_number)

        if parsed is None:
            print(
                f'WARNING: Calibration layer "{name}" contains an '
                "invalid sector hex and will be ignored."
            )
            continue

        matrix_text = layer.findtext("matrix")
        if not matrix_text:
            print(
                f'WARNING: Calibration layer "{name}" has no matrix '
                "and will be ignored."
            )
            continue

        matrix = parse_matrix(matrix_text)
        col, row = parsed

        found[hex_number] = {
            "name": name,
            "hex": hex_number,
            "col": col,
            "row": row,
            "x": matrix[12],
            "y": matrix[13],
        }

    return found


def existing_location_records(layers):
    records = set()

    for layer in layers.findall("layer"):
        if layer.findtext("type") != "shortcut":
            continue

        record_ref = layer.findtext("shortcut/record")
        if record_ref and record_ref.startswith("location."):
            records.add(record_ref)

    return records


# ============================================================
# CALIBRATION
# ============================================================

def calculate_grid(cal):
    """
    Derive a standard Traveller staggered grid from four authoritative pins.

    X:
      0101 and 3201 determine horizontal spacing.

    Y:
      0101 and 0140 determine vertical row spacing for the same odd column.

    Parity:
      3201 (even column) versus the row-1 position predicted from 0101
      determines the even-column vertical stagger.

    3239 is used as an independent lower-right validation point rather than
    being allowed to distort the grid.
    """

    ul = cal["0101"]
    ur = cal["3201"]
    ll = cal["0140"]
    lr = cal["3239"]

    # Horizontal distance from column 1 to column 32 = 31 intervals.
    x_spacing = (ur["x"] - ul["x"]) / (32 - 1)

    # Vertical distance from row 1 to row 40 = 39 intervals.
    y_spacing = (ll["y"] - ul["y"]) / (40 - 1)

    # Odd columns use the 0101/0140 baseline.
    # Determine where row 1 of column 32 would be if there were no stagger.
    # Difference from the actual 3201 Y is the even-column offset.
    even_column_offset = ur["y"] - ul["y"]

    # Anchor at HEX 0101.
    x_0101 = ul["x"]
    y_0101 = ul["y"]

    return {
        "x_0101": x_0101,
        "y_0101": y_0101,
        "x_spacing": x_spacing,
        "y_spacing": y_spacing,
        "even_column_offset": even_column_offset,
        "lower_right_actual_x": lr["x"],
        "lower_right_actual_y": lr["y"],
    }


def coordinate_for_hex(grid, col, row):
    x = grid["x_0101"] + ((col - 1) * grid["x_spacing"])

    # 0101 is an odd-column anchor.
    y = grid["y_0101"] + ((row - 1) * grid["y_spacing"])

    if col % 2 == 0:
        y += grid["even_column_offset"]

    return x, y


def report_validation(grid):
    # HEX 3239 is even column, row 39.
    predicted_x, predicted_y = coordinate_for_hex(grid, 32, 39)

    actual_x = grid["lower_right_actual_x"]
    actual_y = grid["lower_right_actual_y"]

    dx = actual_x - predicted_x
    dy = actual_y - predicted_y

    print()
    print("Independent lower-right validation using HEX 3239:")
    print(
        f"  Calculated: X={predicted_x:.3f}, "
        f"Y={predicted_y:.3f}"
    )
    print(
        f"  Actual:     X={actual_x:.3f}, "
        f"Y={actual_y:.3f}"
    )
    print(
        f"  Difference: X={dx:+.3f}, "
        f"Y={dy:+.3f}"
    )

    return dx, dy


# ============================================================
# XML GENERATION
# ============================================================

def add_shortcut_layer(layers, name, record_ref, x, y):
    layer = ET.SubElement(layers, "layer")

    ET.SubElement(layer, "name").text = name
    ET.SubElement(layer, "id").text = "0"
    ET.SubElement(layer, "parentid").text = "-1"
    ET.SubElement(layer, "type").text = "shortcut"

    shortcut = ET.SubElement(layer, "shortcut")
    ET.SubElement(shortcut, "class").text = "location"
    ET.SubElement(shortcut, "record").text = record_ref

    ET.SubElement(layer, "matrix").text = make_matrix(x, y)


def normalize_layer_ids_and_parentids(layers):
    """
    Normalize the image-layer sequence after adding shortcuts.

    Existing FGU campaign maps supplied for this project use sequential
    layer IDs and negative parent IDs across the layer collection.
    """
    all_layers = list(layers.findall("layer"))
    total = len(all_layers)

    for index, layer in enumerate(all_layers):
        id_node = layer.find("id")
        if id_node is None:
            id_node = ET.SubElement(layer, "id")
        id_node.text = str(index)

        parent_node = layer.find("parentid")
        if parent_node is None:
            parent_node = ET.SubElement(layer, "parentid")
        parent_node.text = str(-(total - index))


# ============================================================
# MAIN
# ============================================================

def main():
    source = Path(SOURCE_DB)
    output = Path(OUTPUT_DB)

    if not source.exists():
        print(f'ERROR: "{SOURCE_DB}" was not found in:')
        print(f"       {Path.cwd()}")
        return 1

    print(f"Reading: {source}")

    tree = ET.parse(source)
    root = tree.getroot()

    map_record = find_sector_map(root)
    layers = get_layers(map_record)

    location_index, sector_locations = build_location_index(root)
    calibration = find_calibration_pins(layers)

    print()
    print(f'Sector: "{TARGET_SECTOR}"')
    print(f'Map:    "{TARGET_MAP}"')
    print()
    print("Calibration pins found:")

    for hex_number in REQUIRED_CALIBRATION_HEXES:
        pin = calibration.get(hex_number)

        if pin:
            print(
                f'  HEX {hex_number}: '
                f'X={pin["x"]:.3f}, Y={pin["y"]:.3f}'
            )
        else:
            print(f"  HEX {hex_number}: MISSING")

    missing = [
        h for h in REQUIRED_CALIBRATION_HEXES
        if h not in calibration
    ]

    if missing:
        print()
        print("ERROR: Required calibration pins are missing.")
        print()
        print("Place shortcut pins at the CENTER of these hexes:")
        for h in missing:
            print(f"  HEX {h}")
        print()
        print("The layer names must be exactly 'HEX ####'.")
        return 1

    grid = calculate_grid(calibration)

    print()
    print("Calculated sector grid:")
    print(f'  HEX 0101 X:          {grid["x_0101"]:.6f}')
    print(f'  HEX 0101 Y:          {grid["y_0101"]:.6f}')
    print(f'  Column spacing:      {grid["x_spacing"]:.6f}')
    print(f'  Row spacing:         {grid["y_spacing"]:.6f}')
    print(
        f'  Even-column Y shift: '
        f'{grid["even_column_offset"]:.6f}'
    )

    dx, dy = report_validation(grid)

    print()
    if abs(dx) <= 10 and abs(dy) <= 10:
        print(
            "Calibration check: GOOD. HEX 3239 is within 10 FGU "
            "units of the calculated grid."
        )
    else:
        print(
            "Calibration check: WARNING. HEX 3239 differs by more "
            "than 10 FGU units from the calculated grid."
        )
        print(
            "This usually means one or more calibration pins are not "
            "quite centered. The file will still be generated so you "
            "can test it."
        )

    existing_records = existing_location_records(layers)

    print()
    print(f"Locations in sector:    {len(sector_locations)}")
    print(f"Already pinned records: {len(existing_records)}")

    sector_locations.sort(key=lambda item: item["hex"])

    added = 0
    skipped_bad_hex = 0

    for loc in sector_locations:
        if loc["record"] in existing_records:
            continue

        parsed = parse_hex(loc["hex"])
        if parsed is None:
            skipped_bad_hex += 1
            print(
                f'WARNING: Skipping "{loc["name"]}" because '
                f'hexlocation "{loc["hex"]}" is invalid.'
            )
            continue

        col, row = parsed
        x, y = coordinate_for_hex(grid, col, row)

        add_shortcut_layer(
            layers,
            loc["name"],
            loc["record"],
            x,
            y,
        )

        added += 1

    normalize_layer_ids_and_parentids(layers)

    try:
        ET.indent(tree, space="\t")
    except AttributeError:
        pass

    tree.write(
        output,
        encoding="utf-8",
        xml_declaration=True,
        short_empty_elements=True,
    )

    print()
    print("Generation complete.")
    print(f"  New Location pins:     {added}")
    print(f"  Invalid hexes skipped: {skipped_bad_hex}")
    print(f"  Output:                 {output.resolve()}")
    print()
    print("The original db.xml was NOT modified.")
    print()
    print("TEST PROCEDURE")
    print("--------------")
    print("1. Close Fantasy Grounds.")
    print("2. Back up the campaign directory.")
    print(f'3. Rename "{OUTPUT_DB}" to "db.xml".')
    print("4. Open the sector map.")
    print("5. Check pins near all four corners and the center.")
    print()
    print(
        "The four HEX #### calibration pins are preserved in the "
        "generated XML."
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
