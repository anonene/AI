"""Read-only reference inventory. Measurements are evidence, not an automatic design decision."""
import argparse
import collections
import hashlib
import posixpath
import zipfile
from pathlib import Path
import xml.etree.ElementTree as E

from project_state import sha, save
from verify_pptx import A, P, R, ordered_slides

NS = {"a": A, "p": P}
DRAWING = f"{{{A}}}"


def color_token(element):
    if element is None:
        return None
    return {
        "type": element.tag.split("}")[-1],
        "values": dict(element.attrib),
        "transforms": {child.tag.split("}")[-1]: dict(child.attrib) for child in element},
    }


def gradient_details(fill):
    line = fill.find("a:lin", NS)
    path = fill.find("a:path", NS)
    fill_to = fill.find("a:path/a:fillToRect", NS)
    return {
        "kind": "gradient_fill",
        "line": dict(line.attrib) if line is not None else None,
        "path": dict(path.attrib) if path is not None else None,
        "fill_to_rect": dict(fill_to.attrib) if fill_to is not None else None,
        "stops": [
            {"position": stop.get("pos"), "color": color_token(next(iter(stop), None))}
            for stop in fill.findall("a:gsLst/a:gs", NS)
        ],
    }


def part_relationships(archive, part, members):
    directory, filename = posixpath.split(part)
    rel_path = posixpath.join(directory, "_rels", filename + ".rels")
    if rel_path not in members:
        return {}
    return {entry.get("Id"): entry for entry in E.fromstring(archive.read(rel_path))}


def relationship_target(part, relationship, members):
    if relationship is None or relationship.get("TargetMode") == "External":
        return None
    target = relationship.get("Target")
    if not target:
        return None
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(part), target)).lstrip("/")
    return resolved if resolved in members else None


def related_part(archive, part, relationship_type, members):
    for relationship in part_relationships(archive, part, members).values():
        if relationship.get("Type", "").endswith("/" + relationship_type):
            return relationship_target(part, relationship, members)
    return None


def covers_canvas(transform, canvas):
    if transform is None or canvas is None:
        return False
    offset = transform.find("a:off", NS)
    extents = transform.find("a:ext", NS)
    if offset is None or extents is None:
        return False
    try:
        x, y = (int(offset.get(key, "0")) for key in ("x", "y"))
        width, height = (int(extents.get(key, "0")) for key in ("cx", "cy"))
    except ValueError:
        return False
    return x <= 0 and y <= 0 and x + width >= canvas[0] and y + height >= canvas[1]


def visual_layers(archive, part, slide, members, media_hashes, canvas=None, *, background_only=False):
    """Collect explicit image and fill details in paint order."""
    relations = part_relationships(archive, part, members)
    layers = []

    def image_details(fill):
        blip = fill.find("a:blip", NS)
        crop = fill.find("a:srcRect", NS)
        patch = {
            "kind": "picture",
            "source_crop": dict(crop.attrib) if crop is not None else {},
        }
        tile = fill.find("a:tile", NS)
        stretch = fill.find("a:stretch/a:fillRect", NS)
        if tile is not None:
            patch["tile"] = dict(tile.attrib)
        if stretch is not None:
            patch["fill_rect"] = dict(stretch.attrib)
        if blip is None:
            return patch
        patch["picture_effects"] = [
            {"type": child.tag.split("}")[-1], "values": dict(child.attrib)}
            for child in blip
            if child.tag != DRAWING + "extLst"
        ]
        rid = blip.get(f"{{{R}}}embed") or blip.get(f"{{{R}}}link")
        rel = relations.get(rid)
        if rel is None:
            return patch
        if rel.get("TargetMode") == "External":
            patch["external_media"] = True
            return patch
        media = relationship_target(part, rel, members)
        if media:
            if media not in media_hashes:
                digest = hashlib.sha256()
                with archive.open(media) as stream:
                    for block in iter(lambda: stream.read(256 * 1024), b""):
                        digest.update(block)
                media_hashes[media] = digest.hexdigest()
            patch.update(media_part=media, media_sha256=media_hashes[media])
        return patch

    def describe(properties, *, include_opaque=False):
        if properties is None:
            return None
        for fill in properties:
            if fill.tag in (DRAWING + "blipFill", f"{{{P}}}blipFill"):
                return image_details(fill)
            if fill.tag == DRAWING + "gradFill":
                return gradient_details(fill)
            if fill.tag == DRAWING + "pattFill":
                foreground = fill.find("a:fgClr", NS)
                background = fill.find("a:bgClr", NS)
                return {
                    "kind": "pattern_fill",
                    "preset": fill.get("prst"),
                    "foreground": color_token(next(iter(foreground), None)) if foreground is not None else None,
                    "background": color_token(next(iter(background), None)) if background is not None else None,
                }
            if fill.tag == DRAWING + "noFill" and include_opaque:
                return {"kind": "no_fill"}
            if fill.tag == DRAWING + "solidFill":
                color = color_token(next(iter(fill), None))
                if color and any(name.startswith("alpha") for name in color["transforms"]):
                    return {"kind": "translucent_fill", "color": color}
                if color and include_opaque:
                    return {"kind": "solid_fill", "color": color}
        return None

    background = describe(slide.find("p:cSld/p:bg/p:bgPr", NS), include_opaque=True)
    reference = slide.find("p:cSld/p:bg/p:bgRef", NS)
    if reference is not None:
        background = {
            "kind": "theme_background_reference",
            "style_index": reference.get("idx"),
            "color": color_token(next(iter(reference), None)),
        }
    if background is not None:
        layers.append({"location": "slide_background", **background})
    if background_only:
        return layers

    def visit(container, order=()):
        for index, element in enumerate(container):
            stack = (*order, index)
            shape_type = element.tag.split("}")[-1]
            if shape_type == "grpSp":
                visit(element, stack)
                continue
            if shape_type not in ("pic", "sp"):
                continue
            props = element.find("p:spPr", NS)
            transform = props.find("a:xfrm", NS) if props is not None else None
            detail = describe(
                element if shape_type == "pic" else props,
                include_opaque=not order and covers_canvas(transform, canvas),
            )
            if not detail:
                continue
            identity = element.find("*/p:cNvPr", NS)
            geometry = props.find("a:prstGeom", NS) if props is not None else None
            layers.append({
                "stack_path": list(stack),
                "shape_id": identity.get("id") if identity is not None else None,
                "shape_name": identity.get("name") if identity is not None else None,
                "own_transform": E.tostring(transform, encoding="unicode") if transform is not None else None,
                "preset_geometry": geometry.get("prst") if geometry is not None else None,
                **detail,
            })

    tree = slide.find("p:cSld/p:spTree", NS)
    if tree is not None:
        visit(tree)
    return layers


