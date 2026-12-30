"""Prove del modulo su PC: uso prova_modulo.py <plancia-pc> <cartella finte>. Il programma è compilato con i controlli di memoria."""
import atexit,hashlib,json,os,pathlib,random,re,socket,struct,subprocess,sys,threading,time,urllib.request,zlib
B,F=sys.argv[1],pathlib.Path(sys.argv[2]); os.environ.update(ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1'); esiti=[]
def ok(n,c,d=''): esiti.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else d)
def avvia(casa,porta,*a):
    p=subprocess.Popen([B,'--radice',str(F/casa),'--porta',str(porta),*a],stdout=subprocess.PIPE,stderr=subprocess.PIPE); atexit.register(p.kill); 
    for _ in range(100):
        try: socket.create_connection(('127.0.0.1',porta),1).close(); break
        except OSError: time.sleep(.05)
    return p
def grezza(porta,b,t=8,fine=False):
    s=socket.create_connection(('127.0.0.1',porta),t); s.settimeout(t); r=b''
    try:
        s.sendall(b)
        if fine: s.shutdown(socket.SHUT_WR)
    except OSError: pass
    try:
        while (x:=s.recv(65536)): r+=x
    except OSError: pass
    s.close(); return r
def prendi(porta,v,m='GET',h='127.0.0.1',e=''): 
    r=grezza(porta,f'{m} {v} HTTP/1.1\r\nHost: {h}\r\n{e}\r\n'.encode()); a,_,c=r.partition(b'\r\n\r\n'); return int(a.split()[1]) if a else 0,a.decode(),c
def console(porta,t=50):
    f=time.time()+t
    while time.time()<f:
        try: s,_,c=prendi(porta,'/api/console')
        except ConnectionRefusedError: time.sleep(.1); continue
        if s==200 and not (j:=json.loads(c))['misura']: return j
        time.sleep(.1)
    raise SystemExit('lettura mai finita')
