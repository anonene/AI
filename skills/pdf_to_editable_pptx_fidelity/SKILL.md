# PDF to Editable PPTX Fidelity

## Inventory the source

- Render every source page at a consistent size and preserve the source page order and aspect ratio.

- Extract text, font names, font sizes, colors, positions, images, and vector paths where the available tools expose them.

- Build a page element ledger that assigns each visible element to editable native content, a cropped image, or the background.

- Mark outlined text and rasterized artwork in the ledger so the conversion does not pretend those elements were recovered as editable objects.

- Check font availability, embedding, and likely substitution before converting the deck.

- Disclose any unavailable source font and the closest substitute instead of claiming the font matches from its name alone.

## Prove the method on samples

- Select representative sample pages that cover the cover, dense text, diagrams, timelines, tables, and image heavy layouts present in the source.

- Follow the user's sample count and page choices exactly, then stop for approval when the user asks for a sample gate.

- Convert and internally check representative samples before building the full deck when the user has not required immediate full conversion.

- Keep shadows, outlines, glows, and other effects off unless the source render clearly shows them.

- Match each native shape's type, count, fill, stroke, position, and size to the source instead of approximating a complex region with extra geometry.

- Preserve complex artwork as a cropped image when native reconstruction would invent fragments, and keep separable text editable where practical.

## Compare renders page by page

- Render the source and output pages at the same dimensions and resolution.

- Inspect matching pages side by side and use an overlay or image difference when available.

- Check font appearance, line breaks, missing outlines, unwanted shadows, shape count, shape type, alignment, cropping, and background treatment on every converted page.

- Compare the output object inventory with the page element ledger and remove duplicate or invented fragments that have no source counterpart.

- Re-render every changed page after a fix and judge the result from the render rather than from XML parameters alone.

- Run the existing PPTX validation and slide overflow checks when they apply to the output.

## Deliver and repair narrowly

- Deliver the full deck only after the samples pass visual comparison or the user approves them.

- State any font substitutions, rasterized elements, and pages that could not be visually checked.

- Repair only the flagged page when the user asks for a single page correction, preserve the remaining pages, and compare the repaired render with the source again.

- Keep the editable generator or source file and the page element ledger so later repairs start from the verified conversion.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Ask for the original PPTX and font files when exact editability and typography matter more than conversion speed.

- Use a full page image only when the user accepts that the page will not be editable.

- Split a complex diagram into a faithful background image with editable labels when that preserves appearance without inventing native shapes.