def background_chain(archive, part, slide_layers, members, media_hashes, upstream):
    """Report declarations from the slide through its layout and master."""
    background = next((layer for layer in slide_layers if layer.get("location") == "slide_background"), None)
    chain = [{"source": "slide", "part": part, "declaration": background}]
    for source, relationship_type in (("layout", "slideLayout"), ("master", "slideMaster")):
        part = related_part(archive, part, relationship_type, members)
        if part is None:
            break
        if part not in upstream:
            root = E.fromstring(archive.read(part))
            declarations = visual_layers(archive, part, root, members, media_hashes, background_only=True)
            upstream[part] = declarations[0] if declarations else None
        chain.append({"source": source, "part": part, "declaration": upstream[part]})
    return chain


def font_declarations(properties):
    if properties is None:
        return {}
    return {
        element.tag.split("}")[-1]: element.get("typeface")
        for element in properties
        if element.tag in {DRAWING + script for script in ("latin", "ea", "cs", "sym")}
        and element.get("typeface") is not None
    }


def character_properties(element):
    if element is None:
        return None
    style = {"attributes": dict(element.attrib), "fonts": font_declarations(element)}
    for item in element:
        if item.tag == DRAWING + "solidFill":
            style["ink"] = {"kind": "solid_fill", "color": color_token(next(iter(item), None))}
        elif item.tag == DRAWING + "gradFill":
            style["ink"] = gradient_details(item)
    return style


def paragraph_properties(element):
    if element is None:
        return None
    spacing = {}
    for name in ("lnSpc", "spcBef", "spcAft"):
        container = element.find(f"a:{name}", NS)
        value = next(iter(container), None) if container is not None else None
        if value is not None:
            spacing[name] = {"kind": value.tag.split("}")[-1], **value.attrib}
    return {
        "attributes": dict(element.attrib),
        "spacing": spacing,
        "default_character": character_properties(element.find("a:defRPr", NS)),
    }


def text_block(shape):
    """Record declared typography and anchors for an editable text shape."""
    body = shape.find("p:txBody", NS)
    if body is None:
        return None
    text = "".join(value.text or "" for value in body.iter(DRAWING + "t"))
    if not text.strip():
        return None
    identity = shape.find("p:nvSpPr/p:cNvPr", NS)
    transform = shape.find("p:spPr/a:xfrm", NS)
    placeholder = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
    font_ref = shape.find("p:style/a:fontRef", NS)
    body_style = body.find("a:bodyPr", NS)
    list_style = body.find("a:lstStyle", NS)
    body_record = dict(body_style.attrib) if body_style is not None else None
    if body_style is not None:
        fitting = next((option for option in body_style if option.tag in (
            DRAWING + "noAutofit", DRAWING + "normAutofit", DRAWING + "spAutoFit",
        )), None)
        if fitting is not None:
            body_record["fit"] = {"kind": fitting.tag.split("}")[-1], **fitting.attrib}
    paragraphs = []
    for paragraph in body.findall("a:p", NS):
        runs = []
        for element in paragraph:
            kind = element.tag.split("}")[-1]
            if kind not in ("r", "fld", "br"):
                continue
            row = {
                "kind": {"r": "run", "fld": "field", "br": "break"}[kind],
                "text": element.findtext("a:t", default="", namespaces=NS),
                "style": character_properties(element.find("a:rPr", NS)),
            }
            if kind == "fld":
                row["field_type"] = element.get("type")
            runs.append(row)
        paragraphs.append({
            "style": paragraph_properties(paragraph.find("a:pPr", NS)),
            "runs": runs,
            "end_style": character_properties(paragraph.find("a:endParaRPr", NS)),
        })
    return {
        "text": text,
        "own_transform": E.tostring(transform, encoding="unicode") if transform is not None else None,
        "shape_id": identity.get("id") if identity is not None else None,
        "shape_name": identity.get("name") if identity is not None else None,
        "placeholder": dict(placeholder.attrib) if placeholder is not None else None,
        "font_reference": font_ref.get("idx") if font_ref is not None else None,
        "body": body_record,
        "list_defaults": {
            item.tag.split("}")[-1]: paragraph_properties(item)
            for item in list_style
            if item.tag.split("}")[-1].endswith("pPr") or item.tag == DRAWING + "defPPr"
        } if list_style is not None else {},
        "paragraphs": paragraphs,
    }


