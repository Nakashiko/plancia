"""Le autorità di cui ci si fida per https (elenco di Mozilla, da certifi): uso radici.py <cacert.pem> <uscita>. Ogni certificato: 4 byte di lunghezza, poi i suoi byte; alla fine quattro zeri."""
import base64,re,struct,sys
c=[base64.b64decode(x) for x in re.findall(r'-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----',open(sys.argv[1],encoding='utf8').read(),re.S)]; assert len(c)>100
open(sys.argv[2],'wb').write(b''.join(struct.pack('<I',len(x))+x for x in c)+bytes(4)); print(len(c),'autorità',sum(map(len,c)),'byte')
