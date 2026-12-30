"""L'avviso «È uscita Plancia» nella pagina: quando compare, cosa dice, come si aggiorna e come si spegne.
uso: prova_nuova_pagina.py <pagina.html> <pagina-tv.html> [cartella foto]"""
import json,os,pathlib,sys,time,urllib.parse
from playwright.sync_api import sync_playwright
P,T=(pathlib.Path(x).read_text('utf8') for x in sys.argv[1:3]); foto=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else None; esiti=[]; err=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
NOTE='**Titolo**\n\nRiga sciolta\n- **Uno** con `codice` e [un collegamento](https://esempio.it/x)\n- Due <img src=x onerror=alert(1)>\n'+''.join(f'- Voce {i}\n' for i in range(3,12))
MIO={'file':'/data/pldmgr/payloads/plancia/plancia.elf','posto':'plancia','nome':'Plancia','id':'plancia','segno':'','ver':'0.19','app':'','da':'r','letta':'c','corre':1,'vecchia':0,'data':1}
def dati(**k): return{'modulo':'0.19','nato':1,'fw':'14.42','fwn':0x14420000,'libero':100*10**9,'totale':600*10**9,'conto':1,'letti':int(time.time()),'db':True,'misura':False,'ftp':True,'elf':True,'riquadro':True,'sm':True,'indirizzo':'192.168.7.20','programmi':[],'errori':[],'avvio':None,'titoli':[],**k}
class S: d=dati(); nu={}; stato=200; chiesti=[]; codice=False
def apri(b,testo,nu,lingua='it',d=None,stato=200,**k):
    S.d=d or dati(); S.nu=dict({'controlla':True,'ver':'v0.20','data':'2026-12-31','note':NOTE},**nu); S.stato=stato; S.chiesti=[]; S.codice=False
    x=b.new_context(reduced_motion='reduce',locale='it-IT',**k); x.add_init_script(f"localStorage.lingua='{lingua}'"); g=x.new_page(); g.on('pageerror',lambda e:err.append(str(e)[:300]))
    def r(q):
        u=q.request.url.split('#')[0]; c=dict(urllib.parse.parse_qsl(q.request.post_data or '')); J=lambda o,n=200:q.fulfill(status=n,body=json.dumps(o),content_type='application/json')
        if u.endswith('/api/console'): return J(S.d)
        if u.endswith(':9190/'): return q.fulfill(body=testo,content_type='text/html; charset=utf-8')
        if '/api/' in u: S.chiesti.append((u.split('/api/')[1],c))
        if u.endswith('/api/nuova'):
            if 'controlla' in c:
                if S.codice: return J({'errore':'chiave'},401)
                if S.stato==409: return J({'errore':'non_salvata'},409)
                S.nu['controlla']=c['controlla']=='si'
            return J(S.nu) if S.stato!=500 else q.fulfill(status=500,body='')
        if u.endswith('/api/file/guarda'): return J({'tipo':'progetto','repo':'Nakashiko/plancia','ver':'v0.20','data':'2026-12-31','prova':False,'file':[{'n':'plancia_v0.20.elf','b':3_000_000,'url':'https://github.com/x','sha':'a'*64}]})
        if u.endswith('/api/file/elenco'): return J({'posti':[],'voci':[]})
        if u.endswith('/api/file/catalogo'): return J({'sources':[{'id':'n','name':'N','url':'https://a.it/p.json','payloads':[{'id':'plancia','name':'Plancia','version':'0.20'}]}]})
        if u.endswith('/api/file/installa'): return J({'ok':True,'version':'0.20'})
        q.fulfill(status=404,body='')
    g.route('**/*',r); g.set_default_timeout(6000); g.goto('http://127.0.0.1:9190/'); g.wait_for_function('()=>D!=VUOTA'); g.wait_for_timeout(500); return x,g
def croce(g): g.keyboard.press('Shift'); g.mouse.move(700,300); g.mouse.click(700,300)
def su(g,sel): # con le frecce, dai dettagli, fino a quel pulsante; poi croce
    g.evaluate("()=>casaV('stato')"); g.keyboard.press('Shift')
    for _ in range(3):
        if g.evaluate("()=>!!document.activeElement.closest('.det')"): break
        g.keyboard.press('ArrowRight'); g.wait_for_timeout(60)
    for _ in range(8):
        g.wait_for_timeout(60)
        if g.evaluate("s=>{const e=$(s);return!!e&&(e==document.activeElement||e.classList.contains('scelto'))}",sel): break
        g.keyboard.press('ArrowDown')
    else: raise SystemExit('NO   con le frecce non si arriva a '+sel)
    g.wait_for_timeout(350); r=g.evaluate("s=>{const r=$(s).getBoundingClientRect();return r.top>=0&&r.bottom<=$('.piede').getBoundingClientRect().top}",sel); g.mouse.move(700,300); g.mouse.click(700,300); return r
