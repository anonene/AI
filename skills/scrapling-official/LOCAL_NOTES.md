# Local install notes (Muse VM, 2026-12-06)

- Package: scrapling 0.5.2 in isolated venv `~/workspace/tools/scrapling-venv`
  (binaries: `~/workspace/tools/scrapling-venv/bin/scrapling`, python same dir).
- CLI scraping MUST pass `--ai-targeted` (per upstream SKILL.md; also enables ad blocking).
- HTTP Fetcher (curl_cffi, TLS impersonation): VERIFIED working 2026-12-06.
- Browser modes: official `scrapling install` Chromium download dies mid-stream on
  this VM's egress (cdn.playwright.dev closes connection). Workaround in place:
  `SCRAPLING_EXECUTABLE_PATH=/home/hatch/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`
  launches fine, BUT page navigation fails with ERR_TUNNEL_CONNECTION_FAILED —
  the VM egress proxy refuses Chromium's CONNECT tunnel. Browser-mode fetching is
  therefore unavailable inside this VM; use Muse's built-in browser tools for
  JS-heavy pages. On the user's laptop (normal network) a stock install works.
