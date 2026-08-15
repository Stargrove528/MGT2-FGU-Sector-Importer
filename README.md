# Fantasy Grounds Traveller Location Importer

Python utilities for importing complete **TravellerMap sectors** into
Fantasy Grounds and automatically placing the resulting Location records
as shortcut pins on full sector maps for the **Mongoose Traveller 2E**
ruleset.

These tools were created to reduce the manual work involved in
converting Traveller material into Fantasy Grounds, particularly when
working with sectors containing hundreds of worlds.

## Utilities

### Traveller Location Importer

`import_traveller_locations_v1_0_0.py`

Imports one or more complete TravellerMap sectors into a Fantasy Grounds
`db.xml`.

Features include:

-   Downloads world data, sector metadata, and allegiance definitions
    from TravellerMap.
-   Resolves sector and subsector names.
-   Converts Traveller UWPs into Fantasy Grounds Location fields.
-   Imports bases, trade codes, travel zones, stellar data, and Ix/Ex/Cx
    information.
-   Creates formatted GM Notes from TravellerMap data.
-   Resolves allegiance codes into readable allegiance/domain
    information.
-   Detects existing worlds using **Sector + Hex** and skips duplicates.
-   Supports dry-run, preview, separate-output, and in-place update
    modes.
-   Creates a CSV import report and processing log.
-   Uses only Python standard-library modules.

> **Important:** The target `db.xml` must contain at least one populated
> Location record. The importer uses an existing Location as an XML
> template.

Basic usage:

``` powershell
python .\import_traveller_locations_v1_0_0.py --sector "Reaver's Deep"
```

Multiple sectors can be imported in one run:

``` powershell
python .\import_traveller_locations_v1_0_0.py `
    --sector "Reaver's Deep" `
    --sector "Dark Nebula"
```

The importer defaults to **dry-run mode**. See the comments and built-in
help in the script for the complete set of command-line options and the
recommended import workflow.

## Traveller Sector Map Pin Generator

`generate_fgu_sector_pins_calibrated.py`

Automatically places existing Fantasy Grounds Location records onto a
full **32 x 40 Traveller sector map** using the `<hexlocation>` stored
in each Location record.

Fantasy Grounds stores shortcut positions as map coordinates rather than
Traveller hex numbers. The script determines the relationship between
the Traveller hex grid and the particular FGU map by using four
temporary calibration pins.

Create and center four shortcut pins at:

``` text
HEX 0101
HEX 3201
HEX 0140
HEX 3239
```

The pin names must match those values exactly.

The calibration allows the script to determine the map's grid spacing,
position, and alternating hex-column offset. Because each map is
calibrated independently, the source sector maps do **not** need to have
the same image resolution or dimensions.

Configure the target sector and map near the top of the script:

``` python
TARGET_SECTOR = "Dark Nebula"
TARGET_MAP = "MAP-Dark Nebula-Sector Map"
```

Then run:

``` powershell
python .\generate_fgu_sector_pins_calibrated.py
```

The script:

-   Reads Location names, record IDs, sectors, and `<hexlocation>`
    values from `db.xml`.
-   Calculates the FGU position for each Traveller hex.
-   Creates Location shortcut layers on the selected sector map.
-   Preserves Locations that are already pinned.
-   Validates the calculated grid against the lower-right calibration
    pin.
-   Writes the result to a separate `db-sector-pins-generated.xml`
    rather than overwriting the original database.

The four `HEX ####` calibration pins are temporary development aids.
Remove them after verifying the generated Location pins and before
exporting a finished Fantasy Grounds module.

See the detailed comments at the beginning of the script for the
complete calibration and testing procedure.

## Requirements

-   Python 3
-   Fantasy Grounds Unity
-   Mongoose Traveller 2E ruleset
-   A Fantasy Grounds campaign/module `db.xml`
-   Internet access for the TravellerMap Location importer

No third-party Python packages are required.

## Typical Workflow

1.  Back up the Fantasy Grounds `db.xml`.
2.  Import the desired TravellerMap sector with the Location Importer.
3.  Review and test the imported Location records.
4.  Add the full sector map to Fantasy Grounds.
5.  Place the four temporary `HEX ####` calibration pins.
6.  Run the Sector Map Pin Generator.
7.  Test the generated map pins and make any desired manual adjustments.
8.  Remove the four calibration pins.
9.  Back up the completed database before continuing or exporting the
    module.

Together, the two utilities automate most of the repetitive work
required to go from a TravellerMap sector to hundreds of Fantasy Grounds
Location records and a populated full-sector map.

## Scope

These utilities are specifically intended for **TravellerMap data** and
Fantasy Grounds using the **Mongoose Traveller 2E** ruleset.

The Sector Map Pin Generator assumes a standard Traveller **32-column by
40-row sector grid**.

They are not general-purpose Fantasy Grounds XML utilities and may not
produce the correct database structure for other rulesets.

## Safety

Always maintain a backup of the working Fantasy Grounds `db.xml`.

The utilities are designed to provide dry-run, preview, or
separate-output options where appropriate, but generated XML should
always be tested before continuing work or exporting a module.

Fantasy Grounds should be closed before manually replacing `db.xml`.

## Disclaimer

Traveller, Fantasy Grounds, Mongoose Traveller, TravellerMap, Steam, and
related names and services are the property of their respective owners.

This project is an independent utility and is not affiliated with or
endorsed by those projects, publishers, or companies.

**Use these utilities at your own risk. They create or modify Fantasy
Grounds database XML, and an invalid or corrupted `db.xml` may prevent a
campaign from loading correctly. Always maintain backups of your
campaign data.**
