"""Costruisce console finte per le prove: normale, vuota, enorme e piena di file rovinati. Nomi inventati."""
import json,os,pathlib,random,shutil,sqlite3,struct,sys,zlib
def png(w,h,c): r=b''.join(b'\0'+bytes(c)*w for _ in range(h)); k=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); return b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+k(b'IDAT',zlib.compress(r))+k(b'IEND',b'')
def buco(p,n): p.parent.mkdir(parents=True,exist_ok=True); f=open(p,'wb'); f.truncate(n); f.close()
def scrivi(p,b): p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(b if isinstance(b,bytes) else b.encode())
def par(nome,ver,**k): return b'\xef\xbb\xbf'+json.dumps({'contentVersion':ver,'localizedParameters':{'defaultLanguage':'ja-JP','ja-JP':{'titleName':nome}},**k}).encode()
def db(R,righe,wal=False):
    p=R/'system_data/priv/mms/app.db'; p.parent.mkdir(parents=True,exist_ok=True); c=sqlite3.connect(p); c.execute('pragma journal_mode='+('wal' if wal else 'delete')); c.execute('pragma wal_autocheckpoint=0')
    for u in('0001','0002'): c.execute(f'create table tbl_iconinfo_{u}(titleId TEXT PRIMARY KEY,titleName TEXT,localConceptId INTEGER,lastPlayedDate TEXT)'); c.execute(f'create table tbl_concepticoninfo_{u}(localConceptId INTEGER PRIMARY KEY,conceptName TEXT,lastPlayedDate TEXT,totalPlayedTime INTEGER,primaryTitleId TEXT)')
    for n,(t,u,s,d) in enumerate(righe,1): c.execute(f'insert into tbl_iconinfo_{u} values(?,?,?,?)',(t,'x',n,d)); c.execute(f'insert into tbl_concepticoninfo_{u} values(?,?,?,?,?)',(n,'x',d,s,t if n%2 else 'PPSA00000'))
    c.commit()
    if wal: shutil.copy(p,str(p)+'.k'); shutil.copy(str(p)+'-wal',str(p)+'-wal.k'); c.close(); shutil.move(str(p)+'.k',p); shutil.move(str(p)+'-wal.k',str(p)+'-wal')
    else: c.close()
