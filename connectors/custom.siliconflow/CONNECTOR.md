# Siliconflow

- `custom.siliconflow` connects Muse to SiliconFlow (硅基流动) through its OpenAI-compatible REST API. It authenticates with the registered `api_key` credential and calls only `api.siliconflow.cn`.

- The helper lives at `~/workspace/custom-connectors/custom.siliconflow/bin/sf.py`. It lists models and runs one-shot chat completions.

- The user created the key on SiliconFlow for use in SillyTavern and added a second key for Muse on 2026-12-05. Keys from the China site cloud.siliconflow.cn work only against api.siliconflow.cn, never the .com site.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "siliconflow",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.siliconflow.cn"]
}
```

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.siliconflow/bin/sf.py models DeepSeek
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List models

- List every model the account can call, or pass a substring to filter by model family. This reads data and changes nothing.

```text
python3 ~/workspace/custom-connectors/custom.siliconflow/bin/sf.py models
python3 ~/workspace/custom-connectors/custom.siliconflow/bin/sf.py models DeepSeek
```

- The command prints one model id per line and the match count on stderr. Verified on 2026-12-05 with 13 DeepSeek matches, including deepseek-ai/DeepSeek-V3, deepseek-ai/DeepSeek-R1, deepseek-ai/DeepSeek-V3.2 and deepseek-ai/DeepSeek-V4-Pro.

## Run a chat completion

- Send one user prompt to a model and print its reply text. Pass the prompt inline for short text or with `--file` for long code and documents. This spends the user's SiliconFlow balance, so keep prompts purposeful.

```text
python3 ~/workspace/custom-connectors/custom.siliconflow/bin/sf.py chat deepseek-ai/DeepSeek-V3 "your prompt"
python3 ~/workspace/custom-connectors/custom.siliconflow/bin/sf.py chat deepseek-ai/DeepSeek-V3 --file /path/to/prompt.txt
```

- The reply prints on stdout and the token usage prints on stderr. Verified on 2026-12-05 with deepseek-ai/DeepSeek-V3 answering a one-line prompt in about two seconds.

- The user's standing rule (2026-12-05) is that switching models needs his authorization. Ask him and state the reason before any chat call, and let Muse handle the task herself when he has not approved the switch. When he does approve, prefer the V3 or V4-Flash models for routine work and DeepSeek-R1 for hard reasoning, and tell him when a task will spend meaningful balance.

## Recover from errors

- A 410 Gone from GET /v1/user/info means SiliconFlow retired that endpoint. Do not retry it, and check balance in the SiliconFlow console instead.

- A 401 means the key was rejected. Confirm the helper attached the credential and that the key belongs to the China site before reconnecting.

- After a failed or timed-out chat call, run the models read before trying again, because the account state decides whether a retry is safe.

## Limits

- The connector covers text chat completions and model listing only. Image, audio and embedding endpoints exist on SiliconFlow but are untested here.

- The user's balance is finite and shared with their SillyTavern use. Never run bulk or looping calls without the user's go-ahead.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
