# Brief to page-by-page outline

Read this before creating a new presentation. The saved outline is a working design document, not a generic list of section titles and not an extra slide in the deck. Write it in the user's language. Save it before authoring the pilot or page SVGs.

## Respond to the actual input

| Input | Action |
|---|---|
| A broad topic or vague goal | Read available materials and determine whether the user needs content development, design planning or both. Use [adaptive clarification](adaptive-clarification.md) to resolve decisions that matter to the direction. Take ownership of reversible decisions when planning is delegated. |
| Detailed requirements without an outline | Extract hard constraints: scope, must-have topics, duration, page count, exact wording, visuals, sources and style. Organize these into a coherent page sequence, with each requirement mapped to pages or a deck-wide rule. Do not ask the user to write the outline. |
| An explicit user outline | Retain its structure, order, named sections and specified content. Add missing page messages, evidence, image choices and layout details. If expansion is allowed, split a crowded section or add a necessary bridge while explaining the change in the production document. Do not silently replace the outline with a preferred story. “Exactly follow this outline” prevents restructuring. |
| An existing presentation / project | Read the current outline if present. For content or structure changes, update the affected entries and requirement mapping. For alignment, color, spacing or a typo, edit the current source directly; no full outline rewrite. An older project without an outline does not need a fabricated historical plan to fix one page. |

Specific user instructions take precedence. If a fixed page count conflicts with specified content, propose a concrete compression or split; ask only if resolving it would violate a stated constraint. If the user requests an outline only, finish with the outline. If they request approval before production, wait at that checkpoint. Otherwise, provide a brief link to the saved outline and continue without routine approval.

## Establish the content source before paginating

