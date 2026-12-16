"""CAD35 assembly resolver: reuse the verified CAD34 asset locations, replace only belt."""
import json
from cad34_assembly import load as load34,active,pair
from cad07_body_reference import npz
def load(project,m):
    old=json.loads((project/'generated'/'CAD34'/'manifest.json').read_text(encoding='utf-8'))
    if m['revision']!='CAD35' or old['revision']!='CAD34':raise ValueError('Wrong baseline')
    parts=load34(project,old);parts.pop(old['belt_asset'])
    n=m['belt_asset'];parts[n]=npz(project/'generated'/'CAD35'/(n+'.npz'),m['assets'][n]['sha256'])
    return parts