def chiudi(p,porta): prendi(porta,'/api/chiudi','POST',e='X-Plancia: 1\r\n'); _,e=p.communicate(timeout=20); return p.returncode==0 and b'Sanitizer' not in e and b'runtime error' not in e,e.decode()[-900:]
def impronta(d): return {str(p):(os.lstat(p).st_mtime_ns,os.lstat(p).st_size,os.lstat(p).st_mode) for p in sorted(d.rglob('*'))}
def normale():
    prima=impronta(F/'normale'); p=avvia('normale',9301,'--libero','303000000000','--totale','825000000000','--fw','14420001'); j=console(9301); T={t['id']:t for t in j['titoli']}
    ok('firmware e spazio',(j['fw'],j['libero'],j['totale'])==('14.42',303000000000,825000000000),j['fw']); ok('se la PS5 non dà il suo conto, lo dice',j.get('conto')==0,j.get('conto'))
    ok('titoli giusti, niente Sony né cartelle strane',set(T)=={'PPSA90001','PPSA90002','CUSA90003','PPSA90004','PPSA90005','PPSA90006','PPSA90007'},set(T))
    a=T['PPSA90001']; ok('nome in italiano e inglese',(a['nome'],a.get('en'))==('Città & <b>"Draghi"</b> \U0001f409','English'),a); ok('versione, col giorno in cui è stata creata',a['ver']=='1.3.1' and a.get('creata')=='2026-09-17' and 'creata' not in T['PPSA90002'],(a['ver'],a.get('creata'))); ok('peso = gioco + aggiornamento + contenuti',a['interni']==96_000_000_000,a['interni'])
    ok('ore sommate tra i profili',a['secondi']==3600*37+45*60+900,a.get('secondi')); ok('ultima partita',a['ultima']=='2026-12-25',a.get('ultima')); ok('indirizzo versione ripulito',a['uri']=='https://sgst.prod.dl.playstation.net/x.xml',a['uri'])
    b=T['PPSA90002']; ok('solo giapponese, versione 1.905',(b['nome'],b['ver'],b['interni'])==('日本のゲーム','1.905',12_300_000_000),b)
    c=T['CUSA90003']; ok('gioco PS4 dal suo formato',(c['nome'],c.get('en'),c['ver'])==('Gioco PS4','English PS4','1.07') and 'ultima' not in c,c)
    d=T['PPSA90004']; ok('homebrew: pesa la cartella collegata',d['hb'] and 7e9<=d['interni']<7.001e9,d); e=T['PPSA90005']; ok('disco USB staccato: parziale ed esterno',e['parziale'] and e['esterno'] and e['interni']<1000,e)
    ok('disco esterno separato',T['PPSA90006']['esterni']==61_000_000_000 and T['PPSA90006']['interni']==0,T['PPSA90006']); ok('collegamento con .. rifiutato',not T['PPSA90007']['hb'],T['PPSA90007'])
    g={x['file']:(x['nome'],x['id'],x['segno'],x['ver'],x['da'],x['letta']) for x in j['programmi']}
    att={'uno_v1.8.1.elf':('Uno "bello" <b>','uno','','v1.8.1','r','c'),'Pro-Tre-2.1.1-14.42.elf':('Pro-Tre','','progtre','2.10.13','l','f'),'Due-Gestore-2.1.1-14.42.elf':('Due-Gestore','','','2.1.1','l','n'),'quattro.elf':('quattro','','Quattro di Prova','1.0.5','l','f'),'cinque.elf':('cinque','','','','l',''),'sei.elf':('sei','','fine','3.4','l','f'),'giro.elf':('giro','','','','l',''),'pldmgr_v0.6.7.elf':('pldmgr','pldmgr','','0.6.7','m','n')}
    ok('programmi: scheda, file, nome, ignota',g==att,{k:(g.get(k),att.get(k)) for k in g.keys()|att.keys() if g.get(k)!=att.get(k)})
    ok('programmi: di un installatore si sa quale app installa',{x['file']:x['app'] for x in j['programmi'] if 'app' in x}=={'quattro.elf':'PPSA90001'},[x for x in j['programmi'] if 'app' in x])
    av=[(x['posto'],x['corre'],x['manca']) for x in j['avvio']['voci']]; ok('avvio automatico: in funzione, fermo, nome tagliato',av==[('uno',1,0),('quattro',0,0),('nome-molto-lungo-davvero',1,1)] and not j['avvio']['attesa'] and not j['avvio']['spento'],j['avvio'])
    ok('errori: solo quelli leggibili, dal più recente',[(e['c'],e['id'],e['t'],e['fw'],e.get('n')) for e in j['errori']]==[('CE-112988-9','NPXS40087',1798000009,'7.61',None),('CE-108255-1','NPXS40001',1798000005,'14.42',None),('CE-108255-1','PPSA90001',1798000000,'14.42','Città "Draghi"')],j['errori'])
    ok('il testo dei messaggi non esce mai',b'SEGRETO' not in prendi(9301,'/api/console')[2]); ok('indirizzo per il telefono',re.fullmatch(r'[0-9.]{7,15}',j['indirizzo']),j['indirizzo'])
    prendi(9301,'/api/rileggi','POST',e='X-Plancia: 1\r\n'); time.sleep(.5); ok('programmi: seconda lettura uguale',console(9301)['programmi']==j['programmi'])
    s,h,q=prendi(9301,'/sfondo/PPSA90001'); w,al=struct.unpack('>II',q[16:24]) if s==200 else (0,0); dati=b''; i=8
    while i<len(q): n=struct.unpack('>I',q[i:i+4])[0]; dati+=q[i+8:i+8+n] if q[i+4:i+8]==b'IDAT' else b''; assert zlib.crc32(q[i+4:i+8+n])==struct.unpack('>I',q[i+8+n:i+12+n])[0]; i+=12+n
    r=zlib.decompress(dati); ok('sfondo 4K ridotto e del colore giusto',(w,al)==(960,540) and r[:7]==bytes([1,20,90,160,0,0,0]),(s,w,al)); ok('icona intatta',prendi(9301,'/icona/PPSA90001')[2]==(F/'normale/user/appmeta/PPSA90001/icon0.png').read_bytes())
    s,h,q=prendi(9301,'/'); ok('pagina servita con difese',s==200 and b'</html>' in q and "default-src 'none'" in h and 'nosniff' in h and 'Access-Control' not in h)
    ok('indirizzo con ? in coda',prendi(9301,'/?da=telefono')[0]==200)
    lato=lambda v:(lambda r:struct.unpack('>IIBB',r[2][16:26]) if r[0]==200 else r[0])(prendi(9301,v)); z=(lato('/mini/PPSA90001'),lato('/velo/PPSA90001'),lato('/mini/PPSA00000'),lato('/mini/'),lato('/velo/../x')); ok('icona piccola e velo ridotti, il resto rifiutato',z[0][:2]==(170,170) and z[1][0]<=320 and z[2:]==(404,404,404),z)
    ps=prendi(9301,'/',e='User-Agent: Mozilla/5.0 (PlayStation; PlayStation 5/14.42) AppleWebKit/605.1.15\r\n')[2]; ok('la PS5 riceve la pagina per la TV, gli altri no',b'class="tv pad"' in ps and b'font-weight:200 900' not in ps and b'linear(0,' not in ps and b'class="tv pad"' not in q)
    s,h,z=prendi(9301,'/favicon.ico'); ok('icona della pagina',s==200 and 'image/png' in h)
    for n,v,m,ho,e,att in [('percorso con ..','/icona/../../etc/passwd','GET','127.0.0.1','',404),('titolo inesistente','/icona/PPSA00000','GET','127.0.0.1','',404),('nome di sito al posto dell\'indirizzo','/api/console','GET','cattivo.example','',403),('indirizzo camuffato','/api/console','GET','127.0.0.1.cattivo.example','',403),('chiusura senza permesso','/api/chiudi','POST','127.0.0.1','',403),('scrittura','/api/console','PUT','127.0.0.1','',405),('cancellazione','/','DELETE','127.0.0.1','',405)]: s=prendi(9301,v,m,ho,e)[0]; ok(f'{n} -> {att}',s==att,s)
    R=random.Random(3); t0=time.time(); n=0
    while time.time()-t0<8: grezza(9301,R.choice([b'',b'GET / HTTP/1.1\r\nHost: ',b'POST /api/ HTTP/1.1\r\n'])+R.randbytes(R.randrange(5000))+b'\r\n\r\n',5,True); n+=1
    ok(f'vivo dopo {n} richieste a caso',n>300 and prendi(9301,'/')[0]==200)
    mute=[socket.create_connection(('127.0.0.1',9301)) for _ in range(8)]; t0=time.time(); s=prendi(9301,'/')[0]; t1=time.time()-t0; ok(f'8 connessioni mute non la fermano ({t1*1000:.0f} ms)',s==200 and t1<1); [x.close() for x in mute]
    es=[]; X=[threading.Thread(target=lambda v:es.append(prendi(9301,v)[0]),args=(v,)) for v in ['/api/console','/sfondo/PPSA90001','/icona/PPSA90001','/']*8]; [x.start() for x in X]; [x.join() for x in X]; ok('32 richieste insieme',es==[200]*32,es)
    q=avvia('vuota',9301); ok('una seconda Plancia prende il posto della prima',p.wait(15)==0); e=p.stderr.read(); ok('prima istanza: memoria pulita',b'Sanitizer' not in e and b'runtime error' not in e,e.decode()[-900:]); v=console(9301); ok('console vuota',v['titoli']==[] and not v['db'] and v['errori'] is None and v['avvio'] is None,v); R=F/'vuota/user/app/PLNC00001/sce_sys'; ok('riquadro: senza permesso non si crea',prendi(9301,'/api/riquadro','POST')[0]==403 and prendi(9301,'/api/riquadro')[0]==404 and not R.exists() and v['riquadro'] is False)
    Q=pathlib.Path(__file__).resolve().parents[1]/'riquadro'; s,_,b=prendi(9301,'/api/riquadro','POST',e='X-Plancia: 1\r\n'); time.sleep(.6); ok('riquadro: due file giusti e nient\'altro',(s,b)==(200,b'{"esito":"0"}') and sorted(x.name for x in (F/'vuota').rglob('*') if x.is_file())==['icon0.png','param.json'] and all((R/x).read_bytes()==(Q/x).read_bytes() for x in('param.json','icon0.png')) and console(9301)['riquadro'] is True,(s,b))
    z=json.loads((R/'param.json').read_text()); ok('riquadro: apre questa porta, tra i contenuti multimediali',(z['titleId'],z['applicationCategoryType'],z['deeplinkUri'])==('PLNC00001',65536,'http://127.0.0.1:9190/'))
    c,e=chiudi(q,9301); ok('vuota: memoria pulita',c,e)
    st=impronta(F/'storta'); q=avvia('storta',9301); console(9301); s,_,b=prendi(9301,'/api/riquadro','POST',e='X-Plancia: 1\r\n'); ok('riquadro: se fallisce lo dice e non tocca nulla',s==500 and b!=b'{"esito":"0"}' and impronta(F/'storta')==st,(s,b)); c,e=chiudi(q,9301); ok('storta: memoria pulita',c,e)
    nomi=lambda d:sorted(str(x.relative_to(d)) for x in d.rglob('*') if x.is_file()); q=avvia('tv',9301,'--tv','1'); time.sleep(.8); z=console(9301)['riquadro']; prendi(9301,'/'); prendi(9301,'/api/chiudi','POST',e='X-Plancia: 1\r\n'); o,e=q.communicate(timeout=20)
    ok('primo avvio: mette l\'icona e apre la pagina',z is True and nomi(F/'tv')==['data/plancia/icona','user/app/PLNC00001/sce_sys/icon0.png','user/app/PLNC00001/sce_sys/param.json'] and b'icona: 0\n' in o and b'pagina: 0\n' in o and b'aperta sulla console' in o and q.returncode==0 and b'Sanitizer' not in e,(z,o,e[-300:]))
    st=impronta(F/'tv'); q=avvia('tv',9301,'--tv','1'); time.sleep(.5); c,e=chiudi(q,9301); ok('secondo avvio: non riscrive nulla',c and impronta(F/'tv')==st,e)
    st=impronta(F/'tolta'); q=avvia('tolta',9301,'--tv','1'); time.sleep(.5); z=console(9301)['riquadro']; c,e=chiudi(q,9301); ok('icona eliminata: non torna da sola',c and z is False and impronta(F/'tolta')==st,(z,e))
    dopo=impronta(F/'normale'); d=F/'normale/data'; diversi={k for k in prima.keys()|dopo.keys() if prima.get(k)!=dopo.get(k)}; ok('ha scritto solo la nota delle versioni, e non ha toccato nient\'altro',diversi=={str(d),str(d/'plancia'),str(d/'plancia/versioni')} and prima.keys()<=dopo.keys(),diversi)
