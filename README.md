# Fantasy Grounds Traveller Location Importer

Python utilities for importing complete **TravellerMap sectors** into a
Fantasy Grounds `db.xml` file for the **Mongoose Traveller 2E** ruleset
and automatically placing those imported Locations as shortcut pins on
full Traveller sector maps.

These tools were created to avoid two particularly time-consuming tasks
when converting published Traveller material into Fantasy Grounds:

1.  Manually creating hundreds of Traveller World/Location records.
2.  Manually placing hundreds of Location shortcut pins on sector maps.

The Location importer downloads world data, sector metadata, and
allegiance definitions from TravellerMap and converts that information
into Fantasy Grounds Location records.

The Sector Map Pin Generator uses the imported Location records and
their Traveller hex coordinates to automatically place shortcut pins on
a standard 32 x 40 Traveller sector map.

## Utilities

### Traveller Location Importer

`import_traveller_locations_v1_0_0.py`

Imports complete TravellerMap sectors into Fantasy Grounds Location
records.

### Traveller Sector Map Pin Generator

`generate_fgu_sector_pins_calibrated.py`

Automatically creates Fantasy Grounds Location shortcut pins on a full
Traveller sector map using four temporary calibration pins.

The pin generator does not use OCR or image recognition and does not
depend on a particular map image resolution.

------------------------------------------------------------------------

# Traveller Location Importer

## Features

-   Imports one or more complete TravellerMap sectors in a single run.
-   Downloads world data directly from TravellerMap.
-   Resolves the proper sector and subsector names from TravellerMap
    metadata.
-   Resolves TravellerMap allegiance codes into readable
    allegiance/domain information.
-   Converts each Traveller UWP into the individual Fantasy Grounds
    world fields.
-   Imports bases, trade codes, travel zones, stellar data, and Ix/Ex/Cx
    information.
-   Creates formatted GM Notes from TravellerMap Importance, Economic,
    and Cultural data.
-   Detects existing worlds by **Sector + Hex** and skips duplicates.
-   Generates a CSV report of the records prepared for import.
-   Defaults to **DRY-RUN** mode.
-   Can generate a separate `db-preview.xml` for testing.
-   Can write a separate imported database or, when explicitly
    requested, back up and replace the original `db.xml`.

## Important Requirement

> **The target `db.xml` must contain at least one populated Location
> record before running the importer.**

The script uses an existing Location record as an XML template. If the
`<location>` section is empty, there is no record to clone and the
import will fail.

If necessary, create one World/Location record manually in Fantasy
Grounds before running the script.

## Requirements

-   Python 3
-   Internet access to TravellerMap for the initial download
-   A Fantasy Grounds `db.xml` using the Mongoose Traveller 2E ruleset
-   At least one existing populated Location record in the database

The scripts use only Python standard-library modules; no additional
Python packages are required.

## Basic Usage

The Location importer requires at least one `--sector` argument.

For example:

``` powershell
python .\import_traveller_locations_v1_0_0.py --sector "Reaver's Deep"
```

Multiple sectors can be imported by repeating `--sector`:

``` powershell
python .\import_traveller_locations_v1_0_0.py `
    --sector "Reaver's Deep" `
    --sector "Dark Nebula"
```

Sector names containing spaces or apostrophes should be enclosed in
double quotes.

## Recommended Import Workflow

### 1. Run a dry run first

Dry-run is the default:

``` powershell
python .\import_traveller_locations_v1_0_0.py `
    --sector "Reaver's Deep" `
    --sector "Dark Nebula" `
    --verbose
```

This downloads and processes the TravellerMap data and builds the
Fantasy Grounds records in memory, but **does not modify `db.xml`**.

The run produces:

-   `import-traveller-locations.log`
-   `traveller-location-import-report.csv`

Review the log for errors, skipped records, and duplicates.

### 2. Generate a preview database

After a successful dry run:

``` powershell
python .\import_traveller_locations_v1_0_0.py `
    --sector "Reaver's Deep" `
    --sector "Dark Nebula" `
    --preview
```

This creates:

``` text
db-preview.xml
```

