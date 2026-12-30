"""Riavviare un programma, prima e dopo un aggiornamento, pesi divisi: nella pagina vera. uso: prova_riavvia_pagina.py <p.html> <p-tv.html> [cartella foto]"""
import json,os,pathlib,sys,time,urllib.parse
from playwright.sync_api import sync_playwright
P,PT=(pathlib.Path(a).read_text('utf8') for a in sys.argv[1:3]); foto=pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else None; esiti=[]; err=[]
def ok(n,v,x=''): esiti.append(bool(v)); print(('ok   ' if v else 'NO   ')+n,'' if v else repr(x)[:900],flush=True)
ORA=1798200000; g_fa=lambda n:ORA-n*86400; GB=10**9; C='CE-108255-1'
def prog(f,n,v,da='r',c=1,**k): return {'file':f,'nome':n,'id':n.lower() if da=='r' else '','segno':'','ver':v,'da':da,'corre':c,'letta':'c','posto':n.lower()+('@ab12cd34' if da=='r' else ''),**k}
def tit(i,n,v,**k): return {'id':i,'nome':n,'ver':v,'interni':10*GB,'esterni':0,'icona':0,'sfondo':0,'hb':0,'uri':'','creata':'','esterno':0,'parziale':0,'secondi':3600,'ultima':'2026-12-20',**k}
PR=[prog('zftpd_v1.9.0.elf','zftpd','v1.9.0',vecchia=1,riavvia=1),prog('kstuff.elf','kstuff','1.2',da='l',vecchia=1),prog('altro.elf','Altro','2.0',da='l',vecchia=1),prog('nanoDNS_0.5.elf','nanoDNS','0.5',riavvia=1),prog('plancia_v0.18.elf','plancia','0.18',da='l',riavvia=1)]
E=lambda t,i:{'c':C,'id':i,'t':t,'fw':'14.42'}
def dati(**k): return{'modulo':'0.18','nato':1000,'fw':'14.42','fwn':0x14420000,'libero':100*GB,'totale':600*GB,'letti':ORA,'db':True,'misura':False,'ftp':True,'elf':True,'riquadro':True,'sm':True,'indirizzo':'192.168.7.20','programmi':PR,
 'errori':sorted([E(g_fa(1),'PPSA00001'),E(g_fa(2),'PPSA00001'),E(g_fa(9),'PPSA00002'),E(g_fa(12),'PPSA00002'),E(g_fa(3),'PPSA00003'),E(g_fa(5)-3600,'PPSA00004'),E(g_fa(1),'PPSA00005')],key=lambda e:-e['t']),
 'avvio':{'spento':False,'attesa':False,'voci':[{'posto':'kstuff','nome':'kstuff','corre':1,'manca':0}]},
 'titoli':[tit('PPSA00001','Comincia Dopo','1.20',prima='1.10',dal=g_fa(4),al=g_fa(4),dlc=[int(1.5*GB),0]),tit('PPSA00002','Guarito','2.0',prima='1.9',dal=g_fa(8),al=g_fa(6)),tit('PPSA00003','Mai Cambiato','1.0'),tit('PPSA00004','Nel Mezzo','3.0',prima='2.0',dal=g_fa(7),al=g_fa(4)),tit('CUSA00005','Vecchia Console','1.05',agg=[3*GB,0],dlc=[50_000_000,0])],**k}
class St: d=dati(); chiesti=[]; risposta=(200,{'esito':'fatto'}); dopo=None; lento=.4; giu=0
def pagina(b,testo,lingua='it',v='versioni',**k):
    St.chiesti.clear(); x=b.new_context(reduced_motion='reduce',**{'locale':'it-IT','timezone_id':'Europe/Rome','viewport':{'width':1366,'height':800},**k}); x.add_init_script(f"localStorage.lingua='{lingua}';localStorage.chiave='a'.repeat(32)"); g=x.new_page(); g.on('pageerror',lambda e:err.append(str(e)[:300]))
    def r(q):
        u=q.request.url
        if u.endswith('/api/console'): return q.abort() if St.giu else q.fulfill(body=json.dumps(St.d),content_type='application/json')
        if u.endswith('/api/file/riavvia'):
            St.chiesti.append(dict(urllib.parse.parse_qsl(q.request.post_data)))
            if St.dopo: St.d=St.dopo
            n,j=St.risposta; return q.abort() if n==0 else q.fulfill(status=n,body=json.dumps(j),content_type='application/json')
        if u.endswith('/api/file/installa'): St.d=dati(programmi=[{**PR[3],'vecchia':1},*PR[4:]]); return q.fulfill(body=json.dumps({'ok':True,'version':'0.5'}),content_type='application/json')
        if u.endswith('/api/file/catalogo'): return q.fulfill(body=json.dumps({'sources':[{'id':'d','name':'U','url':'https://cat.esempio.it/p.json','payloads':[{'id':'nanodns','name':'nanoDNS','version':'0.6','description':'x','source':''}]}]}),content_type='application/json')
        if u.split('#')[0].endswith(':9190/'): return q.fulfill(body=testo,content_type='text/html; charset=utf-8')
        q.fulfill(status=404,body='{}')
    g.route('**/*',r); g.set_default_timeout(6000); g.goto('http://127.0.0.1:9190/#'+v,timeout=30000); g.wait_for_function("()=>D!=VUOTA"); g.wait_for_timeout(300); return x,g
