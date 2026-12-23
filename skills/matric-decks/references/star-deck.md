# Star Citizen through StarDeck

MATRIC is verified to work with [CIG's StarDeck plugin](https://github.com/cig-oss/sc-stardeck-plugin). Prefer it for Star Citizen functions it supports: controls can send game actions and show actual game state without depending on keyboard assignments. Honor the user's chosen integration. Use the [Star Citizen input-profile reference](inputs/starcitizen.md) for keyboard/vJoy controls, including uncovered functions; those mappings alone provide no feedback.

The MATRIC compatibility statement comes from maintainer verification. The plugin contract below was inspected at upstream commit [`8e7c47f9f8834e31eb4363d9aff0d7fbd1ffc78b`](https://github.com/cig-oss/sc-stardeck-plugin/tree/8e7c47f9f8834e31eb4363d9aff0d7fbd1ffc78b), whose generated manifest snapshot declares version `1.0.1.0`. This is source/schema evidence, not a live test of the user's installation or a promise that every StarDeck feature works in MATRIC. Check the installed version's manifest and settings schemas, or a tested MATRIC binding, before applying version-specific settings. Offline authoring can use the pinned schemas with that version/setup requirement disclosed.

## Establish the setup

Confirm the selected Star Citizen build and channel (LIVE/PTU/etc.), a game build with the telemetry service, and a compatible StarDeck installation in MATRIC's Stream Deck plugin host. Use MATRIC's plugin manager and configuration inspector for installation/settings when available. Upstream instructions describe the Elgato host; its app version, profile and AI/MCP instructions are not a MATRIC installation recipe. Do not require Elgato profile import, a Stream Deck MCP server or a separate telemetry bridge for this path.

The [upstream setup instructions](https://github.com/cig-oss/sc-stardeck-plugin/blob/8e7c47f9f8834e31eb4363d9aff0d7fbd1ffc78b/README.md#requirements) require these entries in the selected game's installation-folder `user.cfg`:

```text
server.game.telemetry.enabled = 1
server.game.telemetry.trigger.actions.enabled = 1
```

The first enables telemetry; the second permits game actions. Present missing setup to the user; authoring a deck does not authorize changing their game configuration. StarDeck normally reads the telemetry passphrase from the game profile. If manual configuration is needed, the user copies it from **Options > Comms** into **Global Plugin Settings** in the plugin inspector. Keep passphrases and other private global settings outside deck files, scripts, reports and chat. Keep the connection local to the game PC. The plugin, its global settings and game configuration are separate dependencies and do not travel inside a `.deck`.

For source-backed authoring, inspect the installed manifest and its referenced settings schemas. The upstream [manifest snapshot](https://github.com/cig-oss/sc-stardeck-plugin/blob/8e7c47f9f8834e31eb4363d9aff0d7fbd1ffc78b/xtask/tests/snapshots/manifest.json) and [settings-schema snapshots](https://github.com/cig-oss/sc-stardeck-plugin/tree/8e7c47f9f8834e31eb4363d9aff0d7fbd1ffc78b/xtask/tests/snapshots/assistant) provide offline evidence. Read only the actions needed for the panel. `actions.toml` describes offered commands, but the plugin also obtains the running game's accepted action list through `ListTriggerableActions`; a source entry does not guarantee availability in every build, ship, seat or mode. Do not infer direct game actions from XML rebind names.

## Choose controls and feedback

StarDeck supplies Trigger Action, State Toggle, Gauge, Annunciator, Boost, Flight Instrument, Master Mode, Operator Mode, Quantum Drive, Ship Status, Pilot, Mission, Navigation and Game keys. Prefer State Toggle when one control should both change and display a supported system state. Gauges and warning keys can show live values such as speed, fuel, shields and warning lamps. Choose the supported action and settings for the requested function rather than pairing a guessed hotkey with a simulated indicator.

For ordinary keys, use a native MATRIC button with `ActionStreamDeckContainer` and controller `Keypad`. The plugin supplies its runtime image/title/state through MATRIC's host. Even a display-only plugin key needs its configured plugin-action occurrence for the host to create the display; leaving an unbound button does not create a gauge. Inspect optional press behavior before calling a key display-only. Keep local `Toggle` and `AutoRepeat` off unless a verified interaction specifically requires them, and avoid sending the same command through both a plugin action and a hotkey.

Do not invent `sc_*`/`stardeck_*` server variables or assume plugin telemetry is exposed as native MATRIC variables. Native calculated labels or custom applets need a separately verified variable/API contract. Plugin-rendered feedback is the supported starting point here. Preserve OFFLINE and STALE indications; a remembered value is not current game state. Turn **Demo mode / Fake data** off before checking real feedback. A useful acceptance check changes a system in the game and confirms that the deck follows without a deck press.

## Author verified bindings

Inspect the bundled MATRIC action definition:

```text
python scripts/deck_tool.py catalog --action ActionStreamDeckContainer
```

The pinned plugin UUID is `com.cloudimperiumgames.stardeck`. These compact examples use verified upstream settings; the action UUID is that prefix followed by the suffix shown:

| Purpose | Action suffix | Controller | Settings example |
| --- | --- | --- | --- |
| Landing gear command with actual-state display | `.state-toggle` | `Keypad` | `{"field_id": "gear"}` |
| Speed gauge | `.gauge` | `Keypad` | `{"field_id": "speed", "visual": "tape"}` |
| A game command selected from the verified action list | `.trigger` | `Keypad` | `action_name` must name an accepted game action |

For example, from a Python authoring script with the skill's `scripts` directory on its import path:

```python
from deck_tool import action, new_control

gear = new_control("MCButton", "", 0, 0)
gear["ControlEvents"] = [{"Name": "press", "Actions": [
    action("ActionStreamDeckContainer",
           StreamDeckPluginUUID="com.cloudimperiumgames.stardeck",
           StreamDeckActionUUID="com.cloudimperiumgames.stardeck.state-toggle",
           StreamDeckController="Keypad",
           StreamDeckActionSettings={"field_id": "gear"})
]}]
```

The helper supplies a fresh `StreamDeckInstanceId`. This fragment belongs in a staged deck created through the normal authoring workflow; it does not install or invoke the plugin. The action requires implicit release; do not duplicate it onto a release event merely to emulate a key-up. Follow the verified interaction when explicit holds or other events are needed. Keep opaque settings and declared resources when revising an existing occurrence. For a resource-bearing copy, a fresh ID alone is insufficient: use MATRIC's resource-aware copy/export handling as described in [plugin action recipes](action-recipes.md#experimental-stream-deck-plugins).

## Compatibility, delivery and acceptance

General Stream Deck support in this skill remains experimental. StarDeck verification does not remove exclusions for DRM-protected plugins, Elgato action/profile import/export, profile switching/deep links, continuous slider mappings or touch-strip support. In particular, StarDeck's Profile Navigation keys and automatic Elgato profile/page switching are not MATRIC deck navigation; use native MATRIC page actions. Upstream Stream Deck + dial/touch-strip examples do not establish MATRIC support. Consider relative encoder actions only after verifying the target's controller/event mapping; do not convert them to absolute sliders.

Validate and package through the normal deck workflow. The generic setup report can check the portable payload (`setup --target desktop`), and the game target can inspect any fallback XML mappings. Neither target discovers or tests StarDeck, telemetry, authentication or command availability. The handover identifies a generic plugin dependency; add precise control purposes and StarDeck setup/feedback notes using the [handover evidence format](workflow-reports.md#deliver-a-handover). Do not use an unrelated confirmation flag as a StarDeck readiness check.

State that the deck requires StarDeck in MATRIC and telemetry enabled in the selected game build; include the [StarDeck setup link](https://github.com/cig-oss/sc-stardeck-plugin#requirements). List any keyboard/vJoy fallback separately. Do not bundle the plugin, game assets, credentials or user configuration with the skill or deck.

Static checks cover the MATRIC container and deck structure, not opaque plugin settings or live behavior. Record native import, target-device display, real telemetry changes, command press/release, and disconnect/reconnect behavior separately when actually tested. Live command checks require the user's authorization; do not activate controls merely to validate authoring. If the game/plugin is unavailable, deliver the offline package with remaining setup and acceptance steps clearly identified.
