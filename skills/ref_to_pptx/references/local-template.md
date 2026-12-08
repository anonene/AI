# 本地 PPTX 模板的选页与填充

用户指定现成 PPTX 并要求沿用原排版时，先选适合实际内容的页，再通过 6.9.0 或更新版本的 PPT Master 原生编辑。用户拿 PPTX 作为视觉参考、允许重新构图时，按参考分析与试排流程制作。

## 先选页，再查看对象

```sh
python scripts/template_inventory.py index --pptx private/template-a.pptx --pptx private/template-b.pptx --out work/template-index.json
python scripts/template_inventory.py inspect --pptx private/template-a.pptx --pages 1,4 --out work/template-slots.json
```

`index` 只读明确指定的文件，列出页序、标题线索、隐藏状态和可见对象数量。结合实际用途筛出少量候选页，先看它们的真实预览，再用 `inspect` 查看所选页。已有模板预览时可直接复用。JSON 含本地路径和原稿文字，保存在项目工作区内。记录中的 SHA-256 标识模板版本，引用形状 ID 时要同时使用源文件与源页码。

| `kind` | 可用于选页的线索 |
| --- | --- |
| `text` | 现有文字或占位框、形状 ID、能读到的框宽高、显式字号与内边距。 |
| `native_chart` | PowerPoint 图表对象，另有 `data_attachment` 指出有无嵌入工作簿、外链或待核对的数据引用。 |
| `native_table` | PowerPoint 表格对象和网格行列数。合并单元格在实际稿中复查。 |
| `picture` | 可定位的独立图片。需要编辑图中内容时，按图像素材的方式处理。 |

标题和页面用途是检索线索。尺寸以 pt 记录，组内坐标按父组解释。未提供尺寸时需查看版式或母版。用实际文字、字号、内边距和渲染判断能否放下。篇幅不合适时先改写或换容量相符的页。

## 填充与核对

运行 `python scripts/setup.py --check` 可查看实际使用的 PPT Master 目录。阅读该目录中的 `workflows/edit-native-pptx.md`，使用其原生往返工作区。清单中的 `shape_id` 是源 PPTX 对象的 ID。结合导入后的页摘要和画面定位准确的编辑对象。

```sh
python "<PPT Master 安装目录>/scripts/pptx_to_svg.py" private/template-a.pptx -o work/native-fill --inheritance-mode both --roundtrip
```

把每条内容分配到源页、对象和用途。输出页序有变时，按上游流程保存 `page_plan.json`。修改对应源页的内容，刷新原生工作区摘要并运行上游往返质量检查。按上游命令用 `svg_to_pptx.py --roundtrip` 导出新稿。源图表数据或表格单元格有改动时，按原生数据接口更新并加 `--native-charts-and-tables`。

查看导出的 PPTX 和往返回执。核对页序、替换后的文字、字体和换行。需要继续改图表时，检查实际成品中的「编辑数据」行为和更新后的图形。保留模板原件，后续修订从当前交付版继续。