def scatta(g,n):
    if foto: foto.mkdir(exist_ok=True); g.screenshot(path=str(foto/f'riavvia-{n}.png'))
with sync_playwright() as p:
    b=p.chromium.launch(channel=os.environ.get('PLANCIA_BROWSER','msedge'),headless=True); x,g=pagina(b,P); Q=g.evaluate
    DOM="()=>$('#velina').hidden?null:[$('#dmt').textContent,$('#dmp').textContent,$$('#domanda .scelte button').map(b=>b.textContent)]"; DET="v=>$('#'+v+' .det').innerText"
    def fin(g,f,t=5):
        fine=time.time()+t
        while time.time()<fine:
            z=f()
            if z: return z
            g.wait_for_timeout(80)
        return f()
    apri=lambda g,v,k:g.evaluate("([v,k])=>scegliV(v,k)",[v,k]); Z='p-rzftpd_v1.9.0.elf'
    z=Q("()=>VO.versioni.filter(x=>x.k.startsWith('p-')).map(x=>[x.t,x.g,x.d])"); ok('in cima chi va riavviato, e solo loro',z[:3]==[['Altro','Da riavviare','Alla prossima accensione'],['kstuff','Da riavviare','Alla prossima accensione'],['zftpd','Da riavviare','']] and all(a[1]!='Da riavviare' for a in z[3:]),z)
    apri(g,'versioni',Z); z=Q(DET,'versioni'); ok('dice che il file nuovo c\'è e in funzione c\'è quello di prima','è la 1.9.0' in z and 'ancora quello di prima' in z and Q("()=>$('#versioni .det .bt:not(.torna)').textContent")=='Riavvia',z); scatta(g,'1avviso')
    apri(g,'versioni','p-lkstuff.elf'); a=Q(DET,'versioni'); apri(g,'versioni','p-laltro.elf'); c=Q(DET,'versioni'); ok('chi non si può riavviare: niente pulsante, il perché e cosa fare','potrebbero restarne due' in a and 'parte da solo, con il file nuovo' in a and 'poi avvialo da Payload Manager' in c and not Q("()=>$('#versioni .det [data-az]')"),(a,c))
    g.select_option('#fil','av'); ok('il filtro «da aggiornare» li tiene',Q("()=>VO.versioni.length")==3); g.select_option('#fil','')
    apri(g,'versioni',Z); g.click('[data-az^="riavvia:"]'); z=Q(DOM); ok('prima chiede, e dice cosa si interrompe',z[0]=='Riavviare zftpd?' and 'FTP' in z[1] and z[2]==['Annulla','Riavvia'] and not St.chiesti,z); scatta(g,'2chiede'); g.click('[data-d=chiudi]'); ok('Annulla: non parte niente',Q(DOM) is None and not St.chiesti)
    def giro(risp,dopo=None): St.risposta=risp; St.dopo=dopo; g.click('[data-az^="riavvia:"]'); g.click('[data-d=riavvia]'); return fin(g,lambda:(z:=Q(DOM)) and not z[0].startswith('Riavvio') and z)
    z=giro((200,{'esito':'resta'})); ok('non è cambiato niente: lo dice',z and z[0]=='Non è cambiato niente' and 'ancora la copia di prima' in z[1],z); g.click('[data-d=chiudi]'); ok('chiede al modulo quella copia, e nient\'altro',St.chiesti==[{'da':'r','posto':'zftpd@ab12cd34'}],St.chiesti)
    z=giro((200,{'esito':'due'})); ok('due copie: lo dice',z and 'due in funzione' in z[0] and 'riaccendila' in z[1],z); g.click('[data-d=chiudi]'); z=giro((200,{'esito':'spento'})); ok('la nuova non è rimasta accesa: lo dice',z and z[0]=='zftpd non è più in funzione',z); g.click('[data-d=chiudi]')
    z=giro((200,{'esito':'boh'})); ok('una risposta che non conosco non diventa un successo',z and z[0]=='Non so com\'è andata',z); g.click('[data-d=chiudi]')
    attesi={'gioco_aperto':'Chiudila','lavoro_in_corso':'ha finito','gia_riavvio':'già riavviando','non_corre':'non è in funzione','non_si_riavvia':'non si può','non_so':'Non riesco a leggere','pm_api_spenta':'impostazioni','pm_vecchio':'non sa avviare','pm_senza':'non trova più','pm_non_parte':'non è stato toccato','pm_spento':'non risponde'}; no=[]
    for e,t in attesi.items():
        z=giro((409,{'errore':e})); no+=[] if z and t in z[1] else [(e,z)]; g.click('[data-d=chiudi]')
    ok('ogni rifiuto ha la sua spiegazione',not no,no)
    z=giro((200,{'esito':'fatto'}),dati(programmi=[{**PR[0],'vecchia':0},*PR[1:]])); ok('riuscito: dice quale versione è in funzione',z and z[0]=='zftpd è ripartito' and 'la 1.9.0' in z[1],z); scatta(g,'3fatto'); g.click('[data-d=chiudi]'); z=fin(g,lambda:'zftpd' not in Q("()=>VO.versioni.filter(x=>x.g=='Da riavviare').map(x=>x.t)")); ok('e l\'avviso sparisce dall\'elenco',z)
    # Plancia riavvia sé stessa: conta solo che risponda un'altra Plancia
    St.d=dati(programmi=[{**PR[4],'vecchia':1}]); Q("()=>carica()"); fin(g,lambda:Q("()=>VO.versioni.some(x=>x.t=='plancia'&&x.g=='Da riavviare')")); apri(g,'versioni','p-lplancia_v0.18.elf'); St.risposta=(0,{}); St.dopo=None; g.click('[data-az^="riavvia:"]'); g.click('[data-d=riavvia]'); g.wait_for_timeout(2600); z=Q(DOM); ok('Plancia: finché risponde quella di prima, aspetta',z and z[0]=='Riavvio plancia',z)
    St.giu=1; g.wait_for_timeout(1300); St.giu=0; St.d=dati(nato=2000,programmi=[PR[4]]); z=fin(g,lambda:(z:=Q(DOM)) and 'ripartita' in z[0] and z); ok('Plancia: quando risponde quella nuova propone di ricaricare',z and z[2]==['Ricarica la pagina'],z); g.click('[data-d=ricarica]'); g.wait_for_function("()=>typeof D!='undefined'&&D.nato==2000"); ok('e la pagina riparte da sola su quella nuova',Q(DOM) is None)
    # dopo un aggiornamento da Plancia il pulsante è già nella finestra
    St.d=dati(programmi=PR[3:]); St.dopo=None; Q("()=>{carica()}"); g.wait_for_timeout(300); Q("()=>{installaP('nanodns')}"); z=fin(g,lambda:(z:=Q(DOM)) and 'aggiornato' in z[0] and z); ok('appena aggiornato: dice che gira ancora quella di prima e offre Riavvia',z and z[0]=='nanoDNS è aggiornato' and 'ancora quella di prima' in z[1] and z[2]==['Più tardi','Riavvia'],z); scatta(g,'4aggiornato'); St.risposta=(200,{'esito':'fatto'}); g.click('[data-d=riavvia]'); z=fin(g,lambda:(z:=Q(DOM)) and 'ripartito' in z[0] and z); ok('e da lì riavvia proprio lui',z and St.chiesti[-1]['posto']=='nanodns@ab12cd34',(z,St.chiesti)); g.click('[data-d=chiudi]')
    St.d=dati(); Q("()=>{carica();vai('stato')}"); z=fin(g,lambda:(z:=Q("()=>VO.stato.find(x=>x.k=='c-riavvio')?.t")) and 'nanoDNS' not in z and z); apri(g,'stato','c-riavvio'); a=Q(DET,'stato'); g.click('#stato .det [data-fai]'); ok('Stato lo mette tra le cose da fare, e porta lì',z=='Tre programmi vanno riavviati' and 'kstuff' in a and Q("()=>location.hash")=='#versioni' and Q("()=>SC.versioni")=='p-laltro.elf',(z,a,Q("()=>SC.versioni")))
    # prima e dopo un aggiornamento
    Q("()=>vai('diagnosi')"); D={}
    for i in(1,2,3,4): apri(g,'diagnosi',f'g-PPSA0000{i}'); D[i]=Q(DET,'diagnosi')
    ok('comincia dopo l\'aggiornamento: lo dice, senza dare la colpa','dalla 1.10 alla 1.20 il' in D[1] and 'non si era mai chiuso, dopo due volte' in D[1] and 'da solo non lo dimostra' in D[1],D[1]); ok('smette dopo l\'aggiornamento: lo dice','tra il' in D[2] and 'si era chiuso due volte, dopo non più' in D[2] and 'dimostra' not in D[2],D[2]); ok('senza un cambio annotato non collega niente','versione è passata' not in D[3] and 'dimostra' not in D[3],D[3]); ok('quello che cade in mezzo non si attribuisce','non so con quale versione' in D[4] and 'mai chiuso, dopo non più' in D[4],D[4])
    apri(g,'diagnosi','r-PPSA00002'); ok('anche nella storia del singolo gioco','dalla 1.9 alla 2.0' in Q(DET,'diagnosi'),Q(DET,'diagnosi')); apri(g,'diagnosi','g-PPSA00001'); scatta(g,'5diagnosi')
    # pesi
    Q("()=>vai('spazio')"); R="()=>Object.fromEntries($$('#spazio .det dt').map(a=>[a.textContent,a.nextElementSibling.textContent]))"; apri(g,'spazio','PPSA00001'); a=Q(R); nota=Q(DET,'spazio'); scatta(g,'6spazio'); apri(g,'spazio','CUSA00005'); c=Q(R); notac=Q(DET,'spazio'); SP="()=>$$('main section:not([hidden]) .det dd').filter(e=>{const r=document.createRange();r.selectNodeContents(e);return r.getClientRects().length>1}).map(e=>e.textContent)"; sp=Q(SP); apri(g,'spazio','PPSA00003'); d=Q(R)
    ok('gioco PS5: gli aggiornamenti stanno dentro il gioco, e lo dice',(a['Occupa'],a['Gioco'],a['Aggiunte'])==('10 GB','8,5 GB','1,5 GB') and 'Update' not in a and 'nello stesso pacchetto' in nota and 'pacchetto' not in notac,a); ok('gioco PS4: tre parti',c['Gioco'] in('7 GB','6,9 GB') and (c['Update'],c['Aggiunte'])==('3 GB','50 MB'),c); ok('niente da dividere: solo il totale',not {'Gioco','Update','Aggiunte'}&set(d),d); ok('nei dettagli nessun valore va a capo',not sp,sp); x.close()
    # inglese, telefono, TV
    x,g=pagina(b,P,'en',viewport={'width':375,'height':812},is_mobile=True,has_touch=True); g.locator('#versioni .voce[data-i^="p-rzftpd"]').tap(); g.locator('[data-az^="riavvia:"]').tap(); St.risposta=(200,{'esito':'fatto'}); z=g.evaluate("()=>$('#versioni').innerText+$('#domanda').innerText"); largo="()=>document.documentElement.scrollWidth<=innerWidth&&$('#domanda').getBoundingClientRect().right<=innerWidth"
    ok('telefono in inglese: ci sta tutto e non resta italiano',g.evaluate(largo) and 'Restart zftpd?' in z and not any(w in z for w in('Riavvia','funzione','prima','Annulla','spegni','nuovo')),z); scatta(g,'7telefono'); g.locator('[data-d=riavvia]').tap(); z=fin(g,lambda:(z:=g.evaluate(DOM)) and 'has restarted' in z[0] and z); ok('telefono: riavvia',z,g.evaluate(DOM)); x.close()
    x,g=pagina(b,PT,viewport={'width':1540,'height':700}); g.evaluate("k=>{SC.versioni=k;disegna('versioni');casaV();scegli()}",Z); g.wait_for_timeout(200); z=g.evaluate("()=>$('#tx').textContent"); scatta(g,'8tv'); g.mouse.click(5,5); g.wait_for_timeout(200); a=g.evaluate(DOM); g.evaluate("()=>{$('[data-d=riavvia]').focus();scegli()}"); g.mouse.click(5,5); c=fin(g,lambda:(z:=g.evaluate(DOM)) and 'ripartito' in z[0] and z)
    x2,g2=pagina(b,PT,v='spazio',viewport={'width':1540,'height':700}); g2.evaluate("()=>scegliV('spazio','CUSA00005')"); z2=g2.evaluate(SP); scatta(g2,'9tvspazio'); x2.close(); ok('TV: anche qui nessun valore va a capo',not z2,z2)
    ok('TV: la croce è scritta «Riavvia», chiede e poi lo fa',z=='Riavvia' and a and a[0]=='Riavviare zftpd?' and c,(z,a,c)); g.mouse.click(5,5); g.wait_for_timeout(200); ok('TV: chiusa la finestra si torna all\'elenco',g.evaluate(DOM) is None and g.evaluate("()=>document.activeElement.matches('.voce,.bt')")); x.close(); b.close()
ok('nessun errore nella pagina',not err,err); print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=35 and all(esiti)))