def viva():
    U=F/'viva'; p=avvia('viva',9304); j=console(9304); a=j['avvio']['voci'][0]['corre'],len(j['errori']); (U/'processi').write_text('pldmgr.elf -9999\npayload.elf -5\n'); h=U/'system_data/priv/error/history'; b=(h/'a.json').read_bytes(); (h/'b.json').write_bytes(b.replace(b'9-',b'9-')); fine=time.time()+12; z=None
    while time.time()<fine and z!=(2,2): time.sleep(.3); j=console(9304); z=j['avvio']['voci'][0]['corre'],len(j['errori'])
    ok('se ne accorge da sola: programma sparito ed errore nuovo',a==(1,1) and z==(2,2),(a,z)); (U/'processi').write_text('pldmgr.elf -9999\n'); fine=time.time()+12
    while time.time()<fine and z!=(0,2): time.sleep(.3); j=console(9304); z=j['avvio']['voci'][0]['corre'],len(j['errori'])
    ok('senza programmi anonimi dice che non è in funzione',z==(0,2),z); c,e=chiudi(p,9304); ok('viva: memoria pulita',c,e)
def finto_sm(W,porta,giro):
    import http.server,shutil
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self,*a): pass
        def do_POST(self):
            q=json.loads(self.rfile.read(int(self.headers['Content-Length']))); v=self.path[len('/api/v1/'):]; t=q.get('title_id',''); d=W/'user/app'/t; giro.append((v,t)); s,o=200,{'status':0}
            def orig(t):
                l=W/'user/app'/t/'mount.lnk'; return l.read_text() if l.exists() else None
            if v=='games': o['games']=[{'title_id':x.name,'path':orig(x.name) or f'/user/app/{x.name}/app.pkg'} for x in (W/'user/app').iterdir() if x.name.startswith('PPSA')]
            elif v=='games/info':
                if not t.startswith('PPSA') or not d.exists(): s,o=404,{'status':2,'error':'no'}
                else: m=orig(t) is not None; o.update(path=orig(t) or f'/user/app/{t}/app.pkg',title_name='Prova "'+t[-1]+'"',managed=m,installed_pkg=not m,can_uninstall=True,can_manage_source=m,source_available=m,save_data_size_status=0,save_data_size_bytes=1234567 if t[-1]=='1' else 0,dlc=[{'path':'x'}])
            elif v=='games/delete':
                if q.get('confirm') is not True: s,o=400,{'status':22}
                elif t[-1]=='6': s,o=202,{'status':0,'job_id':9}
                else: shutil.rmtree(W/orig(t)[1:]); s,o=202,{'status':0,'job_id':7}
            elif v=='games/storage/status': n=sum(x[0]==v for x in giro); o.update(active=n%3!=0,result_status=5 if q['job_id']==9 else 0,result_error_reason='')
            elif v=='games/uninstall':
                n=giro.count((v,t))
                if t[-1]=='5': s,o=409,{'status':16,'error_reason':'game_active'}
                elif t[-1]=='2' and n<3: s,o=409,{'status':16,'error_reason':'mutation_busy'}
                else: threading.Timer(.7,lambda: shutil.rmtree(d)).start()
            b=json.dumps(o,separators=(',',':')).replace('/','\\/').encode(); self.send_response(s); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    h=http.server.ThreadingHTTPServer(('127.0.0.1',porta),H); threading.Thread(target=h.serve_forever,daemon=True).start(); return h