The original `db.xml` remains untouched.

A safe way to test is to back up the original Fantasy Grounds database
and temporarily use the preview file as `db.xml`.

### 3. Write a separate imported database

To create a finished imported database without replacing the original:

``` powershell
python .\import_traveller_locations_v1_0_0.py `
    --sector "Reaver's Deep" `
    --sector "Dark Nebula" `
    --apply
```

By default this writes:

``` text
db-imported.xml
```

### 4. Optional in-place update

The script can replace the original database:

``` powershell
python .\import_traveller_locations_v1_0_0.py `
    --sector "Reaver's Deep" `
    --sector "Dark Nebula" `
    --apply `
    --in-place
```

When `--in-place` is used, the script first creates a timestamped backup
of the original `db.xml`.

Even with this safeguard, making your own backup before modifying a
Fantasy Grounds database is strongly recommended.

## Importer Command-Line Options

  -----------------------------------------------------------------------------
  Option                              Description
  ----------------------------------- -----------------------------------------
  `--sector NAME`                     TravellerMap sector to import. Required.
                                      Repeat for multiple sectors.

  `--db PATH`                         Input Fantasy Grounds database. Default:
                                      `db.xml`.

  `--preview`                         During dry-run, write a preview XML
                                      database.

  `--preview-path PATH`               Preview filename. Default:
                                      `db-preview.xml`.

  `--apply`                           Write imported XML instead of performing
                                      only a dry run.

  `--output PATH`                     Output used with `--apply`. Default:
                                      `db-imported.xml`.

  `--in-place`                        With `--apply`, back up and replace the
                                      input `db.xml`.

  `--report PATH`                     CSV import-report filename. Default:
                                      `traveller-location-import-report.csv`.

  `--log PATH`                        Log filename. Default:
                                      `import-traveller-locations.log`.

  `--verbose`                         Display detailed processing information.
  -----------------------------------------------------------------------------

## TravellerMap Data Used

For each requested sector, the importer retrieves:

-   Sector world data
-   Sector metadata
-   Global allegiance definitions

The sector data supplies information such as:

-   World name
-   Hex
-   UWP
-   Bases
-   Remarks/trade codes
-   Travel zone
-   Allegiance code
-   Stellar data
-   Importance (`Ix`)
-   Economic extension (`Ex`)
-   Cultural extension (`Cx`)

Sector metadata is used to resolve the A-P subsector identifiers into
their proper names.

Allegiance definitions are used to convert TravellerMap allegiance codes
into readable Fantasy Grounds Allegiance and Domain values.

## Fantasy Grounds Fields

The importer populates the individual Fantasy Grounds world fields from
the TravellerMap UWP and associated sector data.

The Fantasy Grounds `<uwp>` field itself is deliberately created empty.
The Mongoose Traveller 2E ruleset derives that value from the individual
world fields when the Location record is opened or updated.

Other ruleset-derived text fields are handled similarly.

## Duplicate Handling

Existing Location records are identified using:

``` text
Sector + Hex
```

If the target database already contains the requested world, the
importer skips it rather than creating a duplicate.

Skipped duplicates are recorded in the log.

## Non-Standard TravellerMap Records

TravellerMap occasionally contains objects that are not normal Traveller
worlds and therefore do not contain a valid UWP.

For example, a sector may contain an astronomical object with a profile
such as:

``` text
???????-?
```

The importer requires a valid Traveller UWP to build the corresponding
Fantasy Grounds world fields, so such records are not imported and will
appear in the log.

Review these cases against the source material before deciding whether a
Location needs to be created manually.

## Importer Files Created

Depending on the options used, the importer may create:

``` text
import-traveller-locations.log
traveller-location-import-report.csv
db-preview.xml
db-imported.xml
```

When `--apply --in-place` is used, it also creates a timestamped backup
of the original database.

------------------------------------------------------------------------

# Traveller Sector Map Pin Generator

After Location records have been imported, the Sector Map Pin Generator
can automatically create shortcut pins for those Locations on a full
Traveller sector map.

This can eliminate the need to manually drag hundreds of Location
records onto a sector map.

## How It Works

A standard Traveller sector uses a **32 x 40 hex grid**.

Fantasy Grounds Location records contain a `<hexlocation>` value such
as:

``` xml
<hexlocation type="string">0307</hexlocation>
```

Fantasy Grounds map shortcuts, however, are positioned using X/Y
translation values inside a transformation matrix:

``` xml
<matrix>1,0,0,0,0,1,0,0,0,0,1,0,-993,1203,0,1</matrix>
```

The pin generator uses four temporary calibration pins to determine the
relationship between the standard Traveller hex grid and the Fantasy
Grounds coordinate system used by a particular sector map.

It then converts every Location's `<hexlocation>` into an appropriate
FGU map coordinate.

## Map Resolution

The sector map does **not** need to use a particular image resolution.

Different maps may have different:

-   Pixel dimensions
-   Margins
-   Scaling
-   Placement within the FGU image coordinate system

Each sector map is independently calibrated using four temporary
shortcut pins.

The script therefore does not need to know the map's pixel dimensions
and does not use OCR or image recognition.

## Calibration Pins

Before running the pin generator, create four temporary shortcut pins on
the full sector map.

Place them at the center of these hexes and name them exactly:

``` text
HEX 0101
HEX 3201
HEX 0140
HEX 3239
```

These calibration locations span almost the entire Traveller sector and
allow the script to calculate:

-   Horizontal column spacing
-   Vertical row spacing
-   Odd/even column vertical staggering
-   The position of the Traveller grid in FGU coordinates

The calibration pins may link to any convenient Fantasy Grounds record.
The linked record is irrelevant. The script uses only the calibration
pin's name and FGU matrix coordinates.

**Place the calibration pins as accurately as possible at the center of
their respective hexes.**

## Configure the Pin Generator

The configuration section near the beginning of
`generate_fgu_sector_pins_calibrated.py` contains:

``` python
SOURCE_DB = "db.xml"

