# Pinky

- `custom.pinky` connects Muse to the Pinky gateway on the user's laptop, which drives the user's Android tablet (iPA2556). Pinky enforces approvals itself, and the user watches, approves risky steps and can take over at any time.

- The working route is a stdio bridge that lives on the laptop at `F:\AI\pinky_bridge\` and is driven from this VM over SSH. The registered HTTP route with the vault token is set up but unreachable from this VM, as the Limits section explains.

- Helpers live in `~/workspace/custom-connectors/custom.pinky/bin/`. `client.py` is the Streamable HTTP client for the registered route and is not used by the working bridge.

## Connect

- The connection was registered with `credentials.request_api_access` and these details:

```json
{
  "provider": "pinky",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["tian.tail9b2d09.ts.net"]
}
```

- The HTTP endpoint is `https://tian.tail9b2d09.ts.net/mcp`, served by `tailscale serve --bg 7465` on the laptop proxying to Pinky at `127.0.0.1:7465`. The user enabled Tailscale Serve on the tailnet once on 2026-12-06, and the serve config survives laptop restarts.

- Prove access with a harmless read through the bridge before the first change in a conversation. The bridge equivalent of `list-tools` and one read-only call are under Operations.

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Drive the bridge over SSH

- Reach the laptop with the Tailscale SSH route below. Verify the host key fingerprint `SHA256:wGniwY6PQfi+9aNZ6xmmiWGUlnDVcTrbrlojIf+2UjU` before real use whenever the known hosts file is rebuilt.

```text
ssh -o ProxyCommand="socat - PROXY:hatch-egress-proxy:%h:%p,proxyport=3130" -o UserKnownHostsFile=/tmp/kh_pinky -i ~/.ssh/id_ed25519 <windows-user>@<tailnet-ip>
```

- Prepare one call per run. Write the call spec as one JSON object with `name` and `arguments`, copy it and a matching `bridge_run.cmd` to `F:\AI\pinky_bridge\` with scp, then start the scheduled task and read `result.json` afterwards:

```text
schtasks /run /tn MusePinkyBridge
```

- The task `MusePinkyBridge` runs in the user's interactive session at Highest, because Pinky's approval popups need that session and detached children die when an SSH session closes. It runs `bridge_run.cmd`, which calls `F:\AI\pinky_bridge\bridge.py` with the full Python path `C:\Users\<windows-user>\AppData\Local\Python\pythoncore-3.14-64\python.exe`.

- Read the outcome from `F:\AI\pinky_bridge\result.json`. The file holds the initialize result, the call result and a server stderr tail, and the bridge writes it before printing anything.

- Run multi-step work with the sequence bridge instead. `F:\AI\pinky_bridge\bridge_seq.py` takes a JSON file holding a list of calls and runs them all inside one session, writing every result to `F:\AI\pinky_bridge\result_seq.json`. Point `bridge_run.cmd` at it the same way.

- Treat each bridge invocation as one session. A session holds its phone only while its process runs, so a later invocation finds no phone connected. Put `phone_connect` and every step that needs it in the same sequence file.

- Pass `own_screen: true` to `phone_connect` when the task is about the phone's own screen, such as going to the home screen. Without it the task runs on a background display that starts empty and has no home screen.

## Operations

- List the tools. Set `bridge_run.cmd` to run `bridge.py list`, start the task and read the `tools` array in `result.json`. Verified on 2026-12-06 with 27 tools returned.

- The verified tool names are phone_app, phone_apps, phone_batch, phone_connect, phone_device, phone_drag, phone_files, phone_handoff, phone_key, phone_launch, phone_logs, phone_observe, phone_pinch, phone_read_list, phone_release, phone_request_approval, phone_swipe, phone_tap, phone_task_cancel, phone_task_list, phone_task_run, phone_task_status, phone_task_steer, phone_task_wait, phone_traffic, phone_type and phone_wait_for.

- Call one tool. Set the spec file to `{"name": "<tool>", "arguments": {...}}` and `bridge_run.cmd` to run `bridge.py call <spec file>`, then start the task and read `call_result` in `result.json`. One invocation makes one call, and each call re-runs initialize first.

- Start phone work with `phone_connect` and a one-line task name the user sees. Actions return the new screen or only what changed, so reach for `phone_observe` only when no fresh screen came back.

- Treat a result of `approval_pending` as the user deciding. Repeat the same call with the returned `approval_id` instead of starting over. Treat `uncertain` as possibly done, observe before anything else, and never repeat the step blindly.

- The read-only call `phone_task_list` with empty arguments is verified. It returned `settled` with a report that no tasks were handed to Pinky in the last day. Every other tool is untested so far.

## Recover from errors

- A bridge task that sits in state Queued and produces no output files means the scheduled task defaults blocked the start. The task is registered with AllowStartIfOnBatteries, DontStopIfGoingOnBatteries and StartWhenAvailable, so re-register it with those settings if it is ever recreated.

- A GBK console crash on the laptop happens after `result.json` is written and is harmless. The bridge writes UTF-8 bytes to stdout, so read `result.json` and ignore console encoding noise in `run_out.txt` and `run_err.txt`.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- The bridge works only while the laptop is on, awake and signed in, with Pinky open and the tablet connected to Pinky.

- The registered HTTP route does not work from this VM today. The egress proxy that swaps credential surrogates cannot reach the tailnet origin and drops the request after the TLS handshake, and the Tailscale proxy that reaches the laptop does not swap surrogates, so Pinky answers 401 to a surrogate there. The token stays in the vault for the day that routing changes, and `bin/client.py` is ready for it.

- Pinky itself blocks banking, wallet and password apps and holds payments and other risky steps for the user's click. No setting in this connector widens that.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
