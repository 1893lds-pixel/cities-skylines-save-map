# Cities Skylines Save Map — city naming and offline maps

[中文说明](README.md) · [Skill entry point](SKILL.md) · [MIT License](LICENSE)

An agent skill for Cities: Skylines II players who want to name an entire city using real-city references or a fictional setting, then maintain a standalone HTML map with roads, railways, stations, water, building parcels, navigation and driving replay.

This repository contains reusable instructions, read-only save parsers, explicit naming tools and a map template containing no player city data. **It is not a game mod or a universal one-click save repair utility.**

## Features

- **Configurable city identity:** language, cultural references, era, districts, local themes, road-number system and protected names. Real-inspired coastal cities are examples, not hard-coded defaults for every city.
- **Highway continuity:** both carriageways share one name and number. Follow the native mainline through interchanges, bridges and tunnels; do not split highways by district, old aggregate, segment length or the shortest route to a destination. Bridge names remain landmarks.
- **Stations:** use nearby streets, real intersections and landmarks. Opposite platforms at the same site share a station name; separate sites remain distinguishable. Preserve meaningful airport and major rail-hub names where appropriate.
- **Schools:** read the native education level. Primary and secondary schools may be numbered separately by district. Colleges and universities retain their education type.
- **Parks and civic units:** default names become `Road·Unit`, using distance to the road polyline. Repeated units on one road receive Chinese ordinal suffixes. Full names must be unique, including against protected names.
- **Map and transport:** native road/track geometry, passenger lines grouped by mode, local versus external rail, terrain, water and building parcels. Shortest-distance and estimated-fastest routing, walking/cycling/taxi access, free rotation, driving replay and mobile top controls.
- **Diagnosis guidance:** ZIP CRC and compressed-frame checks, prefab identity, entity references, stop associations and track continuity. Native repairs require evidence for the target version and a new save copy.

## Installation

Clone or extract this repository into your agent's skills directory as `cities-skylines-save-map`, with `SKILL.md` at its root. For Codex, a typical location is `~/.codex/skills/cities-skylines-save-map/`. The repository uses a flat layout: scripts, references and the template are all alongside SKILL.md.

```powershell
python -m pip install -r requirements.txt
```

Native extraction has been exercised on Windows x64 / Python 3.13. Filtered game arrays require your installed game's `Cities2_Data/Plugins/x86_64/PipelinePlugin.dll`. No game DLL, player save or platform-specific Python binary is distributed. JSON naming and HTML packing do not require launching the game. Native binary parsing is not claimed to support every version or operating system.

## Example requests

> Use $cities-skylines-save-map on my latest save. Reference coastal Chinese street naming, preserve intentional custom names, use one identity for both highway directions, name transit stops after nearby intersections, number schools by district, and give default parks/civic units unique Road·Unit names. Update only the HTML.

> Name my fictional maritime republic using the supplied district names, language roots and H/P road-number system. Use nautical themes in the new town and preserve historic names in the old town. Establish full road corridors before assigning names.

> Determine whether this metro failure is a missing stop association or a broken tunnel. Make evidence-based repairs only in a copy of the latest save, then update the map.

[city-profile.example.json](city-profile.example.json) records preferences for the agent. It is not a one-click automatic naming engine. The agent must inspect the city and produce a verified naming plan.

## CLI workflow

Run these commands from the repository directory. Replace example paths with your own. Outputs must be new files.

```powershell
New-Item -ItemType Directory -Force work
python -B -X utf8 cs2_native.py "C:/path/City.cok" --report "work/integrity.json"
python -B -X utf8 extract_city_map.py --save "C:/path/City.cok" --native-dll "C:/path/PipelinePlugin.dll" --output "work/map-data.json"
python -B -X utf8 extract_landscape.py --save "C:/path/City.cok" --native-dll "C:/path/PipelinePlugin.dll" --map-data "work/map-data.json"
python -B -X utf8 render_city_html.py --map-data "work/map-data.json" --output "output/City.html"
```