TARGET_SECTOR = "Dark Nebula"
TARGET_MAP = "MAP-Dark Nebula-Sector Map"

OUTPUT_DB = "db-sector-pins-generated.xml"
```

Change `TARGET_SECTOR` and `TARGET_MAP` to match the sector being
processed.

For example:

``` python
TARGET_SECTOR = "Reaver's Deep"
TARGET_MAP = "MAP-Reavers Deep-Sector Map"
```

`TARGET_SECTOR` must exactly match the `<sector>` value stored in the
Fantasy Grounds Location records.

`TARGET_MAP` must exactly match the Fantasy Grounds image record name
for the full sector map.

## Pin Generator Workflow

### 1. Place the calibration pins

Open the full sector map in Fantasy Grounds and create:

``` text
HEX 0101
HEX 3201
HEX 0140
HEX 3239
```

Center each pin carefully in the corresponding hex.

### 2. Save and exit Fantasy Grounds

Fantasy Grounds must write the calibration shortcut positions into
`db.xml`.

Exit Fantasy Grounds before processing or replacing the database.

### 3. Configure the sector

Set the appropriate values for:

``` python
TARGET_SECTOR
TARGET_MAP
```

### 4. Run the pin generator

Place the script in the campaign directory beside `db.xml` and run:

``` powershell
python .\generate_fgu_sector_pins_calibrated.py
```

### 5. Review the calibration

The script reports the coordinates of all four calibration pins and the
calculated sector-grid geometry.

`HEX 3239` is also used as an independent lower-right validation point.

The output includes a comparison similar to:

``` text
Independent lower-right validation using HEX 3239:

  Calculated: X=...
  Y=...

  Actual:     X=...
  Y=...

  Difference: X=..., Y=...
