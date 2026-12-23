---
name: matric-decks
license: MIT
description: Create, inspect, or edit MATRIC control decks and produce importable .deck packages without using the editor. Use for MATRIC layouts, action bindings, resources, custom applets, MCP tool actions, OBS, DCS-BIOS/DBMM, Star Citizen/StarDeck integration, and simulator/game input panels (flight, space, trucking, farming and racing).
---

# MATRIC deck authoring

Produce an editable MATRIC deck, its assets, and an importable `.deck` file. Work in a staging folder; MATRIC and its editor are not required for generation. The bundled Python helpers use only the standard library.

## Establish the working context

Use the user's requested application, controls, target screen/orientation, and supplied shortcut mappings. Infer routine design choices; ask when missing information changes what actions can actually work. Do not invent application shortcuts, OBS source names, device IDs, or plugin settings. A clearly labelled layout-only control is preferable to a fabricated binding when the user accepts an unfinished layout.

For a new authoring context or changed configuration, use `scripts/workflow_tool.py setup` with the relevant target and explicit discovery inputs. Its report separates checked files/data, user-confirmed prerequisites and missing setup; choose the DCS target for the DBMM/DCS-BIOS path. Read [setup, handover and revision reports](references/workflow-reports.md) for options and status meanings. Confirmations must come from actual user/setup evidence; discovery alone does not prove live integration. This check supplements the application-specific discovery, OBS design defaults and cockpit reference/design workflows below.

