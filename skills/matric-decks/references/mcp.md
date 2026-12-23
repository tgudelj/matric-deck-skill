# Native MCP connections and tool actions

Use MATRIC's native MCP client to build controls around discovered tools. Confirm that the target MATRIC build supports the cataloged MCP action and the required client features. A portable deck describes a tool call and its connection requirement; the user's MATRIC Desktop owns the local connection, authentication and execution. This workflow does not depend on a version-checking helper or a production-update feed.

## Discover and establish local setup

For an application-control request, inspect existing local MCP setup before selecting hotkeys or proposing a new bridge:

```text
python scripts/mcp_tool.py inventory
python scripts/mcp_tool.py inventory --config /path/to/MATRIC/config/mcp.json
```

The helper resolves the Windows Documents known folder, including redirection, and reads only the saved settings file. It returns whitelisted profile identity/name/transport/enabled/authentication-mode metadata and HTTP endpoints without user information, query strings or fragments. It never returns tokens/ciphertext, environment overrides, executable paths/arguments, OAuth records or private deck mappings. Do not dump mcp.json or decrypt its protected settings into chat, decks or reports. Keep inventory output local; it is user-specific configuration, not a distributable fixture. Missing settings do not prove MCP is unavailable, particularly on a different host; ask for the correct path or use MATRIC's UI when necessary.

Match the application against saved profile names and endpoint evidence, and inspect relevant existing deck ToolSchemaSnapshots read-only when available. For example, a configured NVIDIA App/overlay service is a reason to investigate native MCP tools and feedback before assuming the request requires keyboard shortcuts. Do not guess tool names or current recording/replay status from the profile name, port or a saved snapshot. Enabled settings do not prove the service is connected or the app is ready. Discover current tools through MATRIC's existing connection UI or an authorized MCP discovery client; avoid altering connection settings merely for discovery. Manual/OAuth authentication belongs to MATRIC and must not be bypassed by decrypting its credentials.

If the user has not selected an integration and both routes are useful, present the discovered option: "I found a configured MCP connection for this app. Would you prefer a simple hotkey deck or an enhanced deck with MCP commands and live state feedback?" Ask once as an optional preference, continue independent discovery/design, and honor the answer. If left open, prefer verified native MCP tools. Explain any missing feedback, polling or unsupported-command gaps. Existing local configuration should not trigger instructions to configure the same service again. A user who explicitly requested hotkeys already chose that route.

In MATRIC Settings → MCP Connections, configure a named local profile and connect/discover its tools. Streamable HTTP and stdio are supported. HTTP authentication offers automatic browser OAuth sign-in, manual bearer token or no authentication. Credentials remain protected in MATRIC's local settings. Browser sign-in is an explicit setup action; ordinary controls do not open login windows. Remote plain HTTP needs explicit local allowance; prefer HTTPS.

Stdio uses an explicitly installed absolute `.exe` path with separate arguments, working directory and optional protected environment overrides. For a Node server, configure node.exe and the script as an argument. No implicit package installation or shell command is required by the deck. Profiles use a restricted default environment plus explicit overrides. A `.deck` does not carry a profile's endpoint, executable, arguments, token, OAuth registration or environment secrets.

Obtain the tool's exact name, inputSchema and outputSchema when present, using MATRIC discovery or another authorized MCP discovery client for the same server. Preserve the complete selected tool object as ToolSchemaSnapshot. Discovery alone does not authorize calling a tool. Keep real endpoints, credentials and private server responses outside distributed examples. If no real schema is available, deliver an explicitly unfinished binding or a synthetic teaching example rather than inventing a working tool.

After import, map each deck ConnectionKey to a suitable local profile in the action editor. Mapping is explicit and scoped to the installed deck/resource revision; imported or replaced decks can need mapping again. A requirement name is a human description, not a local profile ID. Tool contract changes require discovery and review in the editor before execution.

## Author the action and requirements

Inspect `python scripts/deck_tool.py catalog --action ActionMcp`. In a Python authoring script:

```python
from deck_tool import action
from mcp_tool import requirements

call = action('ActionMcp', ConnectionKey='studio-service',
              ConnectionName='Studio service', ToolName=discovered_tool['name'],
              ToolSchemaSnapshot=discovered_tool, Arguments={})
deck['McpConnectionRequirements'] = requirements([call])
```

Arguments must satisfy that actual tool schema; `{}` is suitable only when no required arguments are missing. When deriving requirements for a whole deck, pass every MCP action. `requirements` emits sorted `{Key, Name, Tools}` entries using no machine-specific settings. Do not store profiles or credentials in requirements. Each action occurrence has its own GUID McpInstanceId; the action helper generates one rather than reusing a catalog template identity.

Native event compatibility comes from the catalog: button press/release, switch changes, value changes and encoder steps are supported. An applet needs an event permitting runtime ActionId `ActionMcp`, along with a documented compatible payload. Bind one intended activation, avoiding duplicate press/release calls. The action runs on the PC in the background; subsequent MATRIC actions start immediately. There is no wait-for-result action pipeline.

## Arguments and calculations

`Arguments` contains fixed JSON values. `ArgumentBindings` overrides named destinations using RFC 6901 JSON Pointers, for example `/level`, `/device/enabled`, or `/items/0/value`. Escape `~` as `~0` and `/` as `~1`. Array destinations must already exist. Targets must be distinct and nonoverlapping; missing parent objects can be created, but arrays are not grown automatically.