```

A small difference indicates that the calculated grid agrees closely
with the calibration pins.

If the difference is unexpectedly large, verify that all four
calibration pins are centered in the correct hexes.

### 6. Generated Location pins

For every Location belonging to `TARGET_SECTOR`, the script reads:

``` text
Location record ID
Location name
hexlocation
sector
```

The Traveller hex is converted into an FGU map coordinate and a Location
shortcut layer is created at that position.

For example:

``` text
Location: Nurnlin
Hex:      0822
Record:   location.id-00269
```

results in a shortcut pointing to the existing Fantasy Grounds Location
record and positioned in sector hex `0822`.

### 7. Existing pins

Existing Location shortcut pins are preserved.

If a Location is already pinned on the target map, another shortcut is
not created and its existing position is not changed.

This allows manually adjusted pins to remain exactly where they were
placed.

### 8. Output

The pin generator does **not** overwrite the original `db.xml`.

It creates:

``` text
db-sector-pins-generated.xml
```

This file can be tested before replacing the working database.

### 9. Test the generated database

With Fantasy Grounds closed:

1.  Back up the original `db.xml`.
2.  Rename `db-sector-pins-generated.xml` to `db.xml`.
3.  Start Fantasy Grounds.
4.  Open the full sector map.
5.  Inspect generated pins near all four corners and the center of the
    map.

The generated pins should appear in their appropriate Traveller hexes.

### 10. Remove the calibration pins

The four `HEX ####` pins are temporary development aids.

After the generated Location pins have been verified, remove:

``` text
HEX 0101
HEX 3201
HEX 0140
HEX 3239
```

The generated Location pins do not depend on the calibration pins after
their coordinates have been written to `db.xml`.

**Remove the calibration pins before exporting a finished Fantasy
Grounds module for distribution.**

## Processing Additional Sector Maps

Repeat the calibration process for each full sector map:

1.  Place and center the four `HEX ####` calibration pins.
2.  Save and exit Fantasy Grounds.
3.  Set `TARGET_SECTOR` and `TARGET_MAP`.
4.  Run the pin generator.
5.  Test the generated database.
6.  Remove the temporary calibration pins when finished.

Because each map is calibrated independently, sector maps do not need to
have identical image dimensions or resolution.

------------------------------------------------------------------------

# Suggested Complete Workflow

For a new Traveller sector conversion:

1.  Create at least one populated Location record in Fantasy Grounds if
    the database does not already contain one.
2.  Run the Traveller Location Importer in dry-run mode.
3.  Review the log and CSV report.
4.  Generate and test `db-preview.xml`.
5.  Import the completed Location records into the working database.
6.  Add the full sector map to Fantasy Grounds.
7.  Place the four temporary `HEX ####` calibration pins.
8.  Run the Sector Map Pin Generator.
9.  Test the generated sector-map pins.
10. Manually adjust individual pins if desired to avoid covering map
    text or symbols.
11. Remove the four calibration pins.
12. Back up the completed campaign/module database.

This reduces the bulk of a full-sector conversion to automated data
import and automated initial map-pin placement while still allowing
manual cleanup where desired.

------------------------------------------------------------------------

# Safety

Both utilities modify or generate Fantasy Grounds XML data and should be
used carefully.

Recommended precautions:

1.  **Always maintain a backup of the working `db.xml`.**
2.  Use the Location Importer's dry-run and preview functions before
    applying changes.
3.  Allow the Sector Map Pin Generator to create its separate output
    database rather than modifying the original.
4.  Close Fantasy Grounds before manually replacing `db.xml`.
5.  Test generated databases before continuing work or exporting a
    module.

------------------------------------------------------------------------

# Scope

These utilities are intended for importing **TravellerMap sector data
into Fantasy Grounds using the Mongoose Traveller 2E ruleset** and
placing those Location records on standard **32 x 40 Traveller sector
maps**.

They are not general Fantasy Grounds XML tools and may not produce the
correct database structure for other rulesets.

The Sector Map Pin Generator assumes the map uses the standard Traveller
32-column by 40-row sector layout.

------------------------------------------------------------------------

# Disclaimer

Traveller, Fantasy Grounds, Mongoose Traveller, TravellerMap, Steam, and
related names and services are the property of their respective owners.

This project is an independent utility and is not affiliated with or
endorsed by those projects, publishers, or companies.

**Use these utilities at your own risk. They create or modify Fantasy
Grounds database XML, and an invalid or corrupted `db.xml` may prevent a
campaign from loading correctly. Always maintain backups of your
campaign data.**
