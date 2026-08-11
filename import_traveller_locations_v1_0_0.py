#!/usr/bin/env python3
"""Import complete TravellerMap sectors into a Fantasy Grounds db.xml.

Designed for the Mongoose Traveller 2E Fantasy Grounds ruleset.

Safe defaults:
  * DRY-RUN is the default.
  * Existing worlds (same sector + hex) are skipped.
  * The original db.xml is never changed unless --apply --in-place is used.
  * TravellerMap sector data, sector metadata, and allegiance definitions are cached.
  * The derived <uwp> and other ruleset-calculated text fields are created empty.

Example:
  python import_traveller_locations_v1_0_0.py --sector "Reaver's Deep" --sector "Dark Nebula"
  python import_traveller_locations_v1_0_0.py --sector "Reaver's Deep" --sector "Dark Nebula" --preview
"""

from __future__ import annotations

import argparse
import copy
import csv
import html
import io
import json
import logging
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

SCRIPT_VERSION = "1.0.0"
DEFAULT_DB = "db.xml"
DEFAULT_OUTPUT = "db-imported.xml"
DEFAULT_CACHE_DIR = ".travellermap-cache"
DASH_VALUES = {"", "-", "—", "–", "−", "n/a", "none", "null"}
WORLD_ID_RE = re.compile(r"^id-(\d+)$", re.IGNORECASE)
UWP_RE = re.compile(r"^([A-Za-z0-9])([A-Za-z0-9])([A-Za-z0-9])([A-Za-z0-9])([A-Za-z0-9])([A-Za-z0-9])([A-Za-z0-9])-([A-Za-z0-9])$")

IMPORTANCE_LOOKUP = {
    "-3": "Very unimportant", "-2": "Very unimportant", "-1": "Unimportant",
    "0": "Unimportant", "1": "Ordinary", "2": "Ordinary", "3": "Ordinary",
    "4": "Important", "5": "Very important", "?": "Unknown",
}

ECONOMIC_LOOKUP = {
    "Resources": {
        "2": "Very scarce", "3": "Very scarce", "4": "Scarce", "5": "Scarce",
        "6": "Few", "7": "Few", "8": "Moderate", "9": "Moderate",
        "A": "Abundant", "B": "Abundant", "C": "Very abundant",
        "D": "Very abundant", "E": "Extremely abundant", "F": "Extremely abundant",
        "?": "Unknown",
    },
    "Labor": {
        "0": "Unpopulated", "1": "Tens", "2": "Hundreds", "3": "Thousands",
        "4": "Tens of thousands", "5": "Hundreds of thousands", "6": "Millions",
        "7": "Tens of millions", "8": "Hundreds of millions", "9": "Billions",
        "A": "Tens of billions", "B": "Hundreds of billions", "C": "Trillions",
        "D": "Tens of trillions", "E": "Hundreds of trillions", "F": "Quadrillions",
        "X": "Unknown", "?": "Unknown",
    },
    "Infrastructure": {
        "0": "Non-existent", "1": "Extremely limited", "2": "Extremely limited",
        "3": "Very limited", "4": "Very limited", "5": "Limited", "6": "Limited",
        "7": "Generally available", "8": "Generally available", "9": "Extensive",
        "A": "Extensive", "B": "Very extensive", "C": "Very extensive",
        "D": "Comprehensive", "E": "Comprehensive", "F": "Very comprehensive",
        "G": "Very comprehensive", "H": "Very comprehensive", "?": "Unknown",
    },
    "Efficiency": {
        "-5": "Extremely poor", "-4": "Very poor", "-3": "Poor", "-2": "Fair",
        "-1": "Average", "0": "Average", "+1": "Average", "+2": "Good",
        "+3": "Improved", "+4": "Advanced", "+5": "Very advanced", "?": "Unknown",
    },
}

