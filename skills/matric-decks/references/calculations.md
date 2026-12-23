# Calculation contexts

Save the JavaScript **function body** with an explicit `return`. Choose the signature by the field being edited, even when several fields share a calculation editor.

| Field | Parameters | When it runs and what to return |
| --- | --- | --- |
| [Control property `Transform`](deck-format.md#property-bindings-and-automatic-dependencies) | `value, variables, resources` | On client initialization and dependency changes, return one display property. With no trigger variable, `value` is undefined. |
| [MCP argument `Calculation`](mcp.md#arguments-and-calculations) | `value, variables, eventData` | On an accepted action event, return typed argument data. MATRIC supplies `eventData.value` when present, otherwise the event payload. |
| [HTTP `CalculateRequestFunction`](action-recipes.md#http-requests-and-calculated-parameters) | `request, variables, eventData` | On action activation, return the prepared request. |
| Set variable `VariableCalculateValueFunction` | `value, variables, eventData` | On action activation, `value` holds the target variable's previous value. Return its new value. |

Only the control property receives the read-only [resource map](deck-format.md#additional-calculation-resources). Declare every candidate in `Config.AdditionalResources` and package the files beside `deck2.json`. For example, with registered aliases `on`, `off` and `unknown`, this display transform preserves an unavailable state.

```javascript
const state = variables['lamp_on'];
return resources[state === true ? 'on' : state === false ? 'off' : 'unknown'];
```

A dependency change can refresh the display. Sending an HTTP request or invoking an MCP tool requires a separate action. Changing an action's input snapshot does not write server variables.

Use the editor's calculation **Test** with false, zero, null, missing values and representative JSON objects. Check the returned type. For example, an MCP Boolean requires `return true;` or `return false;` without quotes. Returning `undefined` omits an argument only with `OnMissing=Omit`. A returned null must satisfy the tool schema. **Run test** on an MCP tool invokes it and requires authorization.

The offline helpers do not execute JavaScript. [Check the target Desktop version](workflow-reports.md#check-the-matric-desktop-version) and verify client support for the requested behavior. Execution limits and test facilities vary by context.
