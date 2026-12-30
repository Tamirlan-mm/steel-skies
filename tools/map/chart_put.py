"""Put the finished sheets and cases into the game's assets, with the way Godot is to pack them: lossy WebP with mipmaps for what is looked
at, unspoilt for the bumps.     python tools/map/chart_put.py <folder of chart_rkka.py, chart_heer.py, chart_case.py, chart_hand.py> <assets/places/malinava>"""
import os, shutil, sys
src, dst = sys.argv[1:3]
for f in sorted(os.listdir(src)):
    if not f.startswith('chart_') or not f.endswith(('.webp', '.png', '.json')): continue
    shutil.copyfile(f'{src}/{f}', f'{dst}/{f}.new'); os.replace(f'{dst}/{f}.new', f'{dst}/{f}')      # never in place: the assets are hard links
    if f.endswith('.json') or os.path.exists(f'{dst}/{f}.import'): continue
    open(f'{dst}/{f}.import', 'w').write(f'''[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/places/malinava/{f}"

[params]

compress/mode={0 if f.endswith('.png') else 1}
compress/high_quality=false
compress/lossy_quality=0.88
compress/normal_map=2
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=1
process/fix_alpha_border=false
process/premult_alpha=false
process/size_limit=0
detect_3d/compress_to=0
''')
print(sorted(f for f in os.listdir(dst) if f.startswith('chart_')))