CULTURAL_LOOKUP = {
    "Heterogeneity": {
        "0": "N/A", "1": "Monolithic", "2": "Monolithic", "3": "Monolithic",
        "4": "Harmonious", "5": "Harmonious", "6": "Harmonious",
        "7": "Discordant", "8": "Discordant", "9": "Discordant",
        "A": "Discordant", "B": "Discordant", "C": "Fragmented",
        "D": "Fragmented", "E": "Fragmented", "F": "Fragmented",
        "G": "Fragmented", "?": "Unknown",
    },
    "Acceptance": {
        "0": "N/A", "1": "Extremely xenophobic", "2": "Very xenophobic",
        "3": "Xenophobic", "4": "Extremely aloof", "5": "Very aloof",
        "6": "Aloof", "7": "Aloof", "8": "Friendly", "9": "Friendly",
        "A": "Very friendly", "B": "Extremely friendly", "C": "Xenophilic",
        "D": "Very Xenophilic", "E": "Extremely xenophilic",
        "F": "Extremely xenophilic", "?": "Unknown",
    },
    "Strangeness": {
        "0": "N/A", "1": "Very typical", "2": "Typical", "3": "Somewhat typical",
        "4": "Somewhat distinct", "5": "Distinct", "6": "Very distinct",
        "7": "Confusing", "8": "Very confusing", "9": "Extremely confusing",
        "A": "Incomprehensible", "?": "Unknown",
    },
    "Symbols": {
        "0": "Extremely concrete", "1": "Extremely concrete", "2": "Very concrete",
        "3": "Very concrete", "4": "Concrete", "5": "Concrete",
        "6": "Somewhat concrete", "7": "Somewhat concrete",
        "8": "Somewhat abstract", "9": "Somewhat abstract", "A": "Abstract",
        "B": "Abstract", "C": "Very abstract", "D": "Very abstract",
        "E": "Extremely abstract", "F": "Extremely abstract",
        "G": "Extremely abstract", "H": "Incomprehensibly abstract",
        "J": "Incomprehensibly abstract", "K": "Incomprehensibly abstract",
        "L": "Incomprehensibly abstract", "?": "Unknown",
    },
}

DERIVED_TEXT_FIELDS = (
    "atmosphere_type_text", "government_type_text", "hydrographics_text",
    "law_level_text", "population_text", "size_text", "starport_quality_text",
    "tech_level_text", "spaceport_type", "berthing_cost", "facilities", "fuel", "uwp",
)


@dataclass
class Counters:
    traveller_worlds: int = 0
    created: int = 0
    duplicates: int = 0
    errors: int = 0


def clean(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).replace("\ufeff", "").strip()
    return "" if text.casefold() in DASH_VALUES else text


def normalize_sector(value: str) -> str:
    return " ".join(clean(value).split()).casefold()


def normalize_hex(value: str) -> str:
    text = clean(value)
    return text.zfill(4) if text.isdigit() and len(text) <= 4 else text


def xml_child(parent: ET.Element, tag: str, type_name: str | None = None) -> ET.Element:
    node = parent.find(tag)
    if node is None:
        node = ET.SubElement(parent, tag)
    if type_name:
        node.set("type", type_name)
    return node


def set_xml_value(parent: ET.Element, tag: str, value: str, type_name: str = "string") -> None:
    node = xml_child(parent, tag, type_name)
    node.text = value if value else None


def clear_formatted_text(node: ET.Element) -> None:
    node.clear()
    node.set("type", "formattedtext")
    ET.SubElement(node, "p")


def set_formatted_fragment(node: ET.Element, fragment: str) -> None:
    node.clear()
    node.set("type", "formattedtext")
    if not fragment:
        ET.SubElement(node, "p")
        return
    wrapper = ET.fromstring(f"<wrapper>{fragment}</wrapper>")
    for child in list(wrapper):
        wrapper.remove(child)
        node.append(child)


def split_allegiance_name(value: str) -> tuple[str, str]:
    value = clean(value)
    if not value:
        return "", ""
    first, separator, remainder = value.partition(",")
    if not separator:
        return first.strip(), ""
    return first.strip(), remainder.strip()


