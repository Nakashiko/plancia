"""La grafica è quella chiesta il 31/12/2026, TV come la PS5 e telefono come PS App: si misura sulla pagina vera, schermata per schermata, in scuro e in chiaro.
Un carattere in tre pesi, cinque misure, tre raggi, niente sfumature o sfocature, l'ombra solo sotto il gioco in evidenza sul telefono, niente maiuscole; i tasti sempre scritti sulla TV.
uso: prova_grafica.py <pagina.html> <pagina-tv.html> <risposta di /api/console>"""
import json,os,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from file_finti import Finti
from playwright.sync_api import sync_playwright
P,T=(pathlib.Path(a).read_text('utf8') for a in sys.argv[1:3]); dati=pathlib.Path(sys.argv[3]).read_text('utf8'); esiti=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
MIS="""()=>{const f={},r={},peso={},no=[],fam={};for(const e of document.querySelectorAll('body *')){if(!e.getClientRects().length||e.closest('svg,.custodia'))continue;const s=getComputedStyle(e),chi=e.tagName+'.'+e.className;
if([...e.childNodes].some(x=>x.nodeType==3&&x.textContent.trim())&&parseFloat(s.fontSize)>0&&!e.closest('.giorni')){f[s.fontSize]=chi;peso[s.fontWeight]=chi;fam[s.fontFamily.split(',')[0]]=chi;if(s.textTransform=='uppercase'&&!e.matches('kbd'))no.push(chi+' maiuscolo')}
if(s.borderTopLeftRadius!='0px')r[s.borderTopLeftRadius]=chi;if(s.filter!='none'||s.backdropFilter&&s.backdropFilter!='none')no.push(chi+' filtro');if(/gradient/.test(s.backgroundImage)&&!e.closest('.nastro'))no.push(chi+' sfumatura');if(/rgb.* [1-9]\\d*px [1-9]\\d*px/.test(s.boxShadow)&&!/ 0px 0px 0px /.test(s.boxShadow))e.matches('.arte')||no.push(chi+' ombra')}
return{f,r,peso,fam,no,over:[document.documentElement.scrollWidth-innerWidth],corti:$$('main p,main li,main dd,main h2,main b,main span').filter(e=>e.getClientRects().length&&getComputedStyle(e).display!='inline'&&getComputedStyle(e).overflow=='visible'&&!e.closest('.nastro,.giorni,.capo,.custodia')&&e.scrollHeight>e.clientHeight*1.25+3).map(e=>e.tagName+'.'+e.className+' '+e.textContent.slice(0,40))}}"""
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True)
    for nome,pag,k,tv in(('TV',T,{'viewport':{'width':1540,'height':700}},1),('telefono',P,{'viewport':{'width':402,'height':780},'is_mobile':True,'has_touch':True},0),('computer',P,{'viewport':{'width':1366,'height':800}},0)):
        for tema in('scuro','chiaro'):
            F=Finti(bool(tv)); err=[]; x=b.new_context(reduced_motion='reduce',locale='it-IT',**k); x.add_init_script(f"localStorage.lingua='{'it' if tema=='scuro' else 'en'}';localStorage.tema='{tema}';localStorage.chiave='a'.repeat(32)"); g=x.new_page(); g.on('pageerror',lambda e:err.append(str(e)[:200]))
            def rete(q):
                u=q.request.url
                if '/api/file/' in u: s,t=F(u.split('/api/file/')[1],q.request.post_data,'' if tv else 'a'*32); return q.fulfill(status=s,body=t,content_type='application/json')
                if u.endswith('/api/console'): return q.fulfill(body=dati,content_type='application/json')
                if u.split('#')[0].endswith(':9190/'): return q.fulfill(body=pag,content_type='text/html; charset=utf-8')
                q.fulfill(status=404,body='')
            g.route('**/*',rete); g.goto('http://127.0.0.1:9190/'); g.wait_for_timeout(700); f,r,peso,fam,no,over,tasti=set(),set(),set(),set(),[],0,[]
            for v in('stato','spazio','file','scarica','versioni','diagnosi'):
                g.evaluate(f"()=>vai('{v}','','',true)"); g.wait_for_timeout(250); z=g.evaluate(MIS); f|=set(z['f']); r|=set(z['r']); peso|=set(z['peso']); fam|=set(z['fam']); no+=[v+': '+n for n in z['no']]+[v+': testo sopra ad altro, '+n for n in z['corti']]; over=max(over,*z['over'])
                if tv: tasti.append(g.evaluate("()=>{const f=$('#ft').getBoundingClientRect();return f.height>10&&f.bottom<=innerHeight&&$('#ft').children.length>0&&$('#ft').scrollWidth<=$('#ft').clientWidth+1}"))
            ok(f'{nome}, {tema}: un carattere, tre pesi, cinque misure, tre raggi',len(f)<=5 and len(r)<=3 and peso<={'300','400','600'} and len(fam)==1,(f,r,peso,fam)); ok(f'{nome}, {tema}: niente ombre, sfumature, filtri o maiuscole, e nessun testo sopra a un altro',not no,no[:6]); ok(f'{nome}, {tema}: niente esce di lato, nessun errore',over<=0 and not err,(over,err))
            z=g.evaluate("()=>{const c=$('#diagnosi .capo');if(!c?.getClientRects().length)return 0;const q=[...c.querySelectorAll('.q>*')].pop().getBoundingClientRect(),r=document.createRange();r.selectNodeContents([...c.querySelectorAll('.q>*')].pop());return[Math.round(r.getBoundingClientRect().right),Math.round(c.querySelector('.q').getBoundingClientRect().right)]}")
            ok(f'{nome}, {tema}: in Diagnosi «oggi» resta nella sua colonna, nelle due lingue',not z or z[0]<=z[1]+1,z)
            if tv: ok(f'TV, {tema}: in ogni schermata i tasti sono scritti in basso, interi',all(tasti) and len(tasti)==6,tasti)
            x.close()
    b.close()
print(sum(esiti),'su',len(esiti)); sys.exit(not all(esiti))
