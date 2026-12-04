# Gemini API CLI

## Setup state

- The official Google CLI from google-gemini/gemini-api-cli is installed at `~/workspace/tools/gemini-api-cli/gemini-api` (v0.5.1, checksum verified at install).

- The user's Gemini API key is stored in the CLI's own configuration under `~/.config/gemini-api/` and was verified working on 2026-12-02. Never print, copy or move that key, and never ask the user to paste a key into chat again.

## When to use

- The user's standing rule: default to Muse's own capabilities for everything, and call Gemini only where it is genuinely stronger, such as long PDF, audio or video analysis, transcription, very long context, and second-opinion research drafts.

## Call Gemini

- Run `~/workspace/tools/gemini-api-cli/gemini-api generate --stream=false -m gemini-flash-lite-latest "PROMPT"` for everyday text work, because the free tier gives the Lite models a much larger daily allowance.

- Run the same command with `-m gemini-4-neon` or the default model only for hard problems, long documents or careful review, because its free tier allowance is small and a rate limit answer means the allowance is used up, not that the setup is broken.

- Use `analyze` for PDFs, audio, video and YouTube links, `transcribe` for audio or video to text, `image` for image generation or editing, and `agent` for managed deep research runs, reading each subcommand's `--help` before first use.

- Keep to the user's free tier. Do not enable billing, paid generation or a paid plan without the user's explicit decision.

## Present results

- Say that Gemini produced the draft or analysis when the user asks where it came from, and check its output like any other outside source before treating it as fact.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