def process_book_bases(value: str) -> str:
    """Keep multi-character book base codes intact and normalize separators."""
    value = clean(value)
    if not value:
        return ""
    parts = [part.strip() for part in re.split(r"[,;]+", value) if part.strip()]
    return " ".join(parts)


def process_map_bases(value: str) -> str:
    """TravellerMap bases are generally compact single-character codes."""
    value = clean(value)
    if not value:
        return ""
    if re.search(r"[,;\s]", value):
        return process_book_bases(value)
    return " ".join(value)


def parse_uwp(profile: str) -> dict[str, str]:
    profile = clean(profile).upper()
    match = UWP_RE.fullmatch(profile)
    if not match:
        raise ValueError(f"Invalid Profile/UWP: {profile!r}")
    values = match.groups()
    keys = (
        "starport_quality", "size", "atmosphere_type", "hydrographics",
        "population", "government_type", "law_level", "tech_level",
    )
    return dict(zip(keys, values, strict=True))


def build_gmnotes(world: dict[str, Any]) -> str:
    blocks: list[str] = []

    ix = clean(world.get("Ix"))
    if ix:
        match = re.search(r"\{\s*([^}]+?)\s*\}", ix)
        code = match.group(1).strip() if match else "?"
        importance = IMPORTANCE_LOOKUP.get(code, "Unknown")
        blocks.append(
            f"<p><b>Importance '{html.escape(ix)}'</b></p>"
            f"<table><tr><td>Importance</td><td>{html.escape(importance)}</td></tr></table><p />"
        )

    ex = clean(world.get("Ex"))
    if ex:
        match = re.search(r"\(([0-9A-Z?])([0-9A-Z?])([0-9A-Z?])([+-][0-9A-Z?])\)", ex.upper())
        if match:
            resources, labor, infrastructure, efficiency = match.groups()
            rows = (
                ("Resources", ECONOMIC_LOOKUP["Resources"].get(resources, "Unknown")),
                ("Labor", ECONOMIC_LOOKUP["Labor"].get(labor, "Unknown")),
                ("Infrastructure", ECONOMIC_LOOKUP["Infrastructure"].get(infrastructure, "Unknown")),
                ("Efficiency", ECONOMIC_LOOKUP["Efficiency"].get(efficiency, "Unknown")),
            )
            row_xml = "".join(f"<tr><td>{label}</td><td>{html.escape(value)}</td></tr>" for label, value in rows)
            blocks.append(f"<p><b>Economic '{html.escape(ex)}'</b></p><table>{row_xml}</table><p />")

    cx = clean(world.get("Cx"))
    if cx:
        match = re.search(r"\[([0-9A-Z?])([0-9A-Z?])([0-9A-Z?])([0-9A-Z?])\]", cx.upper())
        if match:
            heterogeneity, acceptance, strangeness, symbols = match.groups()
            rows = (
                ("Heterogeneity", CULTURAL_LOOKUP["Heterogeneity"].get(heterogeneity, "Unknown")),
                ("Acceptance", CULTURAL_LOOKUP["Acceptance"].get(acceptance, "Unknown")),
                ("Strangeness", CULTURAL_LOOKUP["Strangeness"].get(strangeness, "Unknown")),
                ("Symbols", CULTURAL_LOOKUP["Symbols"].get(symbols, "Unknown")),
            )
            row_xml = "".join(f"<tr><td>{label}</td><td>{html.escape(value)}</td></tr>" for label, value in rows)
            blocks.append(f"<p><b>Cultural '{html.escape(cx)}'</b></p><table>{row_xml}</table><p />")

    return "".join(blocks)


def http_get_text(url: str, timeout: int = 30, attempts: int = 3) -> str:
    headers = {
        "Accept": "application/json, text/plain, text/tab-separated-values, */*",
        "User-Agent": f"FantasyGrounds-Traveller-Importer/{SCRIPT_VERSION}",
    }
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            logging.debug("HTTP GET %s", url)
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                charset = response.headers.get_content_charset() or "utf-8"
                return response.read().decode(charset)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(attempt * 1.5)
    raise RuntimeError(f"TravellerMap request failed after {attempts} attempts: {last_error}")


