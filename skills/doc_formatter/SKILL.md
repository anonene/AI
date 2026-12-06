---
name: doc-formatter
description: Clean Markdown residue and basic structure problems in DOCX drafts, including literal ### or #### headings, **bold** markers, loose lists and numbering, then export cleaned Markdown and/or a rebuilt DOCX. Use before deeper report formatting when AI-generated text was pasted into Word or a draft contains visible Markdown syntax.
---

# Doc Formatter

Local Muse adaptation of Nightingale76/doc-formatter.

- Source repository: `Nightingale76/doc-formatter` on GitHub.
- Archived upstream checkout: `~/workspace/tools/doc-formatter`.
- Installed skill directory: `~/workspace/custom-skills/doc_formatter`.
- Core script: `~/workspace/custom-skills/doc_formatter/scripts/doc_formatter.py`.
- Dependency: `python-docx` (see `requirements.txt`).

## Safety and scope

- Work on a copy or write outputs to a separate directory. Never overwrite the user's only original.
- This is a coarse cleanup tool, not a format-preserving editor. It reads paragraph text, normalizes a limited set of Markdown-like patterns, and rebuilds a simple DOCX. Complex tables, images, captions, fields, headers, footers and nuanced run formatting may be lost in the rebuilt DOCX.
- For competition reports, theses and other format-sensitive documents, use this only on draft copies or for Markdown cleanup. Follow it with a format-aware pass and content comparison.
- The upstream formatter is oriented toward student assignments and has some hard-coded use-case heading rules. Inspect the output instead of assuming every heading rule is generic.

## Standard workflow

1. Copy the input DOCX into a task working directory.
2. Choose an explicit output directory under `~/workspace/...`; do not use an OpenClaw `memory/` path.
3. Run one file:

```bash
python3 ~/workspace/custom-skills/doc_formatter/scripts/doc_formatter.py \
  "<input-copy.docx>" \
  --output "<output-directory>" \
  --format both
```

4. Batch mode, only when the user asks for a directory-level cleanup:

```bash
python3 ~/workspace/custom-skills/doc_formatter/scripts/doc_formatter.py \
  "<input-directory>" \
  --output "<output-directory>" \
  --format both \
  --batch
```

5. Inspect both outputs:
   - `格式化后的_<input-name>.md`
   - `作业提交_<input-name>.docx`
6. Verify that literal Markdown markers intended as syntax were removed or converted, then compare the cleaned text against the source copy for omissions.

## When to use it in report work

Use it as step 1 for an AI-generated draft with visible `###`, `**`, malformed list markers or inconsistent numbering. Do not use its rebuilt DOCX as the final deliverable when the source has important images, tables, captions or established styles; instead, transfer the cleaned text deliberately into the format-controlled document and verify the result.

## Known upstream issue

Do not use `--report` with this build. The formatter stores issue records under the English key `type`, while the report printer reads the Chinese key `类型`; when at least one issue is found, report printing raises `KeyError: '类型'` after the output files have already been written. The normal single-file and batch conversions without `--report` complete successfully.
