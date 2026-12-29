"""Mette i caratteri e l'indirizzo del servizio versioni dentro la pagina. uso: cuci.py <uscita> [fonte]
Crea anche <uscita>-tv.html per il browser della PS5: stessa pagina, tutto più grande e senza le cose che lì mancano (misurate sul 14.42: caratteri a peso variabile, font-stretch, linear())."""
import base64,pathlib,re,sys
q=pathlib.Path(__file__).parent; S=1.4; f64=lambda n:base64.b64encode((q/n).read_bytes()).decode()
def tv(s):
    a,css,b=re.match(r'(.*?<style>)(.*?)(</style>.*)',s,re.S).groups()
    n=lambda x:f'{x:.3f}'.rstrip('0').rstrip('.')
    # la custodia è deformata con matrici misurate su 906x1400: lì cresce la scala, non i pixel
    ferme=re.compile(r'(?:906|1400)px\*var\(--k\w*\)|\.custodia \.(?:stampa|guscio|dorsino)\{[^}]*\}'); parti=[]; i=0
    ing=lambda x:re.sub(r'(--k:)(\.\d+)',lambda m:m[1]+n(float(m[2])*S),re.sub(r'(?<![\w#.])(-?\d*\.?\d+)px',lambda m:n(float(m[1])*S)+'px',x))
    for m in ferme.finditer(css): parti+=[ing(css[i:m.start()]),m[0]]; i=m.end()
    css=''.join(parti)+ing(css[i:])
    css=re.sub(r'@font-face\{[^}]*\}\n?','',css); L=(100,108,112,120)
    css=re.sub(r'font-stretch:(\d+)%',lambda m:f'font-family:Hubot{min(L,key=lambda x:abs(x-int(m[1])))},Arial,sans-serif',css)
    css,k=re.subn(r'--molla:linear\([^;}]*\)','--molla:cubic-bezier(.3,1.3,.5,1)',css); assert k==1 and 'linear(0,' not in css
    css,k=re.subn(r'--d:Hubot,','--d:Hubot100,',css); assert k==1
    pesi=[*((f'Hubot{l}',f'hubot{l}-700',700) for l in L),('Hubot120','hubot120-800',800),*(('Mona',f'mona-{p}',p) for p in(400,600,700))]
    facce=''.join(f'@font-face{{font-family:{fam};src:url(data:font/woff2;base64,{f64(file+".woff2")}) format("woff2");font-weight:{p}}}\n' for fam,file,p in pesi)
    a,k=re.subn(r'<html lang="it">',f'<html lang="it" class="tv pad" data-tv="{S}">',a); assert k==1
    return a+'\n'+facce+css+b
def cuci(s):
    for n in('hubot-sans-var','mona-sans-var'): s=s.replace(f'[[{n}]]','data:font/woff2;base64,'+f64(f'{n}.woff2'))
    for n in('ps5','ps4'): s=s.replace(f'[[{n}-guscio]]','data:image/webp;base64,'+f64(f'{n}-guscio.webp'))
    s=s.replace('[[fonte]]',sys.argv[2] if len(sys.argv)>2 else ''); assert '[[' not in s.split('<script>')[1].split('\n')[1]; return s
s=(q/'sorgente.html').read_text('utf8'); u=pathlib.Path(sys.argv[1]); u.write_text(cuci(s),'utf8'); u.with_name(u.stem+'-tv.html').write_text(cuci(tv(s)),'utf8')