For a new target or a version-sensitive feature, [check MATRIC Desktop](references/workflow-reports.md#check-the-matric-desktop-version) with `python scripts/matric_version.py`. Add `--installed X.Y.Z` only for a confirmed Desktop version. Use `--offline` when network access is unavailable or unwanted. Recommend an update when the user's version trails production. Flag unmet feature requirements separately and continue offline authoring. A newer catalog build alone never requires a user update.

When visual style is unspecified, offer a brief optional choice before creating control artwork: "Do you have a preferred look for the controls? You can describe it, reference an existing deck, or let me use the installed control templates." Use style preferences already provided without asking again. Continue discovery while awaiting an optional preference; if the user leaves the choice open, use suitable installed templates. See [visual style preferences and reference decks](references/deck-format.md#visual-style-preferences-and-reference-decks).

**Check for ready-made MATRIC Community decks before authoring a new deck.** This is a required discovery step, including when the user requests a custom build or supplies local application definitions. Search for the application, aircraft/device and requested panel or purpose, such as `F-16 ICP`, in this priority order:

1. **Web search first:** use `<search term> site:community.matricapp.com`.
2. **Gallery search second:** if web search is unavailable, fails or finds no relevant match, use `https://community.matricapp.com/search/<URL-encoded search term>` (for example, `https://community.matricapp.com/search/F-16%20ICP`). If the gallery requires JavaScript, a bare HTML shell is not a completed search; use an available browser to inspect the results.

If no suitable match is found, broaden the query once (for example, `F-16 ICP` to `F-16`) and repeat in the same priority order. Before starting authoring, report the outcome: suggest up to three relevant decks with direct links to the actual results, explain their fit and known dependencies/gaps, or state that no suitable match was found. Distinguish gallery descriptions from verified compatibility; keyboard bindings do not establish simulator feedback. Do not invent deck links or claim that inaccessible results were checked. If both search methods are unavailable or fail, disclose that the check could not be completed and continue the requested work. Skip the check only when the user explicitly asks to skip it or prohibits internet access.

Continue the requested custom build unless the user chooses an existing deck; do not require a selection before proceeding. Gallery discovery does not authorize importing or executing a deck, or reusing/redistributing its assets without checking the applicable terms.

Treat the intended client screen as usability input before choosing layout density: use the device model or physical screen size, resolution/aspect ratio and orientation when available. If the target is unknown and it affects whether the controls will be usable, ask whether the user will use a phone or tablet and its approximate size. A dense panel that works on a 9-inch tablet may fit but be impractical to touch on a phone; resolution alone does not establish physical target size. Adapt control sizes, spacing, labels and page count accordingly; see [target screens and touch usability](references/deck-format.md#target-screens-and-touch-usability).

Write the deck description for the person importing it, not for an implementer: plainly say what the deck is for and its intended device size, aspect ratio, and orientation (or clearly label an assumption). Keep control types, grid mechanics, binding names and other implementation detail out of that description. If it refers to a companion setup guide, include the stable URL to that guide; do not say merely "see the guide" or invent a URL. Keep technical setup detail in the guide or delivery notes. See [deck descriptions and companion guides](references/deck-format.md#deck-descriptions-and-companion-guides).

Read [the deck format](references/deck-format.md) before authoring. The important distinction is that `.deck` is a ZIP containing `<deck-id>/deck2.json` and resources under that same folder. Renaming a bare JSON file or placing JSON at the archive root does not create an importable package.

For a new panel, choose the grid and controls to suit the task. For an existing deck, unpack a copy and preserve unrelated controls, metadata, assets, identities, and opaque settings. Keep its deck ID for an intended update; importing that ID replaces that installed deck. A separate new deck needs fresh deck/page/control IDs and remapped navigation. Plugin-owned resource identities need MATRIC's own copy/export handling.

For a revision, retain the baseline and use `scripts/workflow_tool.py compare` before delivery. On appearance/layout-only requests, use `--presentation-only` and review any action, feedback, dependency, structural or unknown-field changes against the authorized scope. An existing baseline handover JSON also enables rechecking recorded input/applet fingerprints. The comparison identifies changes; it does not prove touch usability or live behavioral equivalence. See [revision comparison](references/workflow-reports.md#compare-a-revision).

The [portable validator](references/deck-format.md) accepts integer `Cols` and `Rows` from 1 through 200 independently. Respect lower limits on older targets. If the requested grouping cannot fit, revise the layout or split pages.

## Use actual MATRIC definitions

Run the helper relative to this skill directory; replace `python` with the environment's available Python 3 executable:

```text
python scripts/deck_tool.py catalog
python scripts/deck_tool.py catalog --control MCButton
python scripts/deck_tool.py catalog --action ActionHotkey
```

The catalog was exported from MATRIC's C# definitions, not inferred from screenshots. Inspect the entries needed for this task instead of loading the entire catalog. They provide exact type names, defaults, event names, allowed actions, enum encodings, and key codes. Use [action recipes](references/action-recipes.md) for semantic details the catalog cannot infer.

Prefer a native control that matches the interaction: a multi-position switch for a discrete selector, a rotary encoder for relative turning, and a rotary/slider for absolute input. Direct-selection buttons are appropriate when named choices or frequently used presets are easier to reach on the target screen; bind each choice to a verified command and, when available, actual-state feedback. Skin the native control with its own resources and verify its events and simulator/app feedback mapping; see [native selectors and rotary controls](references/action-recipes.md#native-selectors-and-rotary-controls).

When native controls cannot satisfactorily express a requested interaction or visualization, use the advanced [custom applet workflow](references/custom-applets.md). It covers original HTML/CSS/JavaScript applets, manifests, variables/events, responsive input handling, manifest-aware deck checks and separate `.mapl` packaging. Prefer native controls for ordinary buttons/sliders/rotaries, including when only their appearance needs changing. Do not install an applet into the live library to test generation.

Every applet authored must expose configurable `Padding` (nonnegative iframe CSS pixels) and `BackgroundColor` (a color parameter), with matching runtime defaults. Apply the padding inside the iframe edge, outside any proportional design scaling, and paint the entire iframe with the selected background color. Preserve these settings on partial parameter updates. See the applet reference for fitting and validation details.

Design every applet for a practical footprint in whole columns and rows, or make its UI responsive to the available rectangle. Prefer small minimum grid spans that fit ordinary decks; avoid large minimum footprints just to accommodate an arbitrary design canvas. State the intended proportions and minimum grid footprint in its usage guidance, leaving resizing to the user. A 3-column × 1-row design should also work when enlarged to 6×2. See [grid-friendly applet proportions](references/custom-applets.md#grid-friendly-proportions-and-footprints).

## Reuse installed visual templates first

Before creating new button or control artwork, inspect the user's installed MATRIC decks when their deck library is available. Honor a user-selected visual reference first. Otherwise, for ordinary decks, begin with **Default control templates**. For DCS, Microsoft Flight Simulator, X-Plane and other flight simulator related decks, inspect **Aviation button templates** first for its aviation-inspired skeuomorphic controls, then Default control templates. Identify them by deck title rather than a fixed folder ID. They are normally pre-installed, but a user may have removed them; their absence must never block authoring, validation, or packaging.

Also consider decks whose controls have no attached actions as potential design sources, regardless of title; inspect assets, bindings and other configuration before reuse. If a chosen source covers only some control types, create the missing types in the same visual language while preserving their native interaction and suitable geometry. The detailed reuse reference below covers candidate selection and extending partial design families.

When a suitable template exists, create a fresh target control from the catalog and transfer only its visual configuration and every resource required by its normal and active states. Do not inherit the template's actions, bindings, control ID, variables, or unrelated behavior; author the target interaction separately. Do not bundle or redistribute template-deck assets in this skill. For the detailed resource workflow and fallback rules, read [reusing installed control templates](references/deck-format.md#reusing-installed-control-templates).

Create a blank staged deck with:

```text
python scripts/deck_tool.py new --title "My panel" --cols 6 --rows 4 --output /path/to/staged-deck
```

Edit its `deck2.json`. In a Python authoring script, import `new_control` and `action` from `scripts/deck_tool.py` to clone runtime defaults with fresh control IDs and a readable appearance. The helpers build data; they do not execute actions. See `assets/starter/deck2.json` for a complete native example with navigation, hotkeys, text, and a bundled SVG background. Generate fresh IDs when adapting it into a new deck.

**All deck assets MUST be in the same folder as `deck2.json`. No subfolders are allowed: nested assets do not work correctly in MATRIC.** Reference images, audio and other deck resources by filename only, such as `button-off.png`, never `images/button-off.png`. When flattening an existing deck, resolve filename collisions explicitly and update every affected reference, including normal/active states and resource lists; do not overwrite assets silently. This rule concerns deck resources, not the internal layout of separately packaged applets.

For images or other assets selected dynamically by a control-property calculation, declare every possible file in `Config.AdditionalResources` and reference it through `resources["key"]`. MATRIC save cleanup cannot discover filenames embedded only in scripts, and copying may rename files. This requires the updated server/client feature; see [additional calculation resources](references/deck-format.md#additional-calculation-resources) for authoring, compatibility and a synthetic example. Keep all files beside `deck2.json`.

Prefer native colors/text/icons for simple panels; create original images when no suitable installed template exists or the user has requested a specific visual design. Grid dimensions and positions are cell counts, not pixels. In the inspected native renderer, TextSize is a percentage of the control's shorter dimension: `cellSize * min(Height, Width) * TextSize / 100`, not a font size in points. Recheck labels when changing control spans.

When combining icons and text make sure there is at least 0.5em of spacing between them, measured from the icon’s visible edge.

Keep controls self-contained as a general authoring rule, especially for inventories/templates users drag into other layouts. Put each control's identifying label, artwork, actions and feedback on that control, not on neighboring label widgets or page artwork. If an operation needs multiple controls, prefer components that remain independently understandable and functional when copied, and disclose any shared variables or separately installed applet dependencies. Intentional cockpit assemblies can share spatial context as described in [cockpit control groups and touch regions](references/deck-format.md#cockpit-control-groups-and-touch-regions); identify the complete assembly as the unit to copy. Copy all required controls and resources together; do not assume copying one component includes its neighbors.

Use the smallest practical row/column spans for each control, preserving necessary labels, state information and interaction. Especially in draggable inventories, avoid inflated footprints and empty decorative padding: a user can enlarge a compact source control, but cannot drop a 15×15 control onto a 10×10 deck. Size simple warning/caution indicators as compact indicators, not large cards by default. A large page budget is not a reason to enlarge its controls. Recheck text/artwork at the smaller spans; retain usable touch areas when authoring an operational layout.

Fonts are intentionally not packaged with decks, to avoid unlicensed redistribution of copyrighted fonts. Do not bundle font files or assume a specific system/custom font is available. Use MATRIC's default text font unless a font is important to reproducing a requested visual style, such as a seven-segment display. Recommend or use a non-standard font only from DaFont or Google Fonts, name it and give its permitted download link in the deck description, and explain that it must be installed separately in MATRIC's fonts folder. If its value is unclear, explain this plainly and ask whether the user agrees before using it. See [fonts and optional fidelity](references/deck-format.md#fonts-and-optional-fidelity).

Design for client scaling, not pixel-perfect composition. MATRIC adapts the page to the client's screen proportions; page backgrounds and controls do not share a guaranteed pixel coordinate system. Avoid painting labels, bezels, display cutouts or knob faces into a page background and positioning separate controls over them. Keep those visuals on the controls themselves (for example, button backgrounds or rotary dial images); use page backgrounds for plain color or non-alignment-dependent decoration. Matching Cols/Rows to a target screen does not guarantee exact registration. See [client scaling and backgrounds](references/deck-format.md#client-scaling-and-backgrounds).

Before placing individual controls, plan the functional groups, their relative proportions, common baselines and spacing. Keep interaction pairs aligned and related controls together; preserve characteristic key shapes instead of stretching them to fill gaps. Recompose after grid changes rather than assuming rounded scaled coordinates preserve the design. When suitable rendering is available, review the complete rendered panel against the reference separately from artwork quality and structural validation. Otherwise complete structural checks and identify rendered visual review as outstanding. See [layout composition review](references/deck-format.md#layout-composition-review).

Inspect the visual construction before changing a control's aspect ratio. Preserve proportions when background artwork contains shape-dependent geometry such as a keycap or bezel; texture-only images may tolerate stretching. Controls with no background image or only a solid color can generally change proportions freely, subject to label fit, internal elements and touch usability. Do not impose a fixed aspect ratio on every template. See [control resizing and artwork proportions](references/deck-format.md#control-resizing-and-artwork-proportions).

Use the user's workflow to prioritize the first page; discovered names identify functions, not how frequently the user needs them. Where semantics and feedback support it, consider one state-aware control instead of separate opposing commands. Preserve suitable template geometry unless a demonstrated layout need justifies changes. Fit labels deliberately, including explicit line breaks where useful; an approximate preview does not prove native text fits. See [workflow priorities and control economy](references/deck-format.md#workflow-priorities-and-control-economy).

Before delivering a new or revised illustrated deck, inspect its control resources for complete labels, bezels and state displays. When suitable rendering is available, also hide its page background and check that each control remains complete. Move any missing alignment-dependent artwork onto that control; merely documenting the limitation does not fix it. Do not assume a fixed-proportion rendering mode exists in the target client.

## Calculated control feedback

Use the [calculation context table](references/calculations.md) to choose the right parameters and return type for control properties, MCP arguments, HTTP requests and server variables.

For variable-driven text, colors, state or artwork, read [property bindings and automatic dependencies](references/deck-format.md#property-bindings-and-automatic-dependencies). Save the calculation's function body with an explicit `return`; it receives `value, variables, resources`. A calculation can omit `VariableName` and follow the variables it reads automatically; without a selected trigger, `value` is undefined. Provide explicit missing/stale states and keep display calculations separate from actions. Declare dynamically selected files in `Config.AdditionalResources`, reference them through `resources["key"]`, and package them beside `deck2.json`; see [additional calculation resources](references/deck-format.md#additional-calculation-resources) for examples and target-build requirements. Offline validation does not execute calculations or prove live feedback.

## MCP-backed controls

For application panels, check relevant existing MATRIC MCP connections with `python scripts/mcp_tool.py inventory` when local configuration is available. Read [MCP connections and tool actions](references/mcp.md) for private discovery, integration choice, exact tool schemas, typed arguments and returned-data feedback. Prefer verified configured capabilities when the integration choice is open; honor an explicit hotkey choice. Saved profiles do not establish live readiness or available tools. Use `ActionMcp` with a discovered tool contract and derive portable connection requirements with `mcp_tool.requirements`; keep local profiles and credentials outside decks. New action occurrences need independent identities. Tool calls run asynchronously and do not delay subsequent actions; feedback requires a verified returned-data contract. The helpers do not connect to servers or invoke tools.

## HTTP-backed controls and dashboards

For HTTP-backed controls and dashboards, read [HTTP requests and calculated parameters](references/action-recipes.md#http-requests-and-calculated-parameters). MATRIC can calculate request URLs, methods, headers and bodies from server variables and event data, execute the request on the PC, and publish response variables for native controls or applets. Check this native path before proposing browser fetch or a separate companion service; verify endpoint authentication and target-build support.

## OBS panels

When an OBS deck request leaves details unspecified, default to scene switching, microphone mute and active-scene feedback. Label scenes by name and color-code them; use subtle flat gradients with contrasting text and icons. Include OBS audio mixer controls on the scene-switching page for a tablet when space permits usable controls; otherwise put the mixer sliders on a separate page. Apply these defaults only to gaps in the request, preserving explicit user choices. See [OBS deck defaults](references/obs-discovery.md#default-obs-deck) for layout and feedback requirements.

When the task involves OBS collections, scenes, sources, groups, filters, transitions, or shortcuts, read [OBS discovery](references/obs-discovery.md). Prefer a live, read-only snapshot when OBS is running and its WebSocket endpoint is available. The bundled standard-library client authenticates through an environment variable or a private interactive prompt; keep credentials outside chat prompts, reports and deck files. Use saved collection files for offline discovery, inactive collections or saved keyboard bindings:

```text
python scripts/obs_live.py --url ws://127.0.0.1:4455 --output /path/to/obs-live.json
python scripts/obs_inventory.py /path/to/collection.json
python scripts/obs_inventory.py /path/to/basic/scenes --output /path/to/obs-inventory.json
```

Use the exact discovered names when configuring native OBS actions. Review snapshot warnings and scope before using the results: live discovery describes the active collection and default canvas at discovery time; hotkey identifiers are not keyboard bindings. Saved files describe saved configuration. Do not switch collections or start/stop outputs just to discover a setup. No MATRIC connection is required for discovery; native MATRIC OBS actions still need MATRIC's OBS integration to execute.

## Machinery controls and instruments

Present machinery, control panels, instruments, button boxes and their individual controls straight-on for a flat screen. Use a consistent frontal view across the design; avoid oblique/isometric views, foreshortening and mixed camera angles. Surface texture, highlights, shadows and bevels may convey material depth while faces remain frontal. Apply this as a general rule unless the user explicitly requests a different presentation.

When deck is intended to represent a specific real-life or game device like cockpit panels, search for and visually inspect real photographs or game screenshotsof the matching device before designing the artwork.

## Flight simulator panels

For cockpit decks in any flight simulator, follow [flight simulator cockpit authoring](references/flight-sim-cockpits.md). Honor the user's desired look and feel and any chosen reference deck; otherwise default to skeuomorphic aircraft controls. Establish the visual benchmark, render a representative control before extending a new visual family, and compare the assembled result against that benchmark independently of functional checks. Native controls and custom applets must share the chosen visual language. Missing simulator bindings do not justify unfinished artwork or a generic replacement UI.

For cockpit hardware in any flight simulator, read [cockpit control groups and touch regions](references/deck-format.md#cockpit-control-groups-and-touch-regions). Preserve useful local relationships such as directional switches, paired controls and display/selection keys while arranging the overall panel for the user's tasks. Plan each region that responds to an input separately from its visible artwork, keeping legends readable. For a directional assembly, inspect the full bounds of each native button, including transparent areas, and check that each direction can be selected without activating its neighbor on the intended device. Verify each component's input behavior and distinguish local press appearance from simulator feedback; appearance alone establishes neither.

## DCS cockpit panels

Choose each cockpit control's interaction from its verified hardware behavior before choosing a MATRIC type. A rotary knob with finite maintained positions is a multi-position selector, even when DCS-BIOS exposes INC/DEC or a 0..65535 range. Read [DCS control classification and detent mapping](references/dcs-bios.md#control-classification-and-detent-mapping) before authoring switches or rotaries; record the detents, command/feedback mapping and evidence, and review the chosen native control against them. When implementation is ambiguous, search online for the matching aircraft instrument reference; if that does not resolve it, ask the user before choosing the interaction. Missing mappings or a native position-count limit do not justify silently substituting an encoder.

Before choosing DCS input integration, establish whether the user wants keyboard input or DBMM/DCS-BIOS commands and feedback, using the request and available context. Check available installation/configuration evidence for the chosen path; do not assume DBMM or DCS-BIOS is installed. If prerequisites are missing or unverified, disclose that and establish whether the user wants a deck requiring setup or an alternative input approach. An earlier explicit choice authorizes offline authoring with disclosed setup requirements. Do not claim readiness from deck validation alone. See [DCS setup and integration choice](references/dcs-bios.md#establish-the-aircraft-and-setup).

For Digital Combat Simulator decks with two-way DCS-BIOS-MATRIC-Middleware (DBMM) integration, read [the DCS workflow](references/dcs-bios.md). Inspect the user's installed aircraft JSON and aliases with `scripts/dcs_bios.py inventory`; use `check` to audit commands and feedback dependencies. Do not guess aircraft identifiers, switch semantics, seat variants or live values. DBMM sends commands through `DCS_INPUT_COMMAND` and publishes telemetry as `dcs_<identifier>`. Initialize the command mailbox empty; keep simulator state separate from persistent user variables. The deck description must state that DBMM with DCS-BIOS is required and include the prescribed DBMM and DCS-BIOS release URLs.

The DCS reference covers setup, momentary commands, switch/slider mapping, feedback transforms, required exported variables and live acceptance. `scripts/dcs_bios.py example --output /path/to/dcs-training` produces a synthetic training deck, not a real aircraft panel. Existing DBMM decks are evidence to inspect; preserve their assets and do not copy stale commands or unknown mappings into new work. Keep aircraft definitions and real user decks outside the distributed skill.

DCS-BIOS definitions and input mappings establish behavior, not appearance. When depicting cockpit hardware, default to realistic materials and textures in a consistent straight-on view unless the user requests another style or presentation. Keep these visuals on individual controls and prioritize the user's workflow, readable labels and touch usability. Read [cockpit photographic references and flat-screen presentation](references/deck-format.md#cockpit-photographic-references-and-flat-screen-presentation).

Use [cockpit layout and reference-deck lessons](references/dcs-bios.md#cockpit-layout-and-reference-decks) when adapting an existing panel or learning from a user example. Prioritize touch usability and the user's workflow; reproducing the physical cockpit layout is optional. A tablet lacks physical controls' tactile cues and is often much smaller than the cockpit panel. Group frequently used functions together even when scattered around the real cockpit, especially for vintage aircraft with limited HOTAS. On layout-only revisions, compare commands, event assignments and feedback dependencies with the baseline rather than treating structural validation as proof that behavior was preserved.

## Star Citizen panels

MATRIC is verified to work with the [StarDeck plugin](https://github.com/cig-oss/sc-stardeck-plugin), providing two-way Star Citizen integration: game commands and live game-state displays. For Star Citizen requests, read [StarDeck setup and authoring](references/star-deck.md) before choosing bindings. Prefer this integration for supported functions, particularly state-aware switches and instruments; honor an explicit keyboard/vJoy choice. Check the user's game build/channel, telemetry setup and compatible plugin installation, and disclose any remaining setup when authoring offline. Use verified plugin actions/settings and plugin-rendered feedback; do not infer actual state from local toggles or invent telemetry variables. Retain the [input-profile workflow](references/inputs/starcitizen.md) for user-selected keyboard/vJoy panels and functions the plugin does not cover.

## Application input discovery

For decks that send keyboard or virtual-joystick input to an application, read [application input discovery and MATRIC mapping](references/application-inputs.md). Use the shared discovery/inventory interface and the relevant application-format reference listed there. Confirm the selected configuration and preserve action identifiers, contexts, alternatives, modifiers, timing, axis settings and device identities regardless of genre. Unknown mappings stay unresolved rather than inheriting remembered defaults.

If the target application has no reference, research its configuration files, binding exports or read-only discovery interfaces through official documentation and internet search, and inspect relevant local files when available. Verify the method against the user's application version and actual assignments; the existing recipes are starting points, not a limit on authoring. Follow [applications without a recipe](references/application-inputs.md#applications-without-a-recipe) before treating discovery as unavailable.

Map reviewed inputs to compatible native MATRIC actions. Confirm actual vJoy device correspondence and capabilities before translating controller inputs. Discovering saved bindings does not establish live application state or feedback. Deliver required rebinding/setup instructions and distinguish offline checks from acceptance in the target application. Readers currently cover MSFS, X-Plane, Star Citizen, Elite Dangerous, ETS2, Farming Simulator, iRacing, ACC and KSP 1; their format-specific exclusions remain documented in the shared guide's linked references.

## Validate and package

```text
python scripts/deck_tool.py validate /path/to/staged-deck
python scripts/deck_tool.py pack /path/to/staged-deck --output /path/to/MyPanel.deck
python scripts/deck_tool.py validate /path/to/MyPanel.deck
```

Resolve errors. Review warnings such as intentional overlaps and separately installed dependencies. Validation checks structure, known field types/enums, control/event/action compatibility, bounds, IDs, navigation, and native image/audio resources. It cannot prove a shortcut's meaning, a target app's availability, live OBS state, opaque plugin settings, or the appearance on every device. Do not describe static validation as an end-to-end application test.

The packager refuses to overwrite an existing archive. Use a new filename for a revision. To edit an exported deck:

```text
python scripts/deck_tool.py unpack /path/to/Input.deck --output /path/to/working-copy
```

When suitable rendering is available, review illustrated layouts at the target proportions and a differing aspect ratio. Identify static previews as approximations and distinguish an offline layout model from an actual MATRIC-client capture; a rendered MATRIC-client preview is stronger evidence when the actual client renderer is available. If rendering is unavailable, complete structural validation, deliver the package and identify rendered visual review as outstanding. Do not make editor operation or an unavailable preview tool a prerequisite for producing the package.

Deliver the `.deck` package and editable source/assets, with brief import and setup instructions. Identify unresolved bindings and external dependencies. Import through MATRIC's existing deck-import workflow; installing a skill does not install the generated deck. Do not place files directly in a live library or activate controls merely to test generation.

Generate a handover for the final package with `scripts/workflow_tool.py handover`, including relevant setup JSON, profile sources and applet packages. Keep the readable report and JSON outside the staged deck so they are not bundled as deck resources. Record precise control purposes, input sources, unresolved work and actual review findings through the [handover evidence format](references/workflow-reports.md#deliver-a-handover). Structural checks, visual review, native import, physical-device checks and live application tests remain separate; missing evidence is not a pass. Do not copy illustrative evidence claims into a delivery. Preserve the JSON as a baseline for later source/revision checks.

Write reports, review notes and the chat summary for the person using the deck. Use short, direct wording such as "The deck files passed their checks," "Not checked here yet" and "Try it in MATRIC next." Give a useful next step for unfinished work. Keep missing check notes distinct from a failed test, and identify checks shared through review notes. Avoid legal-sounding phrases such as "no recorded evidence" or "does not establish compatibility." Keep IDs, hashes and field paths in technical details or the JSON report unless they help explain a specific problem. See [report wording](references/workflow-reports.md#write-for-the-person-using-the-deck).

## Compatibility

The bundled `references/catalog.json` identifies the Desktop build (`matric_version`), deck format, source commit and assembly hash. Production availability and the minimum version for a feature require separate evidence. For newer fields or types, use a skill with a catalog verified against the target build. Maintainers can refresh it with `tools/refresh-matric-catalog.ps1` in the skill repository.

Stream Deck plugin support remains experimental. StarDeck is a verified integration option; its [workflow](references/star-deck.md) bounds authoring and remaining checks without extending general plugin compatibility. Preserve existing opaque configurations when applicable, and use known tested examples or the verified StarDeck schemas for new bindings. DRM-protected plugins, Elgato action/profile import/export, profile switching/deep links, continuous slider mappings and touch-strip support are outside the supported Stream Deck scope. Plugin packages, credentials, custom applets, custom fonts, and machine-specific applications are not automatically made portable by a `.deck` archive.