FARE="()=>compiti.map(c=>c.k)"
def scatta(g,n):
    if foto: g.screenshot(path=str(foto/f'nuova-{n}.png'))
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True); tv=dict(viewport={'width':1540,'height':700}); tel=dict(viewport={'width':393,'height':780},is_mobile=True,has_touch=True)
    x,g=apri(b,T,{},**tv); z=g.evaluate("()=>[compiti[0].k,compiti[0].t,[...$$('#stato .voce')].some(v=>v.textContent.includes('È uscita Plancia 0.20'))]"); ok('se è uscita una Plancia nuova è la prima cosa da fare',z==['plancia','È uscita Plancia 0.20',True],z)
    g.evaluate("()=>scegliV('stato','c-plancia')"); g.wait_for_timeout(200); scatta(g,'1tv'); z=g.evaluate("()=>[$('#stato .det').innerText,$$('#stato .det li').length,$$('#stato .det img').length,$('#stato .det [data-fai]').getBoundingClientRect().bottom<$('.piede').getBoundingClientRect().top]"); ok('dice la tua, la nuova, il giorno e le novità; il pulsante si vede subito','La tua è la 0.19' in z[0] and '31 dicembre' in z[0] and 'Uno con codice e un collegamento' in z[0] and 'Riga sciolta' not in z[0] and z[1]==4 and z[2]==0 and z[3],z)
    z=g.evaluate("""()=>{const n=NU.note;NU.note=Array(9).fill('- **Parola** '+'molto lunga davvero '.repeat(20)).join('\\n')+'\\n- x';stato();const d=$('#stato .det'),r=[d.scrollHeight<=d.clientHeight,$$('#stato .det li').length,$('#stato .det li').textContent.length<=89];
      NU.note='- Una frase che finisce qui. E una seconda.\\n- **Nome** (`v1.2`): il resto';stato();r.push([...$$('#stato .det li')].map(e=>e.textContent));NU.note=n;stato();return r}"""); ok('novità lunghe: in breve, e sulla TV ci stanno tutte',z==[True,4,True,['Una frase che finisce qui','Nome (v1.2): il resto']],z)
    ok('una domanda sola per apertura',[c for c in S.chiesti if c[0]=='nuova']==[('nuova',{})],S.chiesti); g.evaluate("()=>{firma='';carica()}"); g.wait_for_timeout(400); ok('e non la rifà a ogni lettura',len([c for c in S.chiesti if c[0]=='nuova'])==1,S.chiesti)
    croce(g); g.wait_for_timeout(500); z=g.evaluate("()=>[RM?.passo,$('#domanda').innerText]"); ok('caricata a mano: propone il file da GitHub e non scarica da sola',z[0]=='trovato' and 'plancia_v0.20.elf' in z[1] and [c for c in S.chiesti if c[0]=='file/guarda']==[('file/guarda',{'url':'https://github.com/Nakashiko/plancia'})] and not any('accoda' in c[0] for c in S.chiesti),(z,S.chiesti)); x.close()
    x,g=apri(b,T,{},d=dati(programmi=[MIO]),**tv); g.evaluate("()=>scegliV('stato','c-plancia')"); croce(g); g.wait_for_timeout(500); z=[c for c in S.chiesti if c[0]=='file/installa']; ok('presa da Payload Manager: la aggiorna lui',len(z)==1 and z[0][1]['prog']=='plancia',(z,S.chiesti)); x.close()
    for n,k in(('uguale',{'ver':'v0.19'}),('più vecchia',{'ver':'v0.18'}),('mai letta',{'ver':'','data':'','note':''}),('spento',{'controlla':False})): x,g=apri(b,T,k,**tv); z=g.evaluate(FARE); ok(f'{n}: nessun avviso','plancia' not in z,z); x.close()
    x,g=apri(b,T,{},stato=500,**tv); z=g.evaluate("()=>[compiti.length,!!$('#stato .voce'),!!NU]"); ok('se il controllo non risponde la pagina va avanti',z==[0,True,False],z); x.close()
    # spegnere e riaccendere
    x,g=apri(b,T,{},**tv); g.evaluate("()=>scegliV('stato','console')"); g.wait_for_timeout(150); scatta(g,'2console'); z=g.evaluate("()=>$('#stato .det').innerText"); ok('Console spiega il controllo e l\'indirizzo IP','GitHub vede il tuo indirizzo IP' in z,z); v=su(g,'[data-az="nuova:no"]'); ok('con le frecce si arriva al pulsante, e si vede',v); g.wait_for_timeout(300); z=g.evaluate("()=>[NU.controlla,compiti.some(c=>c.k=='plancia'),!!$('[data-az=\"nuova:si\"]')]"); ok('spento: l\'avviso sparisce e si può riaccendere',z==[False,False,True],z)
    g.evaluate("()=>casaV('stato')"); su(g,'[data-az="nuova:si"]'); g.wait_for_timeout(300); z=g.evaluate("()=>[NU.controlla,compiti[0]?.k]"); ok('riacceso: torna',z==[True,'plancia'],z); S.stato=409; g.evaluate("()=>casaV('stato')"); su(g,'[data-az="nuova:no"]'); g.wait_for_timeout(300); z=g.evaluate("()=>[NU.controlla,$('#domanda').innerText,$('#velina').hidden]"); ok('se non si salva lo dice, e non finge',z[0] is True and 'non ho cambiato niente' in z[1] and not z[2],z); x.close()
    x,g=apri(b,P,{},**tel); S.codice=True; g.tap('[data-i=console]'); g.tap('[data-az="nuova:no"]'); g.wait_for_timeout(300); z=g.evaluate("()=>[RM?.passo,NU.controlla,H.scrollWidth<=innerWidth]"); ok('dal telefono, per spegnerlo, chiede il codice della TV',z[0] and z[1] is True and z[2],z); x.close()
    x,g=apri(b,P,{},'en',**tel); g.tap('[data-i=c-plancia]'); g.wait_for_timeout(200); scatta(g,'3telefono'); z=g.evaluate("()=>$('#stato .det').innerText"); ok('in inglese non resta italiano','Plancia 0.20 is out' in z and 'Yours is 0.19' in z and 'What is new' in z and 'La tua' not in z,z); x.close(); b.close()
ok('nessun errore',not err,err)
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=18 and all(esiti)))
