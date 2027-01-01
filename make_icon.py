from PIL import Image, ImageDraw, ImageFont
import os
S=1024
img=Image.new('RGBA',(S,S),(0,0,0,0))
d=ImageDraw.Draw(img)
# rounded-square tile with gradient (vertical)
top=(38,41,48); bot=(13,14,18)
tile=Image.new('RGBA',(S,S),(0,0,0,0))
td=ImageDraw.Draw(tile)
for y in range(S):
    t=y/(S-1)
    c=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3))
    td.line([(0,y),(S,y)], fill=c+(255,))
mask=Image.new('L',(S,S),0)
md=ImageDraw.Draw(mask)
md.rounded_rectangle([4,4,S-5,S-5], radius=210, fill=255)
img.paste(tile, (0,0), mask)
d=ImageDraw.Draw(img)
# border
d.rounded_rectangle([6,6,S-7,S-7], radius=208, outline=(72,76,88,255), width=6)
# blue N left stroke + diagonal + right stroke (rounded, bold)
B=(53,116,240,255)
x0,y0,x1,y1=210,300,560,724
w=118
d.rounded_rectangle([x0,y0,x0+w,y1], radius=w//2, fill=B)
d.rounded_rectangle([x1-w,y0,x1,y1], radius=w//2, fill=B)
d.line([(x0+w//2,y0+70),(x1-w//2,y1-70)], fill=B, width=w)
for cx,cy in [(x0+w//2,y0+70),(x1-w//2,y1-70)]:
    d.ellipse([cx-w//2,cy-w//2,cx+w//2,cy+w//2], fill=B)
# console dollar + underscore, bottom right
try:
    font=ImageFont.truetype(r'C:\Windows\Fonts\consola.ttf', 300)
except Exception:
    font=ImageFont.load_default()
d.text((600,560),'$_', font=font, fill=(230,232,235,255))
img.save('nova.ico', format='ICO', sizes=[(16,16),(20,20),(24,24),(32,32),(40,40),(48,48),(64,64),(128,128),(256,256)])
img.save('nova_icon_1024.png')
img.resize((256,256)).save('nova_icon.png')
print('ico bytes', os.path.getsize('nova.ico'))
print('png ok')
