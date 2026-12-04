# NetEase Playlist Export

## Build the song list

- Ask the user for a playlist link, a pasted playlist page or screenshots of the playlist, because there is no NetEase Cloud Music connector and the account cannot be read directly.

- Read the song titles and artists in order from what the user supplied and build one clean list with one song per line.

- Mark any song the source shows as unavailable or removed in a separate short list and never replace it with a same titled song by another artist.

- Keep the playlist order the user supplied unless they ask for another order.

## Hand the list over

- Deliver the list as a file the user can keep when it is long, using the documents tools, and show the first few songs in chat so the user can spot check it.

- Offer to rebuild the list as a playlist on a connected music service when one is available and let the user confirm before adding anything.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Work from a shared playlist link first, because a public playlist page lists every song at once while screenshots can miss songs between pages.