**The user has supplied substantive material.** Read the current text, figures and accepted decisions. Trace the core claims and their conditions to exact locations. Start a paper-based deck with the [complete figure inventory](material-boundaries.md#start-research-decks-with-the-supplied-papers-figures). Select the material that serves this audience. Look up a genuine gap when external research is allowed. Keep results, planned work and supporting context distinguishable.

**The user wants a substantive presentation and has supplied only a topic.** Resolve a consequential topic boundary if needed. Research reliable primary or authoritative sources within the material permissions. Save a detailed Markdown article that can be read independently of the slides. Include the core concepts, supporting evidence and conditions, representative examples, and important limitations. Attach a usable source locator to each consequential claim. Gather across the questions before locking the story. [Choose and condense the strongest material for this audience](content-intake.md#先扩充材料再筛选上屏) when writing the outline. A short deck request still needs enough research to explain what the deck will say.

Before allocating pages, use the known audience, purpose, speaking time and page count. Derive the open variable from the fixed constraint and the time needed to read a plot, watch a demonstration or answer a question. Keep the necessary evidence with the claim and place extended explanations in notes or supporting material where suitable. Link the planned slide content to the source article or the original material. User-provided research can serve directly as that source.

## Define the visual system before planning pages

After reading the brief and representative materials, establish the [shared visual specification](visual-system.md) before detailed layouts and type choices. Record the visual rationale, palette roles, recurring type hierarchy, spacing and image treatment in the profile. If the outline is the deliverable, put the shared specification at its beginning. Identify the scope for information pages and expressive pages.

## Clarification and design specificity

Use [adaptive clarification](adaptive-clarification.md) for unclear briefs and [executable page design](page-design-spec.md) for demanding references. Interaction depth does not select output quality. Select the detailed study fields by page purpose: evidence pages need traceable conclusions and faithful figures; expressive pages may need layer order and light. In both cases, concrete positions, content relationships and failure conditions belong in the Markdown plan. Do not require decorative sections for scientific pages.

## Required detail

The opening brief records audience, purpose, duration, page-count constraint, narrative, material permissions and assumptions. Preserve the difference between explicit user requirements and your proposed choices. The Markdown outline is the primary page-design brief, not a table of contents or a schedule of preset layouts. Resolve each page's composition here from its content and the reference's visual language; layout names are optional descriptive shorthand after that decision, never a fixed selection menu.

For **every page**, record:

1. Stable page ID, working title, page purpose and the one takeaway the audience should retain.
2. Concrete content: proposed on-slide claims, essential numbers/units/conditions and key wording. “Introduce the background” is not enough.
3. Evidence sources with usable locators: filename plus page/figure/table, data columns, or an authorized external source. Distinguish a proposed plan from an observed result.
4. Visual plan: what each image/chart/diagram depicts, its explanatory job, source or planned acquisition route, crop/panel choice and placement. If several figures form a set, state their count and relationship. An unresolved choice belongs in the production record; never write “find a suitable image” as the entire visual plan.
5. Composition: name the dominant subject or interacting forms, relative image/text areas, deliberate whitespace, groups, and aligned edges or intentional offsets. For an information page, specify the visual entry point and order of the theme, evidence and supporting detail. For a poster, describe how the text shapes, tones and empty areas balance the imagery across the whole page. Tie each significant text block to a specific area or image edge. Select the composition for this page; do not rotate through preset layouts to manufacture variety. Use approximate proportions while planning and resolve exact geometry in the pilot.
6. Typography and image treatment. Identify the page family and type roles. In the outline write [the small-copy groups](typography-and-image.md#先在大纲写出小字文案) with actual words, reading purpose, line or column arrangement and a visual anchor. On travel and art posters, make room for complete multi-line notes where the page calls for them. Name any short vertical group, unusually dense setting or distinctive glyph that carries the reference. Record its treatment, intended editable or picture layer and a visible test before making it. [Review all fonts on this page](typography-and-image.md#select-usable-licensed-fonts) and specify the family, weight, size and color for local choices. Plan image crops, layering or other processing that serve an actual purpose and fit the material permissions. Preserve protected image content.
7. Style continuity and adaptation: name the reference relationships this page preserves, how the new content changes the arrangement, and why the result fits the narrative and neighboring pages. Keep one coherent visual language unless the user requested multiple series. Repetition is appropriate when the content calls for it.
8. Approximate speaking time, speaker emphasis and transition when it is a spoken presentation. For an untimed document, use `seconds: 0` and state that timing is not applicable.
9. The IDs of requirements covered by the page.
10. [Page density and visible detail](production-depth.md#逐页设计密度和细节). Name the focus, the specific supporting material, the visuals that explain their relationship, and how active and quiet areas share the frame. For a deliberately simplified page, cite the applicable user instruction or user-designated reference.

Save these design decisions in each slide's `design` object with concrete `visual_hierarchy`, `typography`, `image_treatment`, `style_continuity` and `composition_reason` strings. `plan_project.py write` includes them in the Markdown outline. New plans record `brief.design_depth: "page-design"`; existing projects without these fields remain editable. The planned arrangement is the authoring starting point, not an immutable pixel prescription. Revise affected decisions after a pilot reveals a better solution while preserving the intended message and style.

Use source figures, relevant authorized images or editable explanatory graphics to give each newly designed information page substantive visual support. A text-led page can use the grouping and placement of its actual copy to make a comparison or process visible. Apply the deliberate simplification exception when a user explicitly requests a text-only or minimal treatment, or a user-designated reference establishes that treatment. Work within the authorized material sources.

## Keep one editable plan

Store the shared system in the adjacent `style-profile.json` and the per-page assignments in `plan.json` under `page_style`. The writer reads both and lists the global choices before the pages. If a new recurring role is needed, revise the shared profile first, then update the applicable pages and regenerate the outline.

Use `plan.json` as the compact editable source for the outline and production record. Run:

```sh
python scripts/plan_project.py write --plan authoring/plan.json
```

This writes `outline.md` and `materials-and-decisions.md` from the plan. Keep one current decision for each relationship. Put shared fonts and colors in the profile, the observed reference relation in the study, this page's arrangement and its reason in the page plan, and the visible test in `composition_check`. When changing a font, crop or layout, reconcile linked decisions and regenerate the readable files. Use the [sample plan](plan.example.json) for structure. A plan-only request can use Markdown directly.

Add `"plan":"plan.json"` to the authoring spec. Initialization retains the plan and both readable documents inside `project/`. Record an explicit user request to skip the outline in the spec as `"planning_waiver":"<the user's actual instruction>"`.

On a content revision, edit `project/plan.json`, then run `plan_project.py write --plan <build>/project/plan.json` and refresh the existing build. Check changed pages against their revised plan. A global narrative change can justify a new structure; a local change cannot justify redesigning the deck.

## Review without putting the burden on the user

Complete the [source and outline gate](content-intake.md) before creating a pilot. Review task coverage against the actual report and perform a page-by-page handoff using real text, images and section locators.

Before full production, finish the [single-page pilot](first-pass-review.md#review-one-page-before-scaling). In the full plan record `brief.pilot_review` with the chosen `page_id`, selection `basis`, actual `html` and `ppt` observations, resulting `decisions` across the profile/page plan, and `report` with the one-page delivery report path. For an expressly HTML-only deliverable use the preview report and leave out `ppt`. A planning-only brief can state the intended pilot checks in the outline without a completed review entry.

Before production, verify that required topics are covered, the order supports the intended argument, figures have a real purpose, each page has an actual composition decision, and time/count constraints fit. Review the proposed sequence for consistent visual language and content-driven variation; no fixed quota of layout families, fonts or effects is required. If the talk is four minutes, allocate about 240 seconds across the actual pages, including any opening or closing pages within that scope; do not add unrelated cover/thanks pages automatically.

After production, compare each actual page with its plan, then inspect the full-deck rhythm. The script checks structure, requirement mapping, page order, allowed material routes and declared raster use. It cannot judge whether a claim follows from a paper or whether the narrative is compelling; the agent must perform those checks. Never report that a semantic check was automated when it was not.

## Production depth in the page design

When planning a reference-led page, use [visual priorities by page](visual-priorities.md) to rank the decisions that make its content readable and its style recognizable. Use the existing `detail_focus` and `composition_check` entries to pair a concrete priority with a visible test. Use the same pair when reviewing the HTML and the rendered PPT. A simple page can express both in a sentence each.

Record consequential type and effect decisions with the actual words, the object or edge they refer to, and the audience action they support. For example, a classroom prompt can use `design.typography` to place “Which interval rises fastest?” above the plot in the same ink as earlier prompts. Its `design.finish_plan.composition_check` can ask a reviewer to read the axes at projection size and answer before any interval is highlighted. For a reference-detail study, expand only the relevant existing fields such as `reading_hierarchy`, `type_system` or `background_and_light`. Keep shared font mappings and palette definitions in the style profile. When text or a crop changes, revisit the affected anchors and weakest contrast in the exported page. Check reading order on information pages and the resulting balance of the whole frame on posters.

For new decks follow [production depth](production-depth.md): add `brief.production` with mode `standard` or `refined`, the selection `basis`, and `review_protocol: "per-page-v1"`. Both modes retain the core style and final inspection. Each `design.finish_plan` adds concrete `detail_focus`, `composition_check`, `image_integration` and `reuse_and_variation` decisions. These are planning details, not extra slide content. Background complexity and unified lighting apply only where the reference and authorized material call for them.

Before picking the pilot for a travel or cultural-tourism poster sequence, use each page's `reuse_and_variation` to name the shared cues, the specific relationship that changes on this page, and the reference or content that warrants it. Use [the sequence checks](production-depth.md#文旅海报逐页变化) when reading the outlines together. Record how the change will be visible in `composition_check`.

For new posters, use the [element-level page plan](content-intake.md#海报原页与小字逐组检查). Finish the actual copy, its positions and font choices, and every visual's placement, crop and basis before making the pilot. In a poster-only deck, carry `presentation_intent: "poster-series"` into the authoring spec as well. The reviewer should be able to lay the page out from this plan and name a specific result that would fail. Revise the actual decisions when the pilot shows a problem and review the affected parts again.

## Link the reference study to the actual page

For a new deck based on a supplied or selected template, record the deck choice once and the page choices alongside their actual content. For Markdown-only planning, use the same information directly. In a structured plan, `reference_selection.basis` names the governing template or synthesis and why it suits the brief. `reference_selection.pages` maps the IDs from the reference study to a source filename plus slide number, or filename and unambiguous region of a contact sheet. Each slide has `reference_use` with a mode and ordered page IDs. The first ID is the main visual reference when one exists. Explain any supporting ID's specific contribution in the design. These are style references, separate from the factual sources supporting the slide content. When working from the [page prototype library](page-prototypes.md), use the same fields for its stable IDs and locators. For a visual source with a supplemental prototype, cite the original page and record the prototype's contribution in `design.composition_reason`. Existing plans can keep their current mapping.

For example, a plan can declare `"reference_selection":{"basis":"展览图册的全景与局部并置适合解释窑具的用法。","pages":{"E4":"展览图册.pptx，第4页","E8":"展览图册.pptx，第8页，展签区"}}`. A new comparison slide can use `"reference_use":{"mode":"adapt","pages":["E4","E8"]}`. Use `direct` when the actual material works in the reference composition, `adapt` when part of it needs redesign, and `extend` when the new page needs its own composition. An extension can cite pages that support its style, or use an empty list and inherit the deck's recorded style when no individual page is an appropriate model.

Use the existing `design.style_continuity` and `design.composition_reason` for what to keep, what to change and why. For the example above, E4 supplies a shared edge between the overall photograph and its detail. E8 supplies short object labels. Two specimens need a comparable view, so give their full images the same scale, pair each with its own detail and keep both labels visible. Check the exported page by locating each detail on the correct specimen. For a direct match, one sentence can cover the fit. When the user locks wording or layout, record the locked item and adapt the permitted elements around it. If no workable arrangement can satisfy two explicit constraints, flag that specific conflict.

Distinguish a defect visible in the reference from a mismatch introduced by the new material. For example, route a line that crosses the original navigation label through the gap between steps, keeping the navigation hierarchy. If a new four-digit price runs into the product while the original short price fit, adjust the new price block and its clearance. State the specific repair in the existing design decision and inspect that location in the pilot.

Read the planned sequence once before the pilot. Repeating an aligned plate aids comparison across specimens; repeating a reveal shot for assembly, texture and price may hide three different jobs. When copy, photo count or aspect ratio changes later, revisit only the affected mapping and its fit with neighboring pages.

Judge readiness with actual content. Imagine replacing the proposed crop or plot with another image of the same color. Which part of the reading or composition would fail, and where? A named claim, visible picture edge, real title and meaningful comparison help another author place the page without making a second design. Resolve a consequential gap in the pilot. When extending a sparse reference, test the hardest page that lacks a direct match.
