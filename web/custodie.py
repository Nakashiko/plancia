"""Disegna le custodie vuote (ps5-guscio.webp, ps4-guscio.webp): forme semplici, nessun marchio e nessuna foto. uso: custodie.py [cartella]"""
import pathlib,sys
from PIL import Image,ImageChops,ImageDraw,ImageFilter
W,H,K=604,933,4; dove=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path(__file__).parent
# angoli in pixel: fuori = tutta la custodia, dorso e fronte = le due finestre da cui si vede la stampa, fascia = la striscia in alto
MISURE={
 'ps5':dict(fuori=[(5,26),(9,14),(20,9),(52,7),(588,39),(597,43),(600,52),(600,829),(597,838),(588,843),(66,925),(46,926),(22,921),(9,913),(5,903)],fascia=[(52,29),(587,54),(587,143),(52,128)],dorsino=[(6,32),(52,29),(52,232),(6,232)],fronte=[(52,129),(586,144),(586,826),(52,901)],dorso=[(6,234),(51,234),(51,901),(6,896)],chiaro=(250,251,252),scuro=(226,230,235)),
 'ps4':dict(fuori=[(3,26),(7,14),(18,9),(50,7),(590,39),(600,43),(603,52),(603,829),(600,838),(590,843),(66,925),(44,926),(18,921),(7,913),(3,903)],fascia=[(50,29),(591,54),(591,138),(47,123)],dorsino=[(4,32),(50,29),(47,237),(4,237)],fronte=[(48,124),(591,139),(591,835),(58,910)],dorso=[(4,239),(47,239),(57,908),(4,898)],chiaro=(24,132,214),scuro=(38,62,150))}
def poli(p,k=0):
    m=Image.new('L',(W*K,H*K),0); ImageDraw.Draw(m).polygon([(x*K,y*K) for x,y in p],fill=255); return m
def sfuma(a,b,orizz=False):
    g=Image.linear_gradient('L'); g=(g.rotate(90) if orizz else g).resize((W*K,H*K)); return Image.composite(Image.new('RGB',g.size,b),Image.new('RGB',g.size,a),g)
def custodia(m):
    f=poli(m['fuori']); im=sfuma((70,150,255),(0,92,222)); d=ImageDraw.Draw(im)
    # plastica: un filo di luce sul bordo esterno, un'ombra su quello interno
    dentro=f.filter(ImageFilter.MinFilter(9)); im.paste((150,200,255),(0,0),ImageChops.subtract(f,dentro).filter(ImageFilter.GaussianBlur(K)))
    im.paste(sfuma(m['scuro'],m['chiaro'],True),(0,0),poli(m['fascia'])); im.paste(m['scuro'],(0,0),poli(m['dorsino']))
    for p in(m['fronte'],m['dorso']): d.line([(x*K,y*K) for x,y in p+p[:1]],fill=(0,70,176),width=K*2)
    a=f
    for p in(m['fronte'],m['dorso']): a=ImageChops.subtract(a,poli(p))
    im.putalpha(a); return im.resize((W,H),Image.LANCZOS)
if __name__=='__main__':
    for n,m in MISURE.items(): custodia(m).save(dove/f'{n}-guscio.webp',quality=88,method=6)