def unwrap_text_payload(text: str) -> str:
    """Handle TravellerMap responses returned as a JSON-encoded string."""
    text = text.lstrip("\ufeff")
    stripped = text.strip()
    if stripped.startswith('"') and stripped.endswith('"'):
        try:
            decoded = json.loads(stripped)
            if isinstance(decoded, str):
                return decoded
        except json.JSONDecodeError:
            pass
    return text


def load_allegiance_definitions(cache_dir: Path, refresh: bool, skip_network: bool) -> dict[str, str]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / "t5ss-allegiances.json"

    if cache_path.exists() and not refresh:
        logging.info("Using TravellerMap allegiance cache: %s", cache_path)
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
    else:
        if skip_network:
            logging.warning("No allegiance cache and --skip-travellermap was used")
            return {}
        url = "https://travellermap.com/t5ss/allegiances"
        logging.info("Downloading: %s", url)
        raw = http_get_text(url)
        payload = json.loads(raw)
        cache_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    result: dict[str, str] = {}
    candidates: Any = payload
    if isinstance(payload, dict):
        for key in ("Allegiances", "allegiances", "Items", "items"):
            if isinstance(payload.get(key), list):
                candidates = payload[key]
                break
    if isinstance(candidates, list):
        for item in candidates:
            if not isinstance(item, dict):
                continue
            code = clean(item.get("Code") or item.get("code"))
            name = clean(item.get("Name") or item.get("name"))
            if code and name:
                result[code] = name
    elif isinstance(candidates, dict):
        for code, value in candidates.items():
            if isinstance(value, str):
                result[clean(code)] = clean(value)
            elif isinstance(value, dict):
                name = clean(value.get("Name") or value.get("name"))
                if name:
                    result[clean(code)] = name

    logging.info("Loaded %d readable TravellerMap allegiance definitions.", len(result))
    return result


def load_sector_data(
    sector: str,
    cache_dir: Path,
    refresh: bool,
    skip_network: bool,
    allegiance_names: dict[str, str],
) -> dict[str, dict[str, Any]]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", sector.strip())
    cache_path = cache_dir / f"{safe_name}.tab"

    if cache_path.exists() and not refresh:
        logging.info("Using TravellerMap sector cache: %s", cache_path)
        raw_text = cache_path.read_text(encoding="utf-8")
    else:
        if skip_network:
            logging.warning("No cache for sector %s and --skip-travellermap was used", sector)
            return {}
        url = (
            "https://travellermap.com/data/"
            f"{urllib.parse.quote(sector, safe='')}?type=TabDelimited&metadata=0"
        )
        logging.info("Downloading: %s", url)
        raw_text = http_get_text(url)
        cache_path.write_text(raw_text, encoding="utf-8")

    text = unwrap_text_payload(raw_text)
    lines = text.splitlines()
    header_index = next(
        (i for i, line in enumerate(lines) if line.lstrip("\ufeff").startswith("Sector\tSS\tHex\t")),
        None,
    )
    if header_index is None:
        preview = repr(text[:1000])
        raise ValueError(
            f"Could not locate the tab-delimited header in TravellerMap sector data for {sector}. "
            f"First content was: {preview}"
        )

    table_text = "\n".join(lines[header_index:])
    reader = csv.DictReader(io.StringIO(table_text), delimiter="\t")
    result: dict[str, dict[str, Any]] = {}
    for row in reader:
        hex_value = normalize_hex(row.get("Hex", ""))
        if not hex_value:
            continue
        code = clean(row.get("Allegiance"))
        result[hex_value] = {
            "Name": clean(row.get("Name")),
            "Hex": hex_value,
            "UWP": clean(row.get("UWP")),
            "Bases": clean(row.get("Bases")),
            "Remarks": clean(row.get("Remarks")),
            "Zone": clean(row.get("Zone")),
            "Allegiance": code,
            "AllegianceName": allegiance_names.get(code, ""),
            "Stellar": clean(row.get("Stars")),
            "Ix": clean(row.get("{Ix}")),
            "Ex": clean(row.get("(Ex)")),
            "Cx": clean(row.get("[Cx]")),
            "Sector": sector,
            "SS": clean(row.get("SS")),
            "PBG": clean(row.get("PBG")),
            "Nobility": clean(row.get("Nobility")),
            "Worlds": clean(row.get("W")),
        }

    logging.info("Loaded TravellerMap sector %s: %d worlds.", sector, len(result))
    return result


