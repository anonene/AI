"""Normalize native editable picture crops without changing their visible frame.

Run on the canonical svg_output directory, then refresh and inspect HTML.
Only the one-image, zero-origin, preserveAspectRatio=none crop form is accepted.
"""
import argparse
from pathlib import Path
import xml.etree.ElementTree as E
NS='http://www.w3.org/2000/svg'
E.register_namespace('',NS)

def normalize_file(path):
    root=E.parse(path).getroot();changed=False
    parents={c:p for p in root.iter() for c in p}
    for node in list(root.iter(f'{{{NS}}}svg')):
        if node is root:continue
        children=list(node)
        if len(children)!=1 or children[0].tag!=f'{{{NS}}}image':
            raise ValueError('Nested SVG must contain one picture: '+str(path))
        im=children[0]
        if node.get('preserveAspectRatio')!='none' or im.get('preserveAspectRatio')!='none' or float(im.get('x',0))!=0 or float(im.get('y',0))!=0:
            raise ValueError('Unsupported crop geometry: '+str(path))
        iw,ih=float(im.get('width')),float(im.get('height'))
        # Scaling the viewport alone would distort clip paths in pixel coordinates.
        # Normalized clips remain valid; other forms need deliberate authoring.
        if (iw,ih)!=(1.0,1.0) and any(el.get('clip-path') for el in [node,im]):
            raise ValueError('Pixel-coordinate clip needs matching path normalization; source left unchanged: '+str(path))
        x,y,w,h=map(float,node.get('viewBox').split())
        if min(iw,ih,w,h)<=0 or x<0 or y<0 or x+w>iw+1e-5 or y+h>ih+1e-5:
            raise ValueError('Crop must be filled by its source picture: '+str(path))
        node.set('viewBox',' '.join(format(v,'.12g') for v in (x/iw,y/ih,w/iw,h/ih)))
        im.set('width','1');im.set('height','1');im.attrib.pop('id',None)
        role=node.attrib.pop('data-pptx-role',None) or im.attrib.pop('data-pptx-role',None)
        im.attrib.pop('data-pptx-role',None)
        opacity=node.attrib.pop('opacity',None)
        if role or opacity:
            attr={'id':node.get('id','picture')+'-appearance','data-pptx-bounds':' '.join(node.get(k) for k in ('x','y','width','height'))}
            if role:attr['data-pptx-role']=role
            if opacity:attr['opacity']=opacity
            group=E.Element(f'{{{NS}}}g',attr);parent=parents[node];index=list(parent).index(node)
            parent.remove(node);group.append(node);parent.insert(index,group)
        changed=True
    if changed:path.write_text(E.tostring(root,encoding='unicode'),encoding='utf-8')
    return changed

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('directory',type=Path);a=ap.parse_args()
    print('Normalized',sum(normalize_file(p) for p in sorted(a.directory.glob('*.svg'))),'SVG files')
