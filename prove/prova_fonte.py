"""Prove del servizio versioni: risposta vera di Sony, richieste ostili, versioni non ancora uscite."""
import json,pathlib,sys,threading,urllib.request,urllib.error; q=pathlib.Path(__file__).parent; sys.path.insert(0,str(q.parent/'servizio')); import fonte,http.server
s=fonte.Server(('127.0.0.1',9391),fonte.S); threading.Thread(target=s.serve_forever,daemon=True).start(); E=[]
def ok(n,c,d=''): E.append(bool(c)); print('ok  ' if c else 'NO  ',n,'' if c else d)
def chiedi(b,v='/versioni'):
    try: r=urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9391'+v,data=b),timeout=30); return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code,None
g=[(p.parent.name,json.loads(p.read_text('utf-8-sig'))) for p in sorted(pathlib.Path(sys.argv[1]).glob('*/param.json'))]
n,r=chiedi(json.dumps({'giochi':[{'id':t,'uri':j['versionFileUri'].strip()} for t,j in g]}).encode()); ok('Sony risponde per tutti',n==200 and len(r)==len(g) and all('ver' in x and x['fw'] and x['data'] for x in r.values()),r)
for t,j in g: print('    ',t,'installata',j['contentVersion'],'| pubblicata',r[t].get('ver'),r[t].get('data'),hex(r[t].get('fw',0)))
u=g[0][1]['versionFileUri'].strip()
for x in ('http://127.0.0.1/a','https://sgst.prod.dl.playstation.net.cattivo.example/sgst/prod/00/np/PPSA00000_00/'+u[-48:],u.replace('https','file'),u+'?x=1',u.replace('/np/','/np/../')): ok('indirizzo rifiutato '+x[:44],chiedi(json.dumps({'giochi':[{'id':'PPSA00000','uri':x}]}).encode())==(200,{}))
for b in (b'{',b'[]',b'{"giochi":5}',b'{"giochi":[1]}',b'{"giochi":[{"id":5,"uri":[]}]}'): ok('richiesta storta '+b.decode(),chiedi(b)[0]==400)
X=lambda p: f'<title_patch nptitleid="PPSA00000_00"><app_tag name="_Import20261207135419">{p}</app_tag></title_patch>'.encode(); P='<package content_ver="{}" system_ver="339738629"{}>{}</package>'
ok('salta prove riservate e pre-download',fonte.leggi(X(P.format('03.000.000',' selective="true"','')+P.format('02.000.000','','<distro_predownload installable_date="x"/>')+P.format('01.004.000','','')),'PPSA00000','2026-12-08')=={'ver':'01.004.000','data':'2026-12-08','fw':339738629})
ok('solo versioni riservate: nessuna',"errore" in fonte.leggi(X(P.format('03.000.000',' selective="true"','')),'PPSA00000'))
for n,b,c in(('bomba xml',b'<!DOCTYPE x [<!ENTITY a "b">]><title_patch nptitleid="PPSA00000_00"/>','PPSA00000'),('gioco sbagliato',X(''),'PPSA11111')):
    try: fonte.leggi(b,c); ok(n,False)
    except ValueError: ok(n,True)
T=json.loads(fonte.NOTE.read_text('utf-8'))
try: fonte.controlla(T); ok('note.json valido',True)
except Exception as k: ok('note.json valido',False,k)
c0,t0=next((c,g['tappe']) for c,g in T.items() if len(g['tappe'])>1)
ok('note solo fino alla pubblicata',[x['ver'] for x in fonte.note(c0,t0[-2]['ver'])['note']['tappe']]==[x['ver'] for x in t0[:-1]]); ok('gioco senza note',fonte.note('PPSA00000','09.000.000')=={})
for n,f in (('ordine sbagliato',lambda g:g['tappe'].reverse()),('link non https',lambda g:g['tappe'][0].update(url='javascript:alert(1)')),('lingua mancante',lambda g:g['tappe'][0].update(en=[]))):
    k=json.loads(json.dumps(T)); f(k[c0])
    try: fonte.controlla(k); ok('note rifiutate: '+n,False)
    except AssertionError: ok('note rifiutate: '+n,True)