def _find_named_items(payload: Any, container_names: tuple[str, ...], item_names: tuple[str, ...]) -> list[Any]:
    """Recursively extract metadata items from common TravellerMap JSON shapes."""
    wanted_containers = {name.casefold() for name in container_names}
    wanted_items = {name.casefold() for name in item_names}

    if isinstance(payload, dict):
        for key, value in payload.items():
            key_cf = key.casefold()
            if key_cf in wanted_containers:
                if isinstance(value, list):
                    return value
                if isinstance(value, dict):
                    for child_key, child_value in value.items():
                        if child_key.casefold() in wanted_items:
                            if isinstance(child_value, list):
                                return child_value
                            if isinstance(child_value, dict):
                                return [child_value]
            if key_cf in wanted_items:
                if isinstance(value, list):
                    return value
                if isinstance(value, dict):
                    return [value]
        for value in payload.values():
            found = _find_named_items(value, container_names, item_names)
            if found:
                return found
    elif isinstance(payload, list):
        for value in payload:
            found = _find_named_items(value, container_names, item_names)
            if found:
                return found
    return []


def _metadata_text(item: Any) -> str:
    if isinstance(item, str):
        return clean(item)
    if not isinstance(item, dict):
        return ""
    return clean(
        item.get("Name") or item.get("name") or item.get("Text") or item.get("text")
        or item.get("#text") or item.get("Value") or item.get("value")
    )