def rimuovi():
    W=F/'rimuovi'; giro=[]; X='X-Plancia: 1\r\n'; p=avvia('rimuovi',9305,'--sm','9391'); j=console(9305); T={t['id']:t.get('modo') for t in j['titoli']}
    ok('rimozione: riconosce pacchetti, cartelle e programmi di servizio',T=={'PPSA91001':'p','PPSA91002':'c','PPSA91003':'c','PPSA91004':'c','PPSA91005':'p','PPSA91006':'c','PPSA91007':'p','PLDM00001':None} and j['sm'] is False,(T,j['sm']))
    C=lambda t,c='',porta=9305,e=X:(lambda r:(r[0],json.loads(r[2]) if r[2][:1]==b'{' else r[2]))(prendi(porta,f'/api/rimuovi/{t}'+(f'/{c}' if c else ''),'POST',e=e))
    ok('senza ShadowMount non fa nulla e lo dice',C('PPSA91001')==(503,{'errore':'shadowmount'})); h=finto_sm(W,9391,giro); st=impronta(W)
    ok('senza intestazione, con GET o con un titolo strano: rifiuta',C('PPSA91001',e='')[0]==403 and prendi(9305,'/api/rimuovi/PPSA91001')[0]==404 and [C(t)[0] for t in('PPSA99999','../PPSA91','PPSA91001/12/3','PPSA91001/')]==[404]*4)
    ok('programmi di servizio protetti',C('PLDM00001')==(403,{'errore':'protetto'})); ok('origine in comune con un altro titolo: rifiuta',C('PPSA91003')==(409,{'errore':'condiviso'})); (W/'user/app/PPSA91004/mount.lnk').write_text('/data/homebrew/due/dentro'); ok('origine che ne contiene un\'altra: rifiuta',C('PPSA91003')==(409,{'errore':'condiviso'})); (W/'user/app/PPSA91004/mount.lnk').write_text('/data/homebrew/due'); st=impronta(W)
    s,r=C('PPSA91001'); ok('sulla TV la domanda porta il codice e i salvataggi',s==200 and re.fullmatch(r'\d{6}',r['codice'] or '') and r['salvataggi']==1234567 and r['cartella'] is False,(s,r))
    no='000000' if r['codice']!='000000' else '000001'; ok('codice sbagliato, o di un altro titolo: rifiuta',C('PPSA91001',no)==(403,{'errore':'sbagliato'}) and C('PPSA91002',r['codice'])==(410,{'errore':'scaduta'})); ok('fin qui non è stato toccato nulla',impronta(W)==st and not any(x[0] in('games/delete','games/uninstall') for x in giro),giro)
    def esito(porta=9305,t=70):
        f=time.time()+t
        while time.time()<f:
            z=json.loads(prendi(porta,'/api/rimozione')[2])
            if z['fase']>4: return z
            time.sleep(.2)
        return z
    s,_=C('PPSA91001',r['codice']); q=C('PPSA91002'); z=esito(); ok('pacchetto rimosso, solo lui; una rimozione alla volta',s==202 and q==(409,{'errore':'occupato'}) and z['fase']==5 and z['id']=='PPSA91001' and not (W/'user/app/PPSA91001').exists() and len(list((W/'user/app').iterdir()))==7,(s,q,z))
    ok('un codice vale una volta sola',C('PPSA91001',r['codice'])[0] in(404,410)); s,r=C('PPSA91002'); s,_=C('PPSA91002',r['codice']); z=esito(); u=[x[0] for x in giro if x[1]=='PPSA91002' and x[0] in('games/delete','games/uninstall')]
    ok('cartella: prima l\'origine, poi la disinstallazione, che riprova se è occupato',z['fase']==5 and u==['games/delete']+['games/uninstall']*3 and not (W/'data/homebrew/uno').exists() and (W/'data/homebrew/due').exists() and not (W/'user/app/PPSA91002').exists(),(z,u))
    s,r=C('PPSA91005'); C('PPSA91005',r['codice']); z=esito(); ok('gioco aperto: non lo rimuove e dice perché',z['fase']==6 and z['errore']=='game_active' and (W/'user/app/PPSA91005').exists(),z)
    s,r=C('PPSA91006'); C('PPSA91006',r['codice']); z=esito(); ok('eliminazione fallita: si ferma lì e non disinstalla',z['fase']==6 and z['errore']=='a_meta' and (W/'user/app/PPSA91006').exists() and ('games/uninstall','PPSA91006') not in giro,z)
    a=(W/'data/plancia/rimosse').read_text('utf8').splitlines(); ok('annota solo le app rimosse davvero',[x[:10] for x in a]==['PPSA91001\t','PPSA91002\t'] and all(len(x)>10 for x in a),a)
    fine=time.time()+10
    while time.time()<fine and len(console(9305)['titoli'])!=6: time.sleep(.3)
    ok('dopo la rimozione rilegge i titoli',len(console(9305)['titoli'])==6); s,r=C('PPSA91007'); C('PPSA91007',r['codice']); c,e=chiudi(p,9305); ok('chiusa a metà: finisce la rimozione, memoria pulita',c and not (W/'user/app/PPSA91007').exists(),e)
    p=avvia('rimuovi',9306,'--sm','9391','--lontano','1'); console(9306); s,r=C('PPSA91005',porta=9306); v=[C('PPSA91005','1',porta=9306) for _ in range(5)]; dopo=C('PPSA91005',porta=9306); prendi(9306,'/api/chiudi','POST',e=X); o,e=p.communicate(timeout=20); a=re.search(rb'avviso: Plancia: (\d{6})\nProva "5"',o)
    ok('da telefono o PC il codice va solo sulla TV',s==200 and r['codice'] is None and a,(s,r,o[-200:])); ok('cinque codici sbagliati: blocco di un minuto',[x[0] for x in v]==[403]*4+[429] and dopo==(429,{'errore':'troppi'}),(v,dopo)); ok('rimozione da fuori: memoria pulita',p.returncode==0 and b'Sanitizer' not in e,e[-300:]); h.shutdown()
