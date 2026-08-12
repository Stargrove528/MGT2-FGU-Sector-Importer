# Fantasy Grounds Traveller Location Importer

A Python utility for importing complete **TravellerMap sectors** into a
Fantasy Grounds `db.xml` file for the **Mongoose Traveller 2E** ruleset.

The script downloads world data, sector metadata, and allegiance
definitions from TravellerMap, converts the data into Fantasy Grounds
Location records, and adds those records to the campaign/module
database.

It was created to avoid manually creating hundreds of Traveller world
records when converting published Traveller material into Fantasy
Grounds.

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

The script uses only Python standard-library modules; no additional
Python packages are required.

## Basic Usage

The script requires at least one `--sector` argument.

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

## Recommended Workflow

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

## Command-Line Options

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

## Files Created

Depending on the options used, the script may create:

``` text
import-traveller-locations.log
traveller-location-import-report.csv
db-preview.xml
db-imported.xml
```

When `--apply --in-place` is used, it also creates a timestamped backup
of the original database.

## Safety

The importer was intentionally designed around a safe workflow:

1.  **Dry-run by default.**
2.  Review the log and CSV report.
3.  Generate `db-preview.xml`.
4.  Test the preview in Fantasy Grounds.
5.  Only then use `--apply` if desired.

Always keep a backup of your working Fantasy Grounds `db.xml`.

## Scope

This script is intended for importing **TravellerMap sector data into
Fantasy Grounds using the Mongoose Traveller 2E ruleset**.

It is not a general Fantasy Grounds XML importer and may not produce the
correct database structure for other rulesets.

## Disclaimer

Traveller, Fantasy Grounds, Mongoose Traveller, and TravellerMap are the
property or services of their respective owners. This project is an
independent utility and is not affiliated with or endorsed by those
projects or companies.

Use at your own risk as this WILL make changes to your db.xml and could cause 
it not to open properly. I take no responsibility for damage to your campaign data files.