def load_sector_metadata(
    sector: str,
    cache_dir: Path,
    refresh: bool,
    skip_network: bool,
) -> tuple[str, dict[str, str], dict[str, str]]:
    """Return canonical sector name, subsector names A-P, and sector-local allegiances."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", sector.strip())
    cache_path = cache_dir / f"{safe_name}-metadata.json"

    if cache_path.exists() and not refresh:
        logging.info("Using TravellerMap metadata cache: %s", cache_path)
        raw = cache_path.read_text(encoding="utf-8")
    else:
        if skip_network:
            logging.warning("No metadata cache for sector %s and --skip-travellermap was used", sector)
            return sector, {}, {}
        url = "https://travellermap.com/data/" + urllib.parse.quote(sector, safe="") + "/metadata"
        logging.info("Downloading: %s", url)
        raw = http_get_text(url)
        cache_path.write_text(raw, encoding="utf-8")

    payload = json.loads(raw)

    canonical_name = sector
    if isinstance(payload, dict):
        name_value = payload.get("Name") or payload.get("name")
        if isinstance(name_value, str) and clean(name_value):
            canonical_name = clean(name_value)
        elif isinstance(name_value, list) and name_value:
            candidate = name_value[0]
            if isinstance(candidate, str) and clean(candidate):
                canonical_name = clean(candidate)

    subsectors: dict[str, str] = {}
    for item in _find_named_items(payload, ("Subsectors",), ("Subsector",)):
        if not isinstance(item, dict):
            continue
        index = clean(item.get("Index") or item.get("index"))
        name = _metadata_text(item)
        if index and name:
            subsectors[index.upper()] = name

    local_allegiances: dict[str, str] = {}
    for item in _find_named_items(payload, ("Allegiances",), ("Allegiance",)):
        if not isinstance(item, dict):
            continue
        code = clean(item.get("Code") or item.get("code"))
        name = _metadata_text(item)
        if code and name:
            local_allegiances[code] = name

    logging.info(
        "Loaded metadata for %s: %d subsectors, %d sector-local allegiances.",
        canonical_name, len(subsectors), len(local_allegiances)
    )
    return canonical_name, subsectors, local_allegiances


def existing_world_keys(location: ET.Element) -> dict[tuple[str, str], ET.Element]:
    result: dict[tuple[str, str], ET.Element] = {}
    for record in list(location):
        sector = normalize_sector(record.findtext("sector", default=""))
        hex_value = normalize_hex(record.findtext("hexlocation", default=""))
        if sector and hex_value:
            result[(sector, hex_value)] = record
    return result


def next_location_id(location: ET.Element) -> int:
    highest = 0
    for record in list(location):
        match = WORLD_ID_RE.fullmatch(record.tag)
        if match:
            highest = max(highest, int(match.group(1)))
    return highest + 1


def pick_template(location: ET.Element) -> ET.Element:
    for record in list(location):
        if clean(record.findtext("type", default="")).casefold() == "world":
            return record
    if len(location):
        return list(location)[0]
    raise ValueError("The <location> section has no sample record to use as a template")


def build_record_from_travellermap(
    template: ET.Element,
    world: dict[str, Any],
) -> tuple[ET.Element, dict[str, str]]:
    record = copy.deepcopy(template)

    allegiance, domain = split_allegiance_name(clean(world.get("AllegianceName")))
    if not allegiance:
        allegiance = clean(world.get("Allegiance"))

    profile = clean(world.get("UWP")).upper()
    components = parse_uwp(profile)

    values = {
        "name": clean(world.get("Name")),
        "sector": clean(world.get("Sector")),
        "subsector": clean(world.get("SubsectorName")),
        "hexlocation": normalize_hex(world.get("Hex", "")),
        "bases": process_map_bases(world.get("Bases", "")),
        "trade_codes": clean(world.get("Remarks")),
        "travel_code": clean(world.get("Zone")).upper() or "G",
        "allegiances": allegiance,
        "domain": domain,
        "system": clean(world.get("Stellar")),
        "type": "World",
    }

    for tag, value in values.items():
        set_xml_value(record, tag, value)
    for tag, value in components.items():
        set_xml_value(record, tag, value)

    # Fantasy Grounds derives these values when the record is opened/updated.
    for tag in DERIVED_TEXT_FIELDS:
        set_xml_value(record, tag, "")

    # Do not clone world-specific child data from the sample template.
    for tag in ("cargolist", "ports", "sublocations"):
        node = xml_child(record, tag)
        node.clear()
        if tag == "cargolist":
            ET.SubElement(node, "public")

    picture = xml_child(record, "picture", "token")
    picture.text = None

    notes = xml_child(record, "notes", "formattedtext")
    clear_formatted_text(notes)
    text_node = xml_child(record, "text", "formattedtext")
    clear_formatted_text(text_node)

    gmnotes = xml_child(record, "gmnotes", "formattedtext")
    set_formatted_fragment(gmnotes, build_gmnotes(world))

    report = {
        "Sector": values["sector"],
        "Subsector": values["subsector"],
        "Hex": values["hexlocation"],
        "Name": values["name"],
        "UWP": profile,
        "Bases": values["bases"],
        "Trade Codes": values["trade_codes"],
        "Travel Code": values["travel_code"],
        "Allegiance": values["allegiances"],
        "Domain": values["domain"],
        "System": values["system"],
        "Ix": clean(world.get("Ix")),
        "Ex": clean(world.get("Ex")),
        "Cx": clean(world.get("Cx")),
    }
    return record, report

def indent_xml(tree: ET.ElementTree) -> None:
    # Python 3.9+
    ET.indent(tree, space="\t", level=0)


def write_xml_atomic(tree: ET.ElementTree, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("wb", delete=False, dir=destination.parent, suffix=".tmp") as handle:
        temp_path = Path(handle.name)
        tree.write(handle, encoding="utf-8", xml_declaration=True, short_empty_elements=True)
    try:
        ET.parse(temp_path)  # validate what was written
        temp_path.replace(destination)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def write_world_report(path: Path, rows: list[dict[str, str]]) -> None:
    headers = [
        "Sector", "Subsector", "Hex", "Name", "UWP", "Bases", "Trade Codes",
        "Travel Code", "Allegiance", "Domain", "System", "Ix", "Ex", "Cx",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def configure_logging(log_path: Path, verbose: bool) -> None:
    handlers: list[logging.Handler] = [logging.FileHandler(log_path, encoding="utf-8")]
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    handlers.append(console)
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
        force=True,
    )



def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import complete TravellerMap sectors into Fantasy Grounds db.xml"
    )
    parser.add_argument(
        "--sector",
        action="append",
        required=True,
        help='Sector to import. Repeat for multiple sectors, e.g. --sector "Reaver\'s Deep" --sector "Dark Nebula"',
    )
    parser.add_argument("--db", type=Path, default=Path(DEFAULT_DB), help=f"Input db.xml (default: {DEFAULT_DB})")
    parser.add_argument("--output", type=Path, default=Path(DEFAULT_OUTPUT), help=f"Output XML for --apply (default: {DEFAULT_OUTPUT})")
    parser.add_argument("--apply", action="store_true", help="Write imported XML; otherwise perform a dry run")
    parser.add_argument("--in-place", action="store_true", help="With --apply, back up and replace the input db.xml")
    parser.add_argument("--preview", action="store_true", help="During dry-run, write db-preview.xml")
    parser.add_argument("--preview-path", type=Path, default=Path("db-preview.xml"), help="Preview XML path")
    parser.add_argument("--cache-dir", type=Path, default=Path(DEFAULT_CACHE_DIR), help="TravellerMap cache directory")
    parser.add_argument("--refresh-cache", action="store_true", help="Redownload TravellerMap data and metadata")
    parser.add_argument("--skip-travellermap", action="store_true", help="Do not download TravellerMap; use cache only")
    parser.add_argument("--report", type=Path, default=Path("traveller-location-import-report.csv"), help="CSV report of worlds prepared/imported")
    parser.add_argument("--log", type=Path, default=Path("import-traveller-locations.log"), help="Log file")
    parser.add_argument("--verbose", action="store_true", help="Show detailed logging")
    args = parser.parse_args()
    if args.in_place and not args.apply:
        parser.error("--in-place requires --apply")
    return args


def main() -> int:
    args = parse_args()
    configure_logging(args.log, args.verbose)
    dry_run = not args.apply

    logging.info("Fantasy Grounds Traveller Location Importer v%s", SCRIPT_VERSION)
    logging.info("Mode: %s", "DRY-RUN" if dry_run else "APPLY")
    logging.info("Sectors requested: %s", ", ".join(args.sector))
    logging.info("DB: %s", args.db.resolve())

    if not args.db.is_file():
        logging.error("db.xml not found: %s", args.db)
        return 2

    try:
        tree = ET.parse(args.db)
        root = tree.getroot()
        location = root.find("location")
        if location is None:
            raise ValueError("db.xml does not contain a <location> section")
        template = pick_template(location)
    except (OSError, ET.ParseError, ValueError) as exc:
        logging.error("Input validation failed: %s", exc)
        return 2

    counters = Counters()
    existing = existing_world_keys(location)
    next_id = next_location_id(location)
    report_rows: list[dict[str, str]] = []

    try:
        global_allegiances = load_allegiance_definitions(
            args.cache_dir, args.refresh_cache, args.skip_travellermap
        )
    except Exception as exc:
        logging.error("IMPORT FAILED while loading allegiance definitions: %s", exc)
        return 2

    logging.info("Existing Location records: %d", len(list(location)))

    for requested_sector in args.sector:
        try:
            canonical_sector, subsectors, local_allegiances = load_sector_metadata(
                requested_sector, args.cache_dir, args.refresh_cache, args.skip_travellermap
            )

            allegiance_names = dict(global_allegiances)
            allegiance_names.update(local_allegiances)

            worlds = load_sector_data(
                requested_sector,
                args.cache_dir,
                args.refresh_cache,
                args.skip_travellermap,
                allegiance_names,
            )

            # Use the canonical metadata name for the Fantasy Grounds sector field.
            for world in worlds.values():
                world["Sector"] = canonical_sector
                ss = clean(world.get("SS")).upper()
                world["SubsectorName"] = subsectors.get(ss, ss)

            counters.traveller_worlds += len(worlds)

            unresolved_subsectors = sorted({
                clean(world.get("SS")).upper()
                for world in worlds.values()
                if clean(world.get("SS")) and not clean(world.get("SubsectorName"))
            })
            if unresolved_subsectors:
                logging.warning(
                    "%s has unresolved subsector letters: %s",
                    canonical_sector, ", ".join(unresolved_subsectors)
                )

            logging.info(
                "Preparing %s: %d worlds, %d named subsectors.",
                canonical_sector, len(worlds), len(subsectors)
            )

            for hex_value in sorted(worlds):
                world = worlds[hex_value]
                label = f"{canonical_sector} {hex_value} {clean(world.get('Name')) or '<unnamed>'}"
                try:
                    parse_uwp(clean(world.get("UWP")))

                    key = (normalize_sector(canonical_sector), hex_value)
                    if key in existing:
                        counters.duplicates += 1
                        existing_record = existing[key]
                        existing_name = clean(existing_record.findtext("name", default=""))
                        logging.warning(
                            "SKIP duplicate: %s (existing %s: %s)",
                            label, existing_record.tag, existing_name
                        )
                        continue

                    record, report = build_record_from_travellermap(template, world)
                    record.tag = f"id-{next_id:05d}"
                    next_id += 1
                    location.append(record)
                    existing[key] = record
                    report_rows.append(report)
                    counters.created += 1

                    logging.info(
                        "%s %s | Subsector=%r | Domain=%r | System=%r",
                        "WOULD CREATE" if dry_run else "CREATE",
                        label,
                        report.get("Subsector", ""),
                        report.get("Domain", ""),
                        report.get("System", ""),
                    )
                except Exception as exc:
                    counters.errors += 1
                    logging.error("World failed (%s): %s", label, exc)

        except Exception as exc:
            counters.errors += 1
            logging.error("Sector failed (%s): %s", requested_sector, exc)

    try:
        write_world_report(args.report, report_rows)
        logging.info("Wrote world report: %s", args.report.resolve())

        indent_xml(tree)
        if dry_run:
            if args.preview:
                write_xml_atomic(tree, args.preview_path)
                logging.info("Wrote preview XML: %s", args.preview_path.resolve())
            else:
                logging.info("Dry-run: XML was built in memory but not written (use --preview to write it)")
        elif args.in_place:
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup = args.db.with_name(f"{args.db.name}.backup-{timestamp}")
            shutil.copy2(args.db, backup)
            logging.info("Created backup: %s", backup.resolve())
            write_xml_atomic(tree, args.db)
            logging.info("Replaced input database: %s", args.db.resolve())
        else:
            write_xml_atomic(tree, args.output)
            logging.info("Wrote imported database: %s", args.output.resolve())
    except (OSError, ET.ParseError, ValueError) as exc:
        logging.error("Output failed: %s", exc)
        return 3

    logging.info("=" * 64)
    logging.info("SUMMARY")
    logging.info("TravellerMap worlds read: %d", counters.traveller_worlds)
    logging.info("Records %s: %d", "to create" if dry_run else "created", counters.created)
    logging.info("Existing duplicates: %d", counters.duplicates)
    logging.info("Errors: %d", counters.errors)
    logging.info("db.xml modified: %s", "YES" if args.apply and args.in_place else "No")
    logging.info("=" * 64)

    if counters.errors:
        logging.error("Run completed with errors. Review %s before applying.", args.log)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
