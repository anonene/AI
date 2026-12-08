# Material boundaries and production decisions

Use the user's purpose and explicit instructions to set permissions. Do not infer permission from “science”, “humanities”, or “marketing” alone. A visual reference authorizes style analysis; it does not automatically authorize using its people, brands, facts or images in new content.

## Select a boundary before sourcing

Record three independent sourcing permissions in the plan: external factual sources, external images, and generated images. Separately record image-editing scope: allowed operations, protected content, and the instruction establishing permission. Permission to obtain or generate an image does not automatically authorize AI alteration of supplied evidence. Allow per-page or per-asset overrides only when supported by the user's instructions, with the reason recorded.

| User intent | Appropriate behavior |
|---|---|
| “Only use my materials; don't search or generate images” | Extract, crop safely, rearrange and explain supplied material. Faithful native redraws or charts from supplied data are allowed when they preserve labels, values, uncertainty and relationships. Do not invent new results, apparatus, data or factual claims. |
| “You may supplement with external sources” | Use the permitted source types and record their provenance and use rights. Permission to research facts does not itself permit image generation. |
| “Develop this concept; find or generate visuals” | Build original explanatory or promotional visuals within the authorized scope. Keep generated concepts distinguishable from real evidence in the material record and project context. Do not present generated measurements, experiments, real events or actual products as documentary evidence. |
| Permission is unclear and extra material is necessary | Ask one concise question about the missing permission. Continue work supported by existing material. Do not treat “more images” or a style reference as permission to source or generate. |

A project can combine boundaries: a product concept page may allow generation while an experimental evidence page remains closed. Explicit restrictions persist through revisions. A shortage of pictures never silently relaxes them.

