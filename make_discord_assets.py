
from PIL import Image, ImageDraw, ImageFilter
import math, os

OUT='discord_assets'
os.makedirs(OUT, exist_ok=True)

def rounded_canvas(size, radius, fill):
    im = Image.new('RGBA', (size,size), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,size-1,size-1], radius, fill=fill)
    return im

def gradient_tile(size):
    # vertical gradient dark navy -> near black, like app icon
    top=(24,32,54); bot=(13,16,24)
    base=Image.new('RGBA',(size,size))
    px=base.load()
    for y in range(size):
        t=y/max(1,size-1)
        c=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3))+(255,)
        for x in range(size):
            px[x,y]=c
    return base

def paste_center(base, tile, size, inset):
    t=tile.getbbox()
    tile=tile.crop(t)
    th=max(1,tile.size[1])
    scale=(size-inset*2)/max(1,tile.size[0])
    nw=int(tile.size[0]*scale); nh=int(th*scale)
    tile=tile.resize((nw,nh), Image.LANCZOS)
    mask=Image.new('L',(nw,nh),0)
    md=ImageDraw.Draw(mask)
    # simple rounded mask approximation: full rect (tile already clipped by its own alpha)
    base.alpha_composite(tile, ((size-nw)//2,(size-nh)//2))
    return base

# ---------- LARGE : nova_logo 512x512 ----------
S=512
base=gradient_tile(S)
# subtle glow behind N
glow=Image.new('RGBA',(S,S),(0,0,0,0))
gd=ImageDraw.Draw(glow)
gd.ellipse([S*0.18,S*0.10,S*0.82,S*0.90], fill=(53,116,240,70))
glow=glow.filter(ImageFilter.GaussianBlur(40))
base=Image.alpha_composite(base, glow)
# draw big N using the existing icon's N? Reuse nova_icon.png cropped center as art
src=Image.open('nova_icon.png').convert('RGBA')
# nova_icon already has tile+N+//$_ ; place it centered with padding on a transparent bg so Discord shows clean art
canvas=Image.new('RGBA',(S,S),(0,0,0,0))
art=src.resize((S-40,S-40), Image.LANCZOS)
canvas.alpha_composite(art,(20,20))
canvas.save(os.path.join(OUT,'nova_logo.png'))
print('nova_logo.png', canvas.size)

# ---------- SMALL : nova_icon 512x512 ----------
# tighter crop: just the N tile large, transparent padding smaller
canvas2=Image.new('RGBA',(S,S),(0,0,0,0))
art2=src.resize((S-16,S-16), Image.LANCZOS)
canvas2.alpha_composite(art2,(8,8))
canvas2.save(os.path.join(OUT,'nova_icon.png'))
print('nova_icon.png', canvas2.size)

# also a zip for convenience
import zipfile
with zipfile.ZipFile(os.path.join(OUT,'nova_discord_assets.zip'),'w',zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(OUT,'nova_logo.png'),'nova_logo.png')
    z.write(os.path.join(OUT,'nova_icon.png'),'nova_icon.png')
print('zip done')