ok('nome della versione dal tag',[fonte.dal_tag(x) for x in ('v2.2.0','elnino-v1.0.7','1.17beta13b','0.4a','v1.16.1-ng','v4','latest','../x')]==['2.2.0','1.0.7','1.17beta13b','0.4a','1.16.1-ng','4','',''],[fonte.dal_tag(x) for x in ('v2.2.0','elnino-v1.0.7','1.17beta13b','0.4a','v1.16.1-ng','v4','latest','../x')])
a=json.loads(fonte.AUTORI.read_text('utf-8')); ok('elenco autori valido',all(k==fonte.piatto(k) and fonte.REPO.fullmatch(v) for k,v in a.items()))
k=fonte.leggi_catalogo(json.dumps({'payloads':[{'id':'a','name':'A','version':'1','source':'https://github.com/x/y/releases'},{'id':'b','name':'B','version':'2','source':'https://github.com.cattivo.example/x/y/releases'},{'id':5},{'id':'c','name':'C','version':'3','source':'https://github.com/x/../releases'}]}).encode()); ok('catalogo ostile: solo pagine GitHub vere',[k[x]['repo'] for x in 'abc']==['x/y','',''],k)
n,r=chiedi(json.dumps({'programmi':[['zftpd'],['','ps5dm'],['Breeze'],['mai sentito'],[],['../../x']]}).encode(),'/programmi'); ok('programmi: noti, sconosciuti, ostili',n==200 and r[0]['catalogo']['ver'] and r[0]['autore']['ver'] and r[1]['autore']['ver'] and r[1]['autore']['data'] and r[2]['fonte'].endswith('/Breeze/releases') and [('errore' in x) for x in r]==[False]*3+[True]*3,r)
for x in r[:3]: print('    ',json.dumps({k:v for k,v in x.items() if k!='icona'},ensure_ascii=False))
for b in (b'{"programmi":5}',b'{"programmi":["a"]}',b'{"programmi":[[1]]}',json.dumps({'programmi':[['a']]*201}).encode()): ok('programmi: richiesta storta',chiedi(b,'/programmi')[0]==400)
ok('icone: catalogo e repo, solo immagini',all(fonte.DISEGNO.fullmatch(x['icona']) for x in r[:3]) and 'icona' not in r[3],[x.get('icona','')[:40] for x in r])
ok('icone ostili scartate',fonte.leggi_icone(json.dumps({'icons':{'a':'data:image/png;base64,'+'A'*40,'b':'data:text/html;base64,'+'A'*40,'c':'https://x.example/a.png','d':'data:image/png;base64,'+'A'*40+'" onerror=x','e':5}}).encode()).keys()=={'a'})
ok('repo che ha cambiato nome',fonte.autore('itsPLK/pldmgr')['ver'].startswith('0.'))
import socket,time
ok('troppi giochi in una volta',chiedi(json.dumps({'giochi':[{'id':'PPSA00000','uri':u}]*301}).encode())[0]==400)
fonte.CONTO.clear(); q=[chiedi(b'{')[0] for _ in range(32)]; ok('oltre 30 al minuto si ferma',q==[400]*30+[429]*2,q); fonte.CONTO.clear(); ok('dopo il minuto riparte',chiedi(b'{')[0]==400)
m=[socket.create_connection(('127.0.0.1',9391)) for _ in range(6)]; time.sleep(.3); x=socket.create_connection(('127.0.0.1',9391)); x.settimeout(3)
try: chiusa=x.recv(1)==b''
except ConnectionError: chiusa=True
except TimeoutError: chiusa=False
ok('settima connessione muta rifiutata',chiusa); [y.close() for y in m+[x]]; time.sleep(.5); ok('liberate le connessioni riparte',chiedi(b'{')[0]==400 and not fonte.APERTE.get('127.0.0.9'),fonte.APERTE)
print(sum(E),'su',len(E)); sys.exit(not all(E))
