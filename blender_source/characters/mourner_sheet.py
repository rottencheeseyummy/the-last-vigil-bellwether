"""python mourner_sheet.py out.png cols img...   contact sheet"""
import sys
from PIL import Image
out, cols, *f = sys.argv[1:]; cols = int(cols); im = [Image.open(x).convert('RGB') for x in f]; w, h = im[0].size; r = -(-len(im)//cols)
s = Image.new('RGB', (w*cols, h*r))
for i, m in enumerate(im): s.paste(m.resize((w, h)), ((i % cols)*w, (i//cols)*h))
if s.width > 1900: s = s.resize((1900, int(s.height*1900/s.width)), Image.LANCZOS)
s.save(out)
