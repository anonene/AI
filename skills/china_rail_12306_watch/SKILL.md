# 12306 Train Watch

## Check trains and tickets

- Ask for the origin, destination, travel date and seat class only when the user has not given them.

- Read public timetable, price and remaining ticket information on the official 12306 website with `browser.browse` and report the train number, departure and arrival times, duration, seat class and price for each option.

- State that public pages show availability at the moment checked and that a listed seat is not held for the user.

## Watch a waitlist order

- Ask the user to sign in to 12306 in the browser themselves when an order page needs their account and never ask them to paste a password, a verification code or cookies into chat.

- Read the waitlist position or status only from the signed in 12306 page the browser can reach and report it in plain words with the time it was checked.

- Set a reminder or a scheduled check with `cron.add` only when the user asks to be watched or reminded and name the check frequency in the job.

- Tell the user to pay in the 12306 app themselves when a waitlist succeeds, because payment and verification codes stay with the user.

## Boundaries

- Never use or suggest third party抢票 plugins, scripts or paid acceleration services.

- Never submit a booking, a waitlist order or a payment for the user.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [12306 official site](https://www.12306.cn/) for public timetables, prices and remaining tickets, and for the signed in waitlist status page. Carry the route, date and seat class into the browser task and verify times and prices on the page itself.
