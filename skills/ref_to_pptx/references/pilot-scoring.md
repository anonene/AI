# Independent review and pilot scoring

For new work using [independent original-reference decisions](runtime.md#原图判据与当前画面), compare the same original regions, HTML and native PPTX using the generated checklist. Select pilots by the frozen visual challenges and use `expansion-form` and `expansion` to release the full deck. Apply the scoring and `register-pilot` commands below to builds using the earlier receipt format.

## Assign and run the review

For a new deck or substantial visual repair, request a separate review agent when delegation is available and authorized. The author produces the material and performs geometry, font and reading checks. The reviewer independently inspects the artifacts and gives the next decision. The same reviewer can follow a page through iterations. For a typo or similar local correction, check the changed element and the affected render.

Use the actual brief, content, selected reference crop, current sources and current render. Give the reviewer the stated criteria and the version, without the author's predicted grade. Ask for a separate observation on each decisive issue, with a page, object or region that another person can inspect. Keep the review receipt with the project. The author may fix or explain choices in response. The reviewer determines whether a repaired version clears the stated criteria.

| Review point | What the reviewer checks | Where a failure goes |
| --- | --- | --- |
| Material and outline | Topic coverage, traceable evidence, exact reference anchors, real copy, each picture's job and a buildable page plan | Research, reference selection, visual specification or outline |
| Representative HTML | Main reading task, composition, actual words and evidence, effective type, crop and texture. Use real text and figures at their viewing sizes | The responsible source or local layout, then a newly rendered HTML review |
| Representative PPTX | The current single-slide PPTX rendering and its relationship to approved HTML. Check effective fonts, editability, wrapping, crop and pertinent style relationships | Export mapping or source. Revisit HTML if the source changes, then re-export and re-score |
| Complete draft and final PPTX | Page sequence and key roles, repaired pages, final render fidelity, omissions and unresolved feedback | Edit the responsible sources and recheck the affected and dependent pages |

Select trials that exercise the original's difficult relationships. If a travel or cultural deck mixes posters and information pages, each has its own reference or suitable library prototype and its own review. Where there is no comparable reference, review the trial against the brief, real copy and audience tasks. Record the reviewer and next action. If delegation is unavailable, perform and label a separate evidence-based self-check. Report a required independent approval as pending until it actually takes place.

## Check the criteria against the original

For a new fidelity-scored pilot, give the independent reviewer the brief, exact original crop, and proposed critical criteria before showing the candidate. Ask the reviewer to apply each criterion to the original and name any defining relationship the criteria miss. A criterion must describe something visible in that region of the original and a failure another person can point to. For example, a rule that demands a crisp boundary everywhere fails to describe a reference with a soft upper edge and a defined lower edge. A criterion that tests only the outer silhouette could allow both versions through.

Correct missing, vague, or contradictory criteria before freezing the rubric. Give each independently failing critical relationship its own similarity item, using the outline's target ID for the same relationship. Record the reviewer's observations on the original in the rubric. If a later review reveals a flaw in the rubric, record why it was superseded and rescore the original and current trial under the revised criteria.

## Compare reference and trial

Fix the reviewed rubric before scoring. Set the quality floor, allowed shortfall from the reference, similarity floor and minimum for critical items. Compare the exact reference crop and the actual exported page at equal apparent size. Score the reference first. Use the same absolute quality rubric to score the trial in a second pass. Judge the core similarity of the pair separately. Each score has a visible reason.

- **Absolute quality** checks whether the page works for its own audience. Posters can be judged on focus, crop, natural color and light, typography and purpose of small copy. Information pages are judged on useful explanation, reading order and figure and caption correspondence. Scientific figures are judged on evidence integrity, comparability, legibility and what the audience can infer.
- **Core similarity** checks that the reference's meaningful relationships and details survive the adaptation. A three-panel comparison can carry the same relationship as a four-panel reference. A signature title-to-subject relationship, readable material in a quiet area, or a detail that guides the eye can be decisive where the reference uses it. Inspect such areas in an equal-scale thumbnail, then verify small type, important contours and crop at a useful size.
- **Conversion fidelity** checks the actual PPTX against the approved HTML, including the editable objects, fonts, crop and layering. Record this verdict through [the PPTX review](runtime.md#verify-the-actual-pptx). It compares the two outputs of this project. Core similarity compares the rendered PPTX with the original reference.
- **Sequence** checks that the accepted page language carries into the deck. Compare successive posters at thumbnail size for different viewing distances, text placement or image roles where the story calls for a change. Use the shared profile to check what connects them.

The checker accepts half-step scores from 0 to 5. Use 0 for absent, 1 for severe, 2 for visibly deficient, 3 for weak but workable, 4 for resolved and 5 for excellent. It calculates a weighted percentage for each table. A critical score of at most 1 subtracts 10 and caps the table at 66. At most 2 subtracts 6 and caps at 79. Below 4 subtracts 3 and caps at 89. Ordinary scores of at most 2 subtract 2. Three or more scores of at most 2 cap the table at 74. Apply the lowest cap. Score the root cause under the decisive item when otherwise the same flaw would be penalized twice. In severe cases, an open user correction, factual error, unusable reading sequence or an unresolved rights issue blocks the gate regardless of the average.

Use numbers suited to the brief. A close-reference cultural deck can start with quality and similarity at least 90, at most 3 points below reference and each critical item at least 4. A different job may warrant another strictness. Keep the scale fixed across iterations unless the user changes the task. A reviewer explains any changed criteria in a new receipt.

## Save and check the evidence

Use `schema: 2` for new fidelity-scored pilots. Store `pilot-rubric.json` with the actual `author` ID, and `quality` and `similarity` arrays. Each row has a unique `id`, a concrete `criterion`, a positive `weight` and boolean `critical`. Include `thresholds` with `min_quality`, `max_lag`, `min_similarity` and `critical_min`. Mark at least one critical similarity item. Give every critical similarity item a `reference_region` and a visible `failure_condition`.

Before scoring the candidate, save the original-reference check in the rubric as `reference_review`. It has the independent `reviewer` ID, the `reference_crop_sha256`, and `observations` with exactly one row per critical similarity ID. Each row has `id`, a concrete `evidence` observation on the original, and boolean `passes`. Hash this complete rubric.

The final reviewer returns `pilot-review.json` with the same schema, `stage: "ppt"`, `reviewer`, `rubric_sha256`, and `evidence` containing `reference_crop`, `ppt_screenshot` and `pptx`. Give each evidence item its local `path` relative to the receipt directory and its `sha256`. Supply `reference_quality`, `candidate_quality` and `similarity` as arrays of `id`, `score` and concrete `evidence`. Each critical similarity row also has boolean `passes` for the actual PPTX against that criterion. A false verdict on the original or on the exported trial rejects the pilot regardless of the weighted score. Record open blockers in `unresolved_findings` separately from minor observations. Existing schema 1 receipts can still be checked. [Score and version check](runtime.md#score-a-reference-pilot-on-the-delivered-render)

The checker verifies the record, versions and score math. The actual agent assignment and the lineage from the exported PPTX to the rendered screenshot come from the working record and the render report. Use `review_gate.py` to bind HTML and final PPTX render observations and `review_findings.py` to keep defects open through a fail and repair.

When the reviewer rejects the trial, record the failed item, its visible location and the next repair. Iterate against the frozen criteria. Close a finding against a new, inspected render of the affected version. A method that keeps failing calls for revisiting the asset, content, reference or layout. After the trial passes, put useful changes in the shared profile and affected page plans. Inspect the integrated page in the full export and request a new verdict if conversion or later changes weaken a scored relationship.

## 最终交付核对试排

使用 `reference-detail-v2` 的 PPTX 项目，为使用了实际参考的页面族设置可观察的 `style_targets`，并为各页面族登记已通过的单页试排。试排沿用全稿的稳定页面 ID。试排中的代表页排在第 1 页，其样式目标映射到第 1 页。保留试排工程、原参考裁图、评分标准、评审记录和实际 PPTX 渲染。纳入全稿时使用同一版代表页和共用视觉规范。

这一核对固定已验收的代表页和它适用的共用规范。其余文旅海报按各自原参考和实际内容重组。页级目标只列在实际适用的页面，全稿的变化按[海报页的独立验收](first-pass-review.md#海报页的独立验收)判断。

将代表页的每项 `style_targets` 以原 ID 列为评分标准中的关键相似度项目。评分回执应指向该单页工程审查过的原参考裁图 `style-comparisons/reference-01.png` 以及当前导出的单页 PPTX 和对应渲染。

单页试排完成当前 HTML 与实际 PPTX 的复核并获得评分回执后，先用下列命令登记。若这份单页稿本身也要执行 `finalize`，将 `--out` 和 `--pilot-out` 都指向单页工程。全稿初始化后，给全稿登记各适用页面族的试排。

```sh
python scripts/review_gate.py register-pilot --out work/full --pilot-out work/cover-pilot --rubric work/cover-pilot/pilot-rubric.json --review work/cover-pilot/pilot-review.json
python scripts/review_gate.py check-pilots --out work/full
python scripts/review_gate.py finalize --out work/full
```

最终交付会重新核对版本、评分和单页导出的审查证据。页面族缺少有效试排，或代表页、适用目标和相关规范已变化时，重新试排、复核并登记。保真试排仍需对照原参考。全稿交付时另外检查实际导出与 HTML 的一致性，并按页检查版面与内容。