def altra(casa,porta,n):
    p=avvia(casa,porta); t=time.time(); j=console(porta); ok(f'{casa}: {len(j["titoli"])} titoli in {time.time()-t:.1f} s',len(j['titoli'])==n,len(j['titoli']))
    ok(f'{casa}: programmi letti senza cadere',len(j['programmi'])==(200 if casa=='enorme' else 80),len(j['programmi']))
    if casa=='enorme': x=j['titoli'][0]; i=int(x['id'][4:])-80000; ok('enorme: nome, versione e ore',x['nome'].endswith(f' {i}') and x['ver']=='1.%02d'%(i*3) and 'secondi' in x,x)
    else: ok('rotta: ogni immagine dà un esito',all(prendi(porta,f'/sfondo/{t["id"]}')[0] in(200,404) for t in j['titoli'])); ok('rotta: database rifiutato',not j['db']); ok('rotta: errori e avvio letti senza cadere, ancora in partenza',j['avvio']['attesa'] and j['avvio']['voci'][0]=={'posto':'sparito','nome':'sparito','corre':2,'manca':1} and all(len(e.get('n',''))<160 for e in j['errori']),(j['avvio'],len(j['errori'])))
    c,e=chiudi(p,porta); ok(f'{casa}: memoria pulita',c,e)
for P in (9301,9302,9303,9304,9305,9306): # istanze rimaste da una prova interrotta
    for _ in range(80):
        try: prendi(P,'/api/chiudi','POST',e='X-Plancia: 1\r\n'); time.sleep(.1)
        except ConnectionRefusedError: break
L=[threading.Thread(target=normale),threading.Thread(target=viva),threading.Thread(target=rimuovi),threading.Thread(target=altra,args=('enorme',9302,300)),threading.Thread(target=altra,args=('rotta',9303,120))]; [t.start() for t in L]; [t.join() for t in L]
print(sum(esiti),'su',len(esiti)); sys.exit(not(len(esiti)>=83 and all(esiti)))
