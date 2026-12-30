"""Una console in memoria per provare la pagina File: risponde come file.c, con nomi inventati."""
import json,urllib.parse
G=1<<30
class Finti:
    def __init__(s,tv=True):
        s.tv=tv; s.inv=None; s.giri_tot=4; s.dati={}; s.bigl={}; s.chiesti=[]; s.lav={'numero':0,'tipo':'-','fase':0,'fatti':0,'totale':0,'file':0,'liberati':0,'errore':'','da':'','a':'','n':0,'fatte':0}; s.giri=0; s.pesate=0
        s.t={'/data':1,'/data/homebrew':1,'/data/homebrew/PPSA91001-app':1,'/data/homebrew/Un nome di cartella molto lungo che deve andare a capo senza uscire.exfat':12*G,'/data/pldmgr':1,'/data/vecchiaapp':1,'/data/vecchiaapp/settings.ini':812,'/data/vecchiaapp/thumbs':1,'/data/downloads':1,'/data/downloads/archivio.zip':3*G,'/data/downloads/note <b>.txt':2400,'/data/collegamento':2,'/mnt/usb0':1,'/mnt/usb0/homebrew':1,'/system':1,'/system/lib.sprx':9000,**{f'/data/homebrew/PPSA91001-app/f{i:03}.bin':i*10**5 for i in range(1,161)}}
    def sotto(s,v): return [p for p in s.t if p.startswith(v+'/')]
    def peso(s,v): return sum(s.t[p] for p in s.sotto(v) if s.t[p]>2) if s.t[v]==1 else s.t[v]
    def blocco(s,v): return 'sistema' if v.startswith('/system') else 'protetto' if v.startswith('/data/pldmgr') else 'installata' if v in('/data/homebrew','/data/homebrew/PPSA91001-app') else None
    def __call__(s,verbo,corpo,chiave):
        q=dict(urllib.parse.parse_qsl(corpo or '',keep_blank_values=True)); s.chiesti.append((verbo,q)); v=q.get('via',''); st,o=s.fai(verbo,q,v,chiave); return st,json.dumps(o)
    def fai(s,verbo,q,v,chiave):
        if verbo in('negozio','scheda','app'): return 409,{'errore':'rete'}
        if verbo=='abbina': return (200,{}) if 'codice' not in q else (200,{'chiave':'a'*32}) if q['codice']=='123456' else (403,{'errore':'sbagliato'})
        if not s.tv and chiave!='a'*32: return 401,{'errore':'chiave'}
        if verbo=='coda': return 200,{'v':0,'serie':'/data/downloads','coda':[]}
        if verbo=='catalogo': return 200,{'sources':[]}
        if verbo=='lavoro':
            if 0<s.lav['fase']<5:
                s.giri+=1; s.lav.update(fase=2,fatte=0,fatti=min(s.lav['totale'],s.lav['totale']*s.giri//s.giri_tot))
                if s.giri>=s.giri_tot: s.finisci()
            return 200,s.lav
        if verbo=='cerca':
            if not q.get('q','').strip(' *'): return 400,{'errore':'vuota'}
            f=lambda x:x.lower().replace('à','a'); w=f(q['q']).replace('*',' ').split(); s.num=getattr(s,'num',0)+1; s.tr=[p for p in s.t if p.startswith((v or '')+'/') and (v or not p.startswith('/system')) and all(k in f(p.rsplit('/',1)[1]) for k in w)][:500]; s.passi=0; s.fermo=False; return 202,{'numero':s.num}
        if verbo=='smetti': s.fermo=True; return 200,{}
        if verbo=='cercando':
            if int(q['numero'])!=s.num: return 410,{'errore':'scaduta'}
            s.passi+=1; fino=len(s.tr) if s.passi>=getattr(s,'giri_cerca',2) else min(s.passi,len(s.tr)); fase=4 if s.fermo else 3 if s.passi>=getattr(s,'giri_cerca',2) and len(s.tr)==500 else 2 if s.passi>=getattr(s,'giri_cerca',2) else 1; o=[]
            for p in s.tr[int(q['da']):fino]:
                x={'via':p,'n':p.rsplit('/',1)[1],'c':s.t[p] if s.t[p]<3 else 0,'b':-1 if s.t[p]==1 else s.t[p],'t':1798500000}; k=s.blocco(p)
                if k: x['k']=k
                o.append(x)
            return 200,{'fase':fase,'viste':s.passi*1500,'salti':0,'voci':o}
        if verbo=='leggi':
            b=s.dati.get(v,b'x=1\n'); 
            if b'\0' in b: return 409,{'errore':'non_testo'}
            da=max(0,len(b)-60) if 'coda' in q else int(q.get('da') or 0); f=min(len(b),da+60); return 200,{'b':len(b),'da':da,'fine':f,'testo':b[da:f].decode()}
        if verbo=='ferma': s.lav['fase']=7; return 200,s.lav
        if verbo=='elenco':
            if not v: return 200,{'via':'','scrivi':False,'posti':[{'n':'/data','scrivi':True,'libero':289*G,'totale':825*G},{'n':'/mnt/usb0','scrivi':True,'libero':40*G,'totale':58*G},{'n':'/system','scrivi':False,'libero':0,'totale':G}],'avanzi':[{'via':'/data/vecchiaapp','tipo':'r','di':'Vecchia App'}] if '/data/vecchiaapp' in s.t else []}
            if v not in s.t: return 404,{'errore':'sparito'}
            s.pesate+=1; pesa=s.pesate<2; o=[]
            for p in s.sotto(v):
                if '/' in p[len(v)+1:]: continue
                x={'n':p[len(v)+1:],'c':s.t[p] if s.t[p]<3 else 0,'b':-1 if s.t[p]==1 and pesa else s.peso(p),'t':1798500000}; k=s.blocco(p)
                if k: x['k']=k
                if p=='/data/homebrew/PPSA91001-app': x['app']='Gioco <i>'; x['id']='PPSA91001'
                o.append(x)
            return 200,{'via':v,'su':'','scrivi':not v.startswith('/system'),'libero':289*G,'totale':825*G,'di':'Gioco <i>' if v.startswith('/data/homebrew/PPSA91001-app') else None,'voci':o,'resto':0,'pesa':pesa}
        if verbo in('apri','consegna','annulla'):
            i=s.inv
            if not i or i['id']!=q['id']: return 410,{'errore':'scaduta'}
            if verbo=='annulla': s.inv=None; return 200,{}
            if verbo=='apri':
                r=q['file']
                if r.split('/')[0] not in i['nomi']: return 409,{'errore':'percorso'}
                if r.endswith('/'): i['f'][r]=None; return 200,{'da':0}
                i['f'].setdefault(r,bytearray()); i['ora']=r; i['b']=int(q['b']); return 200,{'da':len(i['f'][r])}
            if sum(len(b) for b in i['f'].values() if b is not None)!=i['tot']: return 409,{'errore':'cambiato'}
            for r,b in i['f'].items():
                x,_,y=r.partition('/'); p=v0=i['via']+'/'+i['nomi'][x]
                for k in y.split('/')[:-1] if y else []: s.t[p]=1; p+='/'+k
                if y.endswith('/') or b is None: s.t[p]=1
                else:
                    if y: s.t[p]=1; p+='/'+y.split('/')[-1]
                    s.t[p]=max(3,len(b)); s.dati[p]=bytes(b)
            s.inv=None; return 200,{'fatto':i['via']+'/'+list(i['nomi'].values())[0],'n':len(i['nomi'])}
        if verbo=='scarica':
            if s.blocco(v)=='sistema': return 409,{'errore':'sistema'}
            z='nomi' in q or s.t[v]==1; n=v.rsplit('/',1)[1]+('.zip' if z else ''); s.bigl['b'*32]=(n,s.dati.get(v,b'zip' if z else b'dati')); return 200,{'biglietto':'b'*32,'b':len(s.bigl['b'*32][1]),'nome':n}
        if s.lav['fase'] in(1,2,3) or s.inv: return 409,{'errore':'occupato'}
        if verbo=='invia':
            m={}
            for n in q['nomi'].split('\n'):
                k=n
                if v+'/'+n in s.t:
                    if 'doppio' not in q: return 409,{'errore':'esiste','voce':n}
                    a,_,e=n.rpartition('.'); k=f'{a} 2.{e}' if a else n+' 2'
                m[n]=k
            s.inv={'id':'c'*32,'via':v,'nomi':m,'f':{},'tot':int(q['b'])}; return 200,{'id':'c'*32}
        if verbo=='cartella':
            p=v+'/'+q['a']
            if '/' in q['a'] or not q['a']: return 409,{'errore':'nome'}
            if p in s.t: return 409,{'errore':'esiste'}
            s.t[p]=1; return 200,{'fatto':p}
        tutte=[v+'/'+x for x in q['nomi'].split('\n')] if 'nomi' in q else [v]; voce={'voce':''} if 'nomi' in q else {}
        for x in tutte:
            if verbo!='copia' and s.blocco(x): return 409,{'errore':s.blocco(x),**({'voce':x.rsplit('/',1)[1]} if voce else {})}
        if verbo=='rinomina':
            p=v.rsplit('/',1)[0]+'/'+q['a']
            if p in s.t: return 409,{'errore':'esiste'}
            for k in [v,*s.sotto(v)]: s.t[p+k[len(v):]]=s.t.pop(k)
            return 200,{'fatto':p}
        if verbo=='elimina' and 'codice' not in q: return 200,{'codice':'654321' if s.tv else None,'di':'Gioco <i>' if v.startswith('/data/homebrew/PPSA91001-app/') else None}
        if verbo=='elimina' and q['codice']!='654321': return 403,{'errore':'sbagliato'}
        s.coda=[]
        for x in tutte:
            a='' if verbo=='elimina' else q['a']+'/'+x.rsplit('/',1)[1]
            if a in s.t:
                if 'doppio' not in q: return 409,{'errore':'esiste',**({'voce':x.rsplit('/',1)[1]} if voce else {})}
                b,_,e=a.rpartition('.'); a=f'{b} 2.{e}' if b else a+' 2'
            s.coda.append((x,a))
        s.giri=0; s.lav=dict(numero=1,tipo=verbo[0] if verbo!='elimina' else 'e',fase=1,fatti=0,totale=sum(s.peso(x) for x in tutte),file=1,n=len(tutte),fatte=0,liberati=0,errore='',da=s.coda[0][0],a=s.coda[0][1]); return 202,{'numero':1}
    def finisci(s):
        s.lav.update(fase=5,fatte=len(s.coda),liberati=s.lav['totale'] if s.lav['tipo']=='e' else 0)
        for v,a in s.coda:
            s.lav.update(da=v,a=a); tutto=[v,*s.sotto(v)]
            if a:
                for k in tutto: s.t[a+k[len(v):]]=s.t[k]
            if s.lav['tipo']!='c':
                for k in tutto: del s.t[k]