def master_font_theme(archive, chain, members, themes):
    """Record base font scheme tokens without resolving effective glyphs."""
    if chain[-1]["source"] != "master":
        return None
    part = related_part(archive, chain[-1]["part"], "theme", members)
    if part is None:
        return None
    if part not in themes:
        root = E.fromstring(archive.read(part))
        scheme = root.find("a:themeElements/a:fontScheme", NS)
        if scheme is None:
            return None
        families = {}
        for role in ("majorFont", "minorFont"):
            family = scheme.find(f"a:{role}", NS)
            if family is not None:
                families[role] = {
                    "fonts": font_declarations(family),
                    "by_script": {
                        entry.get("script"): entry.get("typeface")
                        for entry in family.findall("a:font", NS)
                    },
                }
        themes[part] = {"name": scheme.get("name"), **families}
    return part


def inspect(path):
    result={'source':path.name,'sha256':sha(path),'inference':'Inspect rendered pages before approving a style profile.'}
    if path.suffix.lower()=='.pptx':
        with zipfile.ZipFile(path) as z:
            pr=E.fromstring(z.read('ppt/presentation.xml'));size=pr.find('{'+P+'}sldSz')
            result['size_emu']=dict(size.attrib);result['aspect_ratio']=int(size.get('cx'))/int(size.get('cy'))
            fonts=collections.Counter();colors=collections.Counter();sizes=collections.Counter();pages=[]
            canvas = (int(size.get('cx')), int(size.get('cy')))
            members, media_hashes, upstream, font_themes = set(z.namelist()), {}, {}, {}
            for part in ordered_slides(z):
                root = E.fromstring(z.read(part))
                blocks = []
                for shape in root.findall(".//p:sp", NS):
                    block = text_block(shape)
                    if block is not None:
                        blocks.append(block)
                for e in root.iter():
                    if e.tag in ['{'+A+'}latin','{'+A+'}ea'] and e.get('typeface'):fonts[e.get('typeface')]+=1
                    if e.tag=='{'+A+'}srgbClr':colors[e.get('val')]+=1
                    if e.get('sz'):sizes[e.get('sz')]+=1
                layers = visual_layers(z, part, root, members, media_hashes, canvas)
                chain = background_chain(z, part, layers, members, media_hashes, upstream)
                pages.append({
                    'page': len(pages) + 1,
                    'text_blocks': blocks,
                    'pictures': len(root.findall('.//{' + P + '}pic')),
                    'visual_layers': layers,
                    'background_chain': chain,
                    'master_font_theme': master_font_theme(z, chain, members, font_themes),
                })
            result.update(pages=pages, theme_font_schemes=font_themes,
                          explicit_fonts=fonts.most_common(),explicit_colors=colors.most_common(20),explicit_font_sizes_hundredths_pt=sizes.most_common(),
                          media_count=sum(n.startswith('ppt/media/') for n in z.namelist()),warning='Inherited theme/master styling and grouped transforms require rendered inspection; these are explicit values only.')
    elif path.suffix.lower()=='.pdf':
        try:
            import pymupdf
        except ModuleNotFoundError as error:
            if error.name != 'pymupdf':
                raise
            import fitz as pymupdf
        with pymupdf.open(path) as doc:result['pages']=[{'page':i+1,'size_points':[p.rect.width,p.rect.height],'text':p.get_text()} for i,p in enumerate(doc)]
    else:
        from PIL import Image
        with Image.open(path) as im:
            result.update(size_pixels=list(im.size),mode=im.mode,dominant_colors=[{'rgb':list(rgb),'count':count} for count,rgb in sorted(im.convert('RGB').resize((160,90)).getcolors(160*90),reverse=True)[:12]])
            result['warning']='Pixels do not prove font identity or editable object geometry. Inspect the image itself.'
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reference',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():raise FileExistsError('Use a new evidence filename')
    a.out.parent.mkdir(parents=True,exist_ok=True);save(a.out,inspect(a.reference));print('Reference evidence written locally. Review actual page visuals next.')
