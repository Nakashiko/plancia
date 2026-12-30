"""I conti della pagina: somme in byte, dischi esterni, richieste al servizio versioni, servizio spento o caduto, primo collegamento, coda non salvata, cartelle enormi.
uso: prova_conti_pagina.py <p.html compilata con l'indirizzo di un servizio> [cartella foto]"""
import json,os,pathlib,re,sys,time
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(pathlib.Path(__file__).parent)); from file_finti import Finti
pag=pathlib.Path(sys.argv[1]).read_text('utf8'); foto=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else None; esiti=[]; err=[]
FONTE=re.search(r"const FONTE='([^']*)'",pag)[1]; assert FONTE,'serve una pagina con il servizio'; SENZA=pag.replace(f"const FONTE='{FONTE}'","const FONTE=''")
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:700],flush=True)
def tit(i,n,dentro,fuori=0,**k): return {'id':f'PPSA{i:05}','nome':n,'ver':'1.00','uri':f'https://x.it/{i}.json','interni':dentro,'esterni':fuori,'secondi':-1,'ultima':'','parziale':0,'hb':0,'esterno':int(fuori>0),'icona':0,'sfondo':0,'creata':'',**k}
def con(t,**k): return {'modulo':'0.0','fw':'14.42','fwn':0x14420000,'libero':100_000_000_000,'totale':200_000_000_000,'letti':1798532946,'db':True,'misura':False,'ftp':True,'elf':True,'riquadro':True,'sm':True,'titoli':t,'programmi':[],'indirizzo':'192.168.1.50','errori':[],'avvio':None,**k}
def buone(g): return {x['id']:{'ver':'01.000.000'} for x in g}
class Tanti(Finti):
    def __init__(s,n,rotta=0): super().__init__(False); s.t['/data/tanti']=1; s.t.update({f'/data/tanti/f{i:05}':3 for i in range(n)}); s.rotta=rotta; s.salvata=True
    def fai(s,verbo,q,v,chiave):
        if verbo=='coda' and chiave: return 200,{'v':0,'serie':'/data/downloads','salvata':s.salvata,'coda':[]}
        st,o=super().fai(verbo,q,v,chiave)
        if verbo=='elenco' and st==200 and v=='/data/tanti':
            da=int(q.get('da') or 0)
            if da and s.rotta: return 409,{'errore':'disco'}
            l=o['voci'][max(0,da-1):]; o['voci'],o['resto']=l[:4000],max(0,len(l)-4000)   # un nome si ripete tra una parte e l'altra: può capitare se la cartella cambia
        return st,o
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True)
    class Prova:
        def __init__(s,dati,dove='',html=pag,F=None,sony=buone):
            s.dati,s.F,s.chieste,s.sony,s.html=dati,F or Finti(False),[],sony,html
            s.x=b.new_context(reduced_motion='reduce',locale='it-IT',viewport={'width':1280,'height':900}); s.x.add_init_script("localStorage.lingua='it';localStorage.chiave='a'.repeat(32)")
            s.g=s.x.new_page(); s.g.on('pageerror',lambda e:err.append(str(e))); s.g.route('**/*',s.rete); s.g.goto('http://127.0.0.1:9190/'+dove); s.g.wait_for_timeout(700)
        def rete(s,q):
            u=q.request.url; j=lambda o,n=200:q.fulfill(status=n,body=json.dumps(o),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
            if u.startswith(FONTE):
                c=json.loads(q.request.post_data)
                if 'programmi' in c: return q.fulfill(status=503,body='')
                s.chieste.append([x['id'] for x in c['giochi']]); r=s.sony(c['giochi']); return j(r) if r is not None and len(c['giochi'])<=300 else j({},400)
            if '/api/file/' in u: st,o=s.F(u.split('/api/file/')[1],q.request.post_data,q.request.headers.get('x-chiave')); return j(json.loads(o),st)
            if u.endswith('/api/console'): return j(s.dati) if s.dati else q.abort()
            if u.split('#')[0].endswith(':9190/'): return q.fulfill(body=s.html,content_type='text/html; charset=utf-8')
            q.fulfill(status=404,body='')
        def __call__(s,js): return s.g.evaluate(js)
        def finche(s,js,t=8):
            f=time.time()+t
            while time.time()<f:
                if (z:=s(js)): return z
                s.g.wait_for_timeout(100)
            return s(js)
        def scatta(s,n):
            if foto: s.g.screenshot(path=str(foto/f'conti-{n}.png'))
        def via(s): s.x.close()
    num="()=>{const d=document.createElement('div');d.innerHTML=(VO.stato.find(x=>x.k=='console')||{det:()=>''}).det();const t=[...d.querySelectorAll('dt')].find(e=>/Titoli/.test(e.textContent));return t?t.nextElementSibling.textContent:''}"
    stati="()=>{const o={};let g='';for(const d of $('#versioni .voci').children)if(d.matches('h2'))g=d.textContent;else if(d.matches('.voce'))(o[g]??=[]).push(d.dataset.i);return o}"
    # i pesi si sommano in byte
    q=Prova(con([tit(1,'Grande',50_000_000_000)]+[tit(100+i,f'App {i:03}',49_000_000) for i in range(100)]),'#spazio')
    n=q(num); ok('cento app da 49 MB fanno 4,9 GB, non zero',n=='101, 54,9 GB',n)
    n=lambda v:q("()=>{const v0=D.conto;D.conto=%d;const x=VISTA.stato().find(x=>x.k=='console').det();D.conto=v0;return x}"%v); ok('dice quando il conto è del disco e non della PS5','nelle Impostazioni la PS5 può mostrarne meno' in n(0) and 'Impostazioni' not in n(1),n(0)[:300])
    a=q("()=>$('#nastro .altro b')?.textContent"); ok('nel disegno del disco i titoli troppo piccoli da vedere stanno con il resto, e il totale torna',a=='50 GB',a)
    a=q("()=>$$('#spazio .voce small').slice(0,2).map(b=>b.textContent)"); ok('ognuna mostra il suo peso',a==['50 GB','49 MB'],a); q.scatta('somma'); q.via()
    q=Prova(con([tit(1,'Diviso',200_000_000,20_000_000),tit(2,'Fuori',5_000_000,7_300_000_000)]),'#spazio')
    a=q("()=>[$$('#spazio .voce:not([data-i^=\"e-\"]) small').map(b=>b.textContent),$$('#spazio .voce[data-i^=\"e-\"] small').map(b=>b.textContent)]"); ok('sui dischi esterni conta solo ciò che sta sui dischi esterni',a==[['0,2 GB'],['7,3 GB','20 MB']],a); q.via()
    # il servizio versioni
    q=Prova(con([tit(i,f'Gioco {i}',2*10**8,5*10**8) for i in range(1,152)])); ok('un gioco diviso tra due dischi si chiede una volta sola',sorted(sum(q.chieste,[]))==[f'PPSA{i:05}' for i in range(1,152)],[len(c) for c in q.chieste]); q.via()
    molti=con([tit(i,f'Gioco {i}',2*10**8) for i in range(1,651)]); conto=lambda s:{k:len(v) for k,v in s.items()}
    q=Prova(molti,'#versioni'); q.finche("()=>V.filter(v=>v[4]=='ok').length>=650",3); s=q(stati); ok('650 giochi: si chiedono a gruppi, e ci sono tutti',all(len(c)<=300 for c in q.chieste) and len(set(sum(q.chieste,[])))==650 and len(s.get('Aggiornati',[]))==650,([len(c) for c in q.chieste],conto(s))); q.via()
    q=Prova(molti,'#versioni',sony=lambda g:None if any(x['id']=='PPSA00400' for x in g) else buone(g)); q.g.wait_for_timeout(900); s=q(stati); ok('se un gruppo non ha risposta, solo quello resta non verificato','PPSA00400' in s.get('Senza una fonte da confrontare',[]) and len(s['Senza una fonte da confrontare'])<=300 and len(s.get('Aggiornati',[]))>=350,conto(s)); q.via()
    q=Prova(con([tit(1,'Uno',2*10**9)]),'#versioni'); prima=q(stati); q.sony=lambda g:None; q.dati=con([tit(1,'Uno',2*10**9),tit(2,'Due',3*10**9)]); q("()=>carica()"); q.g.wait_for_timeout(700); s=q(stati)
    ok('se il servizio cade, «Aggiornati» non resta con la risposta di prima',list(prima)==['Aggiornati'] and list(s)==['Senza una fonte da confrontare'],(prima,s))
    q.sony=buone; q("()=>{vai('stato','console');$('#ric').click()}"); a=q.finche("()=>V.filter(v=>v[4]=='ok').length==2",4); ok('e «Ricontrolla» lo richiede',a,q(stati)); q.via()
    pr=[{'file':'alfa_v1.0.elf','nome':'Alfa','id':'alfa','segno':'','ver':'v1.0','da':'r','letta':'c'}]; testo="()=>{const k=VO.versioni.find(x=>x.k.startsWith('p-')).k;$(`#versioni .voce[data-i=\"${k}\"]`).click();return $('#versioni .det').textContent}"
    q=Prova(con([tit(1,'Uno',2*10**9)],programmi=pr),'#versioni',html=SENZA); a=q(testo); ok('confronto non collegato: per i programmi lo dice, senza dare la colpa a un servizio','collegato' in a and 'non ha risposto' not in a and not q.chieste,a); q.scatta('senza-servizio'); q.via()
    q=Prova(con([tit(1,'Uno',2*10**9)],programmi=pr),'#versioni'); a=q(testo); ok('servizio caduto: lo dice','non ha risposto' in a,a); q.via()
    # la console muta dal primo momento
    q=Prova(None); a=q("()=>$('#tit').textContent"); q.finche("()=>/non risponde/.test($('#tit').textContent)",11); t=q("()=>[$('#tit').textContent,$('#sot').textContent,$('#stato .voce').textContent,$('#stato .det').textContent,$('#stato').dataset.s,$('#pf').textContent]")
    ok('la console non risponde dal primo momento: dopo due tentativi lo dice, e non parla di dati che non ha',a=='Leggo la tua PS5' and 'non risponde' in t[0] and 'dati del' not in t[1] and 'Sto leggendo' not in t[3] and 'non risponde' in t[2] and t[4]=='spenta' and 'non risponde' in t[5],(a,t)); q.scatta('muta')
    q.dati=con([tit(1,'Uno',2*10**9)]); a=q.finche("()=>$('#tit').textContent=='La PS5 è accesa'",10); ok('e quando torna si riprende da sola',a and q(num)=='1, 2 GB',q(num)); q.via()
    # la coda
    F=Tanti(0); q=Prova(con([tit(1,'Uno',2*10**9)]),'#scarica',F=F); a=q("()=>$('#ss').textContent"); F.salvata=False; q("()=>leggiS()"); q.g.wait_for_timeout(300); t=q("()=>$('#ss').textContent"); ok('coda non salvata sul disco: avvisa, e solo in quel caso','salvare la coda' not in a and 'salvare la coda' in t,(a,t)); q.scatta('coda'); q.via()
    # cartelle enormi
    apri="()=>apriF('/data/tanti')"; visto="()=>[VF.length,new Set(VF.map(x=>x.n)).size,$('#fs').textContent,VF.at(-1)?.n]"
    q=Prova(con([tit(1,'Uno',2*10**9)]),'#file',F=Tanti(9005)); q(apri); q.g.wait_for_timeout(1000); a=q(visto); ok('9.005 file: li apre tutti, una volta sola',a[:2]==[9005,9005] and '9.005' in a[2] and a[3]=='f09004',a)
    q("()=>{$('#fe').scrollTop=1e7}"); q.g.wait_for_timeout(300); n=q("()=>tessere().length"); ok('e continua a disegnarne pochi per volta',n<1000,n); q.via()
    q=Prova(con([tit(1,'Uno',2*10**9)]),'#file',F=Tanti(9005,1)); q(apri); q.g.wait_for_timeout(700); a=q(visto); ok('se una parte non arriva dice quanti ne mostra',a[0]==4000 and '9.00' in a[2] and '4.000' in a[2],a); q.scatta('parte'); q.via()
    ok('nessun errore nella pagina',not err,err); b.close()
print(sum(esiti),'su',len(esiti)); sys.exit(not all(esiti))
