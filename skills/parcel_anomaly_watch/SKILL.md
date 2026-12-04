# Parcel Anomaly Watch

## Track a parcel

- Take the tracking number and the carrier from the user, or read them from a shipping notice, screenshot or email the user supplies.

- Check the current tracking status on the carrier's official tracking page with `browser.browse` and report the latest event, its place and its time.

## Watch for problems

- Create a tracked item for the parcel when the user asks to watch it and record the tracking number, the carrier and the last known status.

- Set a daily check with `cron.add` only when the user asks for ongoing watching and have each run read the tracking page again and compare it with the last known status.

- Report only anomalies, which are no movement for over two days, an exception or problem event, a failed delivery, or a return in progress.

- Stay silent on routine movement and close the watch when the parcel is signed for or the user ends it.

## Available connectors

- [Gmail](/opt/hatch/connectors/gmail/CONNECTOR.md) for shipping notices and delivery emails the user points to.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
