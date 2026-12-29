"""Confronta il lettore minimo con il vero SQLite, poi lo prende a sassate con file rovinati (compilato con i controlli di memoria)."""
import sqlite3,subprocess,sys,random,os,shutil,tempfile,time
B=sys.argv[1]; T=tempfile.mkdtemp(); R=random.Random(14); os.environ['ASAN_OPTIONS']='detect_leaks=1:allocator_may_return_null=1'
def f(v): return 'n' if v is None else f'i{v}' if isinstance(v,int) else 'r%.17g'%v if isinstance(v,float) else 't'+v.encode().hex() if isinstance(v,str) else 'b'+v.hex()
def lancia(db,wal,t=None): return subprocess.run([B,db,wal]+([t] if t else []),capture_output=True,timeout=20)
def val(): return R.choice([None,0,1,-1,R.randint(-2**63,2**63-1),R.randint(-300,300),R.random()*1e9,'à'*R.randint(0,40),'x'*R.randint(0,9000),os.urandom(R.randint(0,300))])
ok=0
for ps in (512,1024,4096,16384,65536):
    for wal in (0,1):
        p=f'{T}/{ps}{wal}.db'; c=sqlite3.connect(p); c.execute(f'pragma page_size={ps}'); c.execute('pragma journal_mode='+('wal' if wal else 'delete')); c.execute('pragma wal_autocheckpoint=0')
        c.execute('create table "tbl_a" (id INTEGER PRIMARY KEY, [due col] TEXT DEFAULT \'a,b)\', c NUMERIC(10,2), `d`, UNIQUE(id,c))'); c.execute('create table vuota(x)'); c.commit()
        c.executemany('insert into tbl_a values(?,?,?,?)',[(i*3,val(),val(),val()) for i in range(700)]); c.commit()
        c.execute('alter table tbl_a add column nuova'); c.execute('delete from tbl_a where id%7=0'); c.execute('update tbl_a set c=5 where id%11=0'); c.executemany('insert into tbl_a values(?,?,?,?,?)',[(9000+i,val(),val(),val(),val()) for i in range(60)]); c.commit()
        d=f'{T}/copia.db'; shutil.copy(p,d); w=p+'-wal'
        if wal: assert os.path.getsize(w)>1000; shutil.copy(w,d+'-wal')
        elif os.path.exists(d+'-wal'): os.remove(d+'-wal')
        for t in ('tbl_a','vuota'):
            r=lancia(d,d+'-wal',t); att='\n'.join('|'.join(map(f,x)) for x in c.execute(f'select * from {t} order by rowid')); assert r.returncode==0 and r.stdout.decode().rstrip('\n')==att,(ps,wal,t,r.returncode,r.stderr[-600:]); ok+=1
        assert lancia(d,d+'-wal').stdout.decode().split()==['T','tbl_a','T','vuota']; c.close()
print('uguali al vero SQLite:',ok,'tabelle')
base={k:open(f'{T}/{k}.db','rb').read() for k in('5120','10240','40960')}; n=rif=0; t0=time.time()
while time.time()-t0<30:
    b=bytearray(base[R.choice(list(base))])
    for _ in range(R.choice([1,3,20,200])): b[R.randrange(100 if R.random()<.4 else len(b))]=R.randrange(256)
    if R.random()<.2: b=b[:R.randrange(len(b))]
    open(f'{T}/r.db','wb').write(b); r=lancia(f'{T}/r.db','/nessuno','tbl_a'); assert r.returncode in(0,3) and b'Sanitizer' not in r.stderr and b'runtime error' not in r.stderr,r.stderr[:1500]; n+=1; rif+=r.returncode==3
print('file rovinati:',n,'rifiutati',rif,'arresti 0'); shutil.rmtree(T)