The landscape extractor updates the working JSON and keeps one backup. The renderer uses the included data-free template unless `--template-html` is supplied.

To preserve an existing map's UI and settings, unpack and repack it:

```powershell
python map_bundle.py unpack "output/City.html" "work/edit"
# Edit the working map-data.json using a reviewed naming plan.
python map_bundle.py pack "work/edit" "output/City-updated.html"
```

Apply an explicit plan:

```powershell
python apply_naming_plan.py --map-data "work/edit/map-data.json" --plan "work/plan.json" --output "work/named.json"
```

A plan requires `source_sha256`. Each corridor specifies a unique new `map_group_id`, a name and exact native `edge_ids`. POIs, stations, districts and lines use ID-to-name dictionaries. See [city-naming.md](city-naming.md). This script applies reviewed decisions; it does not infer reliable highways from proximity alone.

Name default facilities:

```powershell
python facility_catalog.py --save "C:/path/City.cok" --map-data "work/edit/map-data.json" --output "work/catalog.json"
# Review verified unit types and is_default flags before applying.
python name_facilities.py --map-data "work/edit/map-data.json" --catalog "work/catalog.json" --output "work/facilities.json"
```

A native CustomName flag does not prove a player intentionally named the building: old street labels may have been inherited. Opt into `facility_catalog.py --street-label-defaults` only when that policy matches the user's request. Review the resulting candidates. `name_facilities.py --local-roads-only` restricts candidates to ordinary roads; the default compares all road polylines.

## Navigation policy

The template carries adjustable game-map estimates: highway 120, expressway 80, arterial 60 and local road 30 km/h; no left turn/U-turn at highway exits; transit stop search within 5 km at each end; walking, cycling and taxi access. These are configurable estimates, not claims about real laws, live traffic or changed game speed limits.

Use native road lengths and directed connectivity. Transit costs come from native route segments plus explicit access/wait estimates. Missing stops and invalid-cost segments must not become invented connections. Draw native track paths separately from stop-order schematics. Junction hints are direction advice when native lane-choice evidence is absent. Driving hides the large panel; mobile tools move to the top.

## Native repair and write-back limits

There is **no universal `.cok` name writer**. A requested save write-back requires version-specific NameSystem/CustomName handling, package CID links, compression and reference checks. Always use a new copy and keep the source unchanged. Offline integrity does not prove that the game can load and simulate the result.

When the prefab registry is missing, an explicit map-only mode can recover geometry and broad component categories; that is not a recovered registry. Cross-save restoration requires matching 3D geometry, curve tangents, direction and references, never matching by nearby IDs alone. Distinguish render-only gaps, estimated map overlays and actual native repairs.

## Other languages and HTML localization

See [language-aware generation and copyable prompts](localization.md) for English, Japanese, German, French, Spanish, Korean and an any-language template. Set `ui_language`, `place_name_policy` and `documentation_language` separately. An English interface can preserve Chinese place names; the UI language does not dictate the city's naming culture.

This is an agent-assisted translation workflow. The bundled template is Simplified Chinese; it does not ship pretranslated interfaces for every language or a runtime language selector. Render first, then translate static and dynamic interface messages and verify the final HTML. UI-only changes preserve the city data.

## Privacy and verification

Only generic source, instructions, a data-free template and synthetic checks belong in this repository. Saves, exported city maps, account directories, credentials and naming history stay local unless the user explicitly requests that particular publication.

```powershell
python -B -X utf8 self_check.py
```

The check exercises polyline-nearest naming, uniqueness, protected landmarks, snapshot matching, road-group coverage and preservation of non-naming data. Also inspect a real map in a browser: labels, search, station order and representative routes.

MIT-licensed project code. Cities: Skylines and game assets belong to their respective owners. This is an independent player tool.