For a web-sourced raster used as a full-slide background, apply the [1080p minimum after cropping](image-selection.md#网图铺满整页的最低分辨率) when choosing the source and reviewing the export.

## Start research decks with the supplied paper's figures

Before sourcing pictures or laying out slides, create a figure folder in the project for each supplied paper. Save all numbered figures, panels and other substantive images in the supplied article and supplied supplements. Retain the whole figure in addition to useful panel crops. Read figure lists, captions and the rendered pages together to verify coverage. Directly extract embedded graphics when their labels are included. Render vector, layered or scanned figures and crop them faithfully at readable resolution. Preserve values, legends, scale bars, error bars and panel labels. Keep source page and figure numbers, captions or their locators, and extraction method in a Markdown index. Record any specific missing or unreadable asset in that index. Use the extracted figures first when they support the presentation's claims.

Whenever a research deck uses an image or an explanatory visual outside that folder, deliver a separate Markdown list even for user-supplied standalone images and faithful redraws from supplied data. Include what page uses it, its original source, permission basis and how it was obtained or made. Use explicit descriptions such as downloaded photo, code-drawn plot from a supplied table, and generated illustration. Permission to use a scientific paper as a source does not imply permission to redistribute its figures publicly.

## When the user supplies the picture to be edited

Start from that actual source. Follow the asset-fit and protected-region decisions in [executable page design](page-design-spec.md). Reuse, ordinary crop, authorized local edit and new generation are different actions. Preserve identity-bearing and factual details; compare the actual original and derivative before accepting an edit. A failed extraction is not permission to substitute a new subject.

Use the same photo-editing route for any real subject, including when the original is located separately or extracted from the user's template. [Ground the edit in an actual permitted photograph of the subject](image-selection.md#现实对象的-ai-处理从实拍底图开始), provide that file to the edit tool and preserve the declared identifying features. A template used for style supplies visual direction; a verified photograph from it can separately serve as the edit input.

## Process images according to their role

For each intended edit, consider the asset's role and the user's purpose before choosing a technique. Discipline alone is insufficient: a marketing deck can contain protected test results, and a scientific deck can contain a freely editable conceptual illustration.

| Asset and purpose | Default editing boundary |
|---|---|
| Measurements, plots, microscopy, scans, apparatus photos, documentary or other evidence | Preserve the source. Layout operations may scale proportionally or crop irrelevant outer whitespace when no information or context is lost. Keep axes, legends, labels, conditions and relevant surrounding evidence. Do not use generative fill, redraw, denoising, sharpening that invents detail, object removal, relighting, or color alteration that could change interpretation without specific authorization. |
| An authorized conceptual, editorial, decorative or promotional image | When the brief permits creative treatment, AI cutouts, background extension, selective cleanup, or tonal treatment may serve a specific composition need. State the intended operation in the working record; preserve protected identity, product features and factual meaning. Creative permission does not make an invented view of a real site into documentary evidence. |
| Unclear role, or an operation that may affect factual interpretation | Keep the original in the supported draft and ask about the concrete proposed change. Do not treat a desire for beauty, a shortage of images or general permission to generate as consent to alter evidence. |

Prefer native cropping, framing, masks or overlays when they solve the presentation need while retaining the original image. Use AI editing when it adds a useful capability, not merely because it is available. A protected photo can sit beside an independently created diagram without repainting the photo.

### Cutouts are a composition decision

Use subject extraction only when the page outline names a concrete relationship it enables: a subject crossing a background division, a foreground silhouette occluding selected display lettering, or a necessary separation of subject and setting. First consider the whole photograph and an ordinary crop. If the doorway, environment, light or surrounding evidence already organizes the page, retain that context. A cultural theme, an attractive reference or available extraction tooling alone is not a reason to cut out the subject. There is no cutout quota or default cutout style.

Record the reason within the page's `design.image_treatment`: why a rectangular crop is insufficient; what foreground/background layers are intended; what may be occluded and what must remain clear. Also record the chosen method and a fallback. Prefer a native mask over unchanged source pixels when it is sufficiently faithful and exportable. A generated candidate that changes a face, hand, artifact, lettering or architectural detail is not an accurate extraction; reject it or obtain specific authorization for an explicitly conceptual alternative.

Inspect edges, holes, fine protrusions, original proportions and the subject's relation to text. Then inspect the **actual PPT export**: a correct SVG preview or a valid picture-geometry element does not establish correct crop placement in the presentation app. Verify image frame, crop and silhouette together. Keep failed candidates in the production record, not in the slides.

Never overwrite the original. Record the derivative's parent, actual edit, tool, prompt when applicable, source/derivative hashes and slide use; inspect before and after. Generative edits must be declared as generated/derived material and must not pass through as unchanged user evidence. For optional editable-image candidates, show the alternative separately or describe it in the production record; keep uncertainty out of slide copy. User-required and legally required disclosures still apply.

## Where uncertainties and sources belong

Write provenance, license/rights notes, generated-image records, alternatives and production questions in **materials-and-decisions.md**. They are not on-slide disclaimers. Do not add “素材不足”, “尚未核实”, “仅供参考”, “AI 生成示意” or a boundary legend to a slide merely because the production workflow has open questions. Where external law, platform requirements, a source license or the user actually requires a visible credit/disclosure, comply with that specific requirement; select a different asset if its required treatment conflicts with the requested presentation.

Preserve necessary scientific conditions, units, error bars, uncertainty ranges and qualifications in the content. These carry meaning. Do not conceal a misleading inference by moving its essential qualification into a hidden production note. A concept brief can define a fictional product clearly outside the deck; do not make it look like independently verified real-world performance.

For a missing fact or uncertain experiment interpretation central to the story, ask before using it as established fact. For noncritical visual alternatives, prepare concrete candidates or a complete supported draft, list the decisions separately and ask the user to choose or accept them together. A pending required decision stays pending until answered; elapsed time is not approval. A delivery depending on it remains a review draft, identified in the handoff/file naming rather than cluttering every slide.

## Deliver an asset and fact source record

Every delivered deck includes an accompanying readable Markdown file with the provenance of the final visuals and researched content. For each image, texture, meaningful diagram or chart, give the slide, asset name or locator, origin, usage basis and material edits. Name downloaded sources and authors where available, link to the source page and licence, and describe crops, extraction, retouching or compositing. Identify supplied assets by filename and location, generated imagery by method and purpose, and code-drawn figures by source data and method. Apply this to all images in the final deck, including backgrounds incorporating outside materials, across academic, creative, classroom and commercial work. Simple layout shapes need no separate asset entry.

Connect the final claims and visuals to their sources in the Markdown record, grouped by slide number or title. For papers and datasets, include the DOI or URL and the applicable figure, table, page, section, or entry. Verify this record against the final assets and text before delivery. Reuse the plan's source and asset records when available.

For research decks, including paper presentations, deliver ordinary citations in the accompanying Markdown by default. Add source labels, citation footers, a bibliography slide, or references in speaker notes only when the user explicitly requests that placement. Keep captions that explain the evidence, original figure labels, units and conditions. Include a paper's identity when it is part of the actual subject. Use assets whose attribution terms allow the agreed placement. During slide review, check the actual renders for unrequested citations and source lines. Keep page-level provenance in speaker notes for other deck types.

## Record actual materials

Each source needs an ID, origin and a usable locator (file/page/figure or direct source URL), plus rights information for externally reused images. Each raster asset needs a source ID, SHA-256, purpose and status. A derived asset points to its parent source and describes the actual transformation. Generated assets record the creation brief and conceptual role. Notes alone do not make a copyrighted asset reusable.

The plan's visual list identifies which assets belong on each page. The build check compares the raster bytes actually embedded with the declared hashes, checks page-scoped permissions and refuses generated images used as evidence. Native charts and diagrams still need their data or factual source in the page plan; the agent checks their semantic fidelity.

For new raster assets with AI involvement, set `image_subject` to `real` or `creative`. On a real photo edit, declare the derivative source as `kind: derived`, `method: ai-edit`, with the supplied or external photo in `parents`. The `ai_edit` record has `base`, `tool`, `changes` and the specific identifying features in `preserve`. The base source has `photo_base` with `subject`, `file` and `sha256`, plus the normal locator and rights. A template photo locator identifies the slide and image. Use `method: ordinary` for raster derivatives without AI editing. AI edits are subject to generated-image permissions even when the parent is real, and still cannot be used as evidence. Keep edited assets and the actual source record together.

The checks establish traceability and detect undeclared/disallowed assets. They do not independently authenticate a user statement, license, photograph or generated-image declaration. Inspect the original source and pixels when making those determinations.