def fai(base):
    b=pathlib.Path(base); shutil.rmtree(b,ignore_errors=True); A=b/'normale'; u=A/'user'; m=u/'appmeta'
    scrivi(m/'PPSA90001/param.json',json.dumps({'pubtools':{'creationDate':'2026-09-17 03:02:36'},'contentVersion':'01.003.001','versionFileUri':'https://sgst.prod.dl.playstation.net/x.xml   ','localizedParameters':{'defaultLanguage':'en-US','en-US':{'titleName':'English'},'it-IT':{'titleName':'Città & <b>"Draghi"</b> \U0001f409'}}})); scrivi(m/'PPSA90001/icon0.png',png(512,512,(200,30,60))); scrivi(m/'PPSA90001/pic0.png',png(3840,2160,(20,90,160))); buco(u/'app/PPSA90001/app.pkg',90_000_000_000); buco(u/'patch/PPSA90001/p.pkg',5_500_000_000); buco(u/'addcont/PPSA90001/a/b.pkg',500_000_000)
    scrivi(m/'PPSA90002/param.json',par('日本のゲーム','01.905.000')); buco(u/'app/PPSA90002/app.pkg',12_300_000_000)
    s=b'APP_VER\0TITLE\0TITLE_05\0'; v=[b'01.07\0\0\0',b'English PS4\0',b'Gioco PS4\0']; o=[0,8,14]; d=0; e=b''
    for k,x in zip(o,v): e+=struct.pack('<HHIII',k,0x0204,len(x),len(x),d); d+=len(x)
    h=20+len(e); scrivi(u/'app/CUSA90003/sce_sys/param.sfo',b'\0PSF'+struct.pack('<IIII',0x101,h,h+len(s),3)+e+s+b''.join(v)); buco(u/'app/CUSA90003/app.pkg',33_000_000_000)
    scrivi(m/'PPSA90004/param.json',par('Homebrew','00.001.000')); scrivi(u/'app/PPSA90004/mount.lnk','/data/homebrew/PPSA90004-app\n'); buco(A/'data/homebrew/PPSA90004-app/a/dati.bin',7_000_000_000)
    scrivi(m/'PPSA90005/param.json',par('Su USB','01.000.000')); scrivi(u/'app/PPSA90005/mount.lnk','/mnt/usb0/homebrew/PPSA90005')
    scrivi(m/'PPSA90006/param.json',par('Su disco esterno','01.010.000')); buco(A/'mnt/ext0/user/app/PPSA90006/app.pkg',61_000_000_000)
    scrivi(u/'app/NPXS40172/app.pkg','x'); scrivi(u/'app/lost+found/x','x'); scrivi(u/'app/PPSA90007/mount.lnk','/data/../../etc'); (u/'app/PPSA90002/giro').symlink_to('/')
    db(A,[('PPSA90001','0001',3600*37+45*60,'2026-12-25 13:58:05.090'),('PPSA90001','0002',900,'2026-11-01 10:00:00.000'),('PPSA90002','0001',56237,'2025-08-19 18:49:29.160'),('CUSA90003','0002',None,None)],True)
    Y=A/'data/pldmgr/payloads'; scrivi(Y/'repo/uno@e8/uno_v1.8.1.elf',b'\x7fELF'); scrivi(Y/'repo/uno@e8/meta.json',json.dumps({'id':'uno','name':'Uno "bello" <b>','version':'v1.8.1','filename':'../../../etc/passwd'}))
    M=b'progtre-version:2.10.13'; scrivi(Y/'local/tre/Pro-Tre-2.1.1-14.42.elf',b'\0'*(65536-len(M)+3)+M+b'\0'*70000)   # la versione cade a cavallo tra due blocchi
    scrivi(Y/'local/due/Due-Gestore-2.1.1-14.42.elf',b'x'*300); scrivi(Y/'local/quattro/quattro.elf',b'a'*196530+b'{"titleId": "PPSA90001", "altro": 1, "it": {"titleName": "Quattro di Prova v1.0.5"}}'); scrivi(Y/'local/cinque/cinque.elf',b'clang version 18.1.3 -version:x nome-version:7'+b'\0'*9); scrivi(Y/'local/sei/sei.elf',b'fine-version:3.4'); scrivi(Y/'local/tre/meta.json','{}')
    scrivi(Y/'local/note.txt','x'); scrivi(Y/'local/sette/leggimi.txt','x'); (Y/'local/otto.elf').mkdir(parents=True); (Y/'local/nove').mkdir(); (Y/'local/nove/giro.elf').symlink_to('/dev/zero'); scrivi(Y/'pldmgr/pldmgr_v0.6.7.elf','x')
    # diagnosi: avvio automatico, processi (il terzo col nome tagliato a 19 lettere) ed errori. SEGRETO non deve mai uscire
    scrivi(A/'data/pldmgr/autoload.txt','repo/uno@e8\r\n!40000\nlocal/quattro\nlocal/nome-molto-lungo-davvero\nlocal/../x\n# nota\nzz\n'); scrivi(A/'data/pldmgr/pldmgr_config.txt','AUTOLOAD_ENABLED=1\nAUTOLOAD_DELAY=5\n'); scrivi(A/'processi','pldmgr.elf -9999\nuno.elf -100\nnome-molto-lungo-da -90\n')
    def err(casa,n,c,t,tick,msg='x\nSEGRETO',**k): scrivi(casa/f'system_data/priv/error/history/{n}.json',b'\xef\xbb\xbf'+json.dumps({'shortError':c,'titleId':t,'tick':tick,'messageBuffer':msg,'displayVersion':'26.08-14.42.00.01-00.00.00.0.1',**k}).encode())
    T=(1798000000+62135596800)*10**6; err(A,'a','CE-108255-1','PPSA90001',T,'SEGRETO uno\nCittà "Draghi"\nSEGRETO due'); err(A,'b','CE-108255-1','NPXS40001',T+5*10**6); err(A,'c','CE-112988-9','NPXS40087',T+9*10**6,'SEGRETO\n1. SEGRETO',displayVersion='23.01-07.61.00.00-x'); err(A,'d','<b>','PPSA90001',T); err(A,'e','CE-100006-7','PPSA90001','ieri'); scrivi(A/'system_data/priv/error/history/f.json','{'); scrivi(A/'system_data/priv/error/history/nota.txt','x')
    W=b/'rimuovi'; scrivi(W/'user/app/PPSA91001/app.pkg','x'*5000); scrivi(W/'user/app/PPSA91005/app.pkg','x'); scrivi(W/'user/app/PLDM00001/sce_sys/param.json',par('Gestore','01.000.000')); scrivi(W/'user/app/PPSA91007/app.pkg','x')
    for t,c in(('PPSA91002','uno'),('PPSA91003','due'),('PPSA91004','due'),('PPSA91006','sei')): scrivi(W/f'user/app/{t}/mount.lnk',f'/data/homebrew/{c}'); scrivi(W/f'data/homebrew/{c}/dati.bin','x'*9000)
    U=b/'viva'; (U/'user/app').mkdir(parents=True); scrivi(U/'data/pldmgr/autoload.txt','local/kstuff\n'); scrivi(U/'processi','pldmgr.elf -9999\nkstuff.elf -5\n'); err(U,'a','CE-108262-9','NPXS40000',T)
    for x in('user/app','system_data'): (b/'vuota'/x).mkdir(parents=True)
    scrivi(b/'storta/user/app/PLNC00001/sce_sys','x')   # qui il riquadro non si può creare: al posto della cartella c'è un file
    for x in('tv','tolta'): (b/x/'user/app').mkdir(parents=True); (b/x/'data').mkdir()
    scrivi(b/'tolta/data/plancia/icona','1')   # icona già creata una volta e poi eliminata da chi usa Plancia
    R=random.Random(5); L=b/'enorme'
    for i in range(300): t=f'PPSA{80000+i}'; scrivi(L/f'user/appmeta/{t}/param.json',par(f'Titolo di prova numero {i}','01.%03d.000'%(i*3))); buco(L/f'user/app/{t}/app.pkg',R.randrange(10**7,3*10**10))
    db(L,[(f'PPSA{80000+i}','0001',R.randrange(10**6),'2026-0%d-11 10:00:00.000'%(1+i%9)) for i in range(300)])
    for i in range(260): scrivi(L/f'data/pldmgr/payloads/local/p{i}/prog-{i}-1.{i}.elf','x')
    for i in range(40): scrivi(b/f'rotta/data/pldmgr/payloads/repo/r{i}/f{i}.elf',R.randbytes(3000)+b'-version:'+R.randbytes(9)+b'"titleName"'+R.randbytes(R.randrange(200))); scrivi(b/f'rotta/data/pldmgr/payloads/local/l{i}/f{i}.elf',R.randbytes(3000)+b'ab-version:1.'+R.randbytes(9)+b'"titleName": "'+R.randbytes(R.randrange(200))); scrivi(b/f'rotta/data/pldmgr/payloads/repo/r{i}/meta.json',R.choice([b'',b'{',b'{"name":5}',b'{"version":"'+b'9'*5000+b'","name":"'+b'z'*5000+b'"}',R.randbytes(400)]))
    K=b/'rotta'
    for i in range(120):
        t=f'PPSA{70000+i}'; g=bytearray(par('Rovinato "\\ \x01','01.001.000')+b' '*R.randrange(9))
        for _ in range(R.choice([1,4,30])): g[R.randrange(len(g))]=R.randrange(256)
        scrivi(K/f'user/appmeta/{t}/param.json' if i%2 else K/f'user/app/{t}/sce_sys/param.sfo',bytes(g[:R.randrange(1,len(g))] if i%3 else g) if i%2 else b'\0PSF'+R.randbytes(R.randrange(200))); scrivi(K/f'user/appmeta/{t}/icon0.png',R.randbytes(50)); x=bytearray(png(64,64,(1,2,3))); x[R.randrange(len(x))]^=255; scrivi(K/f'user/appmeta/{t}/pic0.png',bytes(x)); (K/f'user/app/{t}').mkdir(parents=True,exist_ok=True)
    for i in range(60): scrivi(K/f'system_data/priv/error/history/{i}.json',R.choice([b'',b'{"shortError":"CE-108255-1","titleId":"PPSA12345","tick":'+b'9'*R.randrange(1,40)+b',"messageBuffer":"a\\n'+b'z'*R.randrange(3000)+b'"}',R.randbytes(300)]))
    scrivi(K/'data/pldmgr/autoload.txt',b'local/sparito\n!-5\n!99999999999999999999\nlocal/'+b'q'*300+b'\n'+R.randbytes(500)+b'\nrepo/\n'); scrivi(K/'processi','payload.elf -5\npldmgr.elf -5\n'+'x'*200+'\n')
    scrivi(K/'system_data/priv/mms/app.db',b'SQLite format 3\0'+R.randbytes(9000))
if __name__=='__main__': fai(sys.argv[1])