| Source | Input |
| --- | --- |
| EventData | Activating event payload, selected by SourcePointer; default `/value` |
| Variable | Current named server variable and optional SourcePointer |
| Context | `eventName` / `clientId` through SourcePointer |
| Calculated | Function body using `value, variables, eventData` |

For a tool whose actual schema requires numeric `level` from 0 through 1, a slider can use:

```json
{"TargetPointer":"/level","Source":"Calculated","ExpectedType":"number","OnMissing":"Fail",
 "Calculation":"return Math.max(0, Math.min(100, Number(value))) / 100;"}
```

ExpectedType is number, integer, boolean, string, object, array, null or any, with no string/number/Boolean coercion. OnMissing is Fail or Omit; Omit removes an object property, not an array element. Explicit null is not missing. Optional Scale maps finite increasing InputMin/InputMax to OutputMin/OutputMax, Clamp bounds that mapping, and RoundDigits accepts 0..10.

Save `Calculation` as a function body with an explicit `return`. Its parameters are `value, variables, eventData`; `value` is `eventData.value` when present, otherwise the event payload. It runs only for an accepted action activation and returns typed argument data. These are different inputs and timing from [control-property calculations](deck-format.md#property-bindings-and-automatic-dependencies); MCP argument calculations do not receive the control's `resources` map or automatically invoke tools when variables change. Test Boolean results with `return true;` / `return false;`, numeric zero, null and missing values. Returning undefined omits the argument only with OnMissing=Omit. Verify server-side calculation capabilities and limits against the target implementation rather than assuming client property-calculation behavior.

In the editor, `(x)` opens the calculation editor. Test evaluates one function and Preview arguments validates the complete prepared request without invoking a tool. Run test **does invoke the selected tool**; use it only when that specific operation is authorized. Read-only annotations are advisory, not proof of a tool's effects.

## Sending commands

| DispatchPolicy | Behavior / appropriate use |
| --- | --- |
| IgnoreWhileBusy | Ignore extra input until the current call completes; default for discrete controls |
| Ordered | Each accepted command waits its turn; preserve discrete steps and transitions |
| LatestValue | Replace waiting intermediate values with the newest; suitable for live absolute sliders |

Defaults: MinIntervalMs=200, CallTimeoutMs=30000, QueueMaxAgeMs=5000. Supported ranges are 100..60000, 1000..600000 and 100..60000 respectively. These are saved milliseconds even when editor fields display seconds. LatestValue cannot preserve an auto-reset slider/rotary's transitions; use Ordered with SendValueAfterInteractionEnd enabled for that case. Queues are bounded and expire old input; a burst is not guaranteed to execute every event.

Navigation, disconnection and changed/deleted action configurations can cancel queued/in-flight work. A timeout after dispatch can leave the external outcome unknown; cancellation does not guarantee rollback. Failed commands are not automatically replayed. Later deliberate inputs can proceed after failure; there is no action suspension/Resume requirement.

## Publishing results and feedback

New actions create no server variables unless publication is enabled. PublishText publishes joined text content as STRING; PublishStructuredData publishes structuredContent as JSONOBJECT. Without custom names, outputs use `mcp_d<deck-guid-N>_a<instance-guid-N>_text` or `_data`. TextVariableName / StructuredDataVariableName override those defaults. Names accept 1..200 letters/digits/underscores starting with a letter or underscore.

Outputs are runtime-owned and read-only to ordinary Set variable actions or integrations. Do not pre-create them in ReferencedUserVariables. Multiple MCP actions can share a custom name when their output types match: the last completed call supplies the value. Starting or queueing a call does not overwrite a shared value; a failed completed call clears unavailable output. Removing one producer retains a shared variable until its last producer is removed. Ordinary user variables and incompatible output types cause conflicts.

Use a property calculation to select fields from structured output, or send the selected variable to an applet. Handle no result, null, optional fields and stale data explicitly. A returned object proves only the server's reported data. No implicit polling schedule is provided by ActionMcp. Do not emit tool calls automatically in response to result changes.

Do not invent `_status`, `_busy`, `_success` or `_result` diagnostic variables: automatic diagnostic publications were removed. Saved legacy ResultMappings remain supported for preservation, but current authoring normally publishes text/data and calculates selected fields. Explicit Test results are separate from normal control feedback.

When cloning, regenerate the deck/action identities and remap generated output references. Native copy/Save As handles typed VariableName references; arbitrary JavaScript strings and literal arguments are not rewritten. Audit functions containing generated names. Explicit custom output names survive copying and intentionally share compatible values; rename them when independent state is wanted.

## Offline example and acceptance

```text
python scripts/mcp_tool.py example --output /path/to/mcp-teaching
python scripts/deck_tool.py validate /path/to/mcp-teaching/deck
python scripts/deck_tool.py pack /path/to/mcp-teaching/deck --output /path/to/Teaching.deck
```

This creates an original synthetic status/level panel and mock tool snapshots. It requires a teaching server implementing those mock tools and explicit local mapping; it is not a ready NVIDIA/Home Assistant integration. For a real integration, discover exact contracts and application identifiers. A successful status-only query does not prove capture, lighting or other mutating commands work.

The standard-library helper checks action identities, requirements, pointers, policies, timing bounds, basic fixed argument types/required fields, output names and known collisions. It never connects, signs in or calls a tool. It does not execute JavaScript or implement complete JSON Schema validation; native Preview arguments applies the actual schema. Keep synthetic authoring tests, isolated native import and authorized live server/device acceptance distinct.

Current limits: legacy HTTP/SSE-only transport, MCP resources/prompts, sampling, elicitation, task workflows, wait-for-result sequencing and rich media rendering are outside this native tool-action scope.
