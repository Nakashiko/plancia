/* navigazione */
let larga=0;function misura(){dipingi();if(!$('#spazio').hidden&&larga!=innerWidth){larga=innerWidth;UH.delete($('#nastro'));nastro()}}
function vai(v,ap,anc,fuoco){$$('main>section').forEach(s=>s.hidden=s.id!=v);$$('.aperto').forEach(e=>e.classList.remove('aperto'));$$('[data-v]').forEach(b=>b.dataset.v==v?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'));history.replaceState(TV?history.state:null,'','#'+v);
if(v=='file')leggiF();if(v=='scarica'){CTE=NGE='';for(const k in SCH)if(SCH[k].errore)delete SCH[k];scarica();leggiS()}if(v=='scarica'&&ap?.startsWith('q-'))for(const q of['#scf','#scg','#scq'])$(q).value='';if(ap){const f={versioni:'#fil',spazio:'#fermi'}[v];if(f)$(f).value='';SC[v]=ap;if(stretto())$('#'+v).classList.add('aperto')}if(v!='file'){disegna(v);if(v=='spazio')nastro()}misura();if(fuoco)v=='file'?casaF():casaV(v);piedeV()}
$$('[data-v]').forEach(b=>b.onclick=()=>vai(b.dataset.v));
/* telefono: la campanella porta a Versioni e Diagnosi, l'ingranaggio apre lingua, tema e il resto */
const apriI=s=>{$('.fine').classList.toggle('aperte',s);$('#ingr').setAttribute('aria-expanded',s)};$('#avvisi').onclick=()=>vai(AV.length||AP.length||!CA.some(c=>c.e[0]=='no')?'versioni':'diagnosi');$('#ingr').onclick=()=>apriI(!$('.fine').matches('.aperte'));document.addEventListener('click',e=>{if(!e.target.closest('.fine'))apriI(false)});
/* controller: DualSense con la mappa standard dei browser (0 croce, 1 cerchio, 4 L1, 5 R1, 12-15 direzioni) */
let muta=null;const viste=['stato','spazio','file','scarica','versioni','diagnosi'];
const vivi=q=>$$(q).filter(e=>!e.disabled&&e.tabIndex>=0&&e.getClientRects().length),COSE='button,a[href],input,select';
const fuochi=()=>RM?[...$('#domanda').querySelectorAll('button,input,select')].filter(e=>!e.disabled):[...vivi('.fine button'),...vivi(`main>section:not([hidden]) :is(${COSE})`)];
/* il più vicino in quella direzione, tra quelli dati */
function vicino(a,d,l){const p=a.getBoundingClientRect(),v=d=='su'||d=='giu';let m,k=1/0;for(const e of l){if(e==a)continue;const q=e.getBoundingClientRect(),av=d=='giu'?q.top-p.bottom:d=='su'?p.top-q.bottom:d=='dx'?q.left-p.right:p.left-q.right;if(av<-6)continue;const sov=v?Math.max(0,q.left-p.right,p.left-q.right):Math.max(0,q.top-p.bottom,p.top-q.bottom);if(!v&&sov>4)continue;const n=Math.max(0,av)+sov*(v?.8:2)+(v?Math.abs(q.left+q.width/2-p.left-p.width/2):Math.abs(q.top+q.height/2-p.top-p.height/2))*.15;if(n<k)k=n,m=e}return m}
/* le fasce di una schermata dall'alto in basso; l'elenco è una fascia sola */
function muoviV(d){const v=qualeV(),s='#'+v,a=document.activeElement,det=$(s+' .det'),voci=$$(s+' .voce'),fa=e=>{e.focus({preventScroll:true});e.scrollIntoView({block:'nearest'});const c=$(s+' .voci');if(e==voci[0])c.scrollTop=0};
if(a.closest('.det')){const l=vivi(s+' .det :is('+COSE+')').filter(e=>!e.matches('.torna')),m=a==det?d=='giu'?l[0]:null:vicino(a,d,l),b=det.getBoundingClientRect(),vede=m&&(q=>q.top<b.bottom+b.height*.4&&q.bottom>b.top-b.height*.4)(m.getBoundingClientRect());if(m&&vede)return fa(m);if(d=='sx')return casaV(v);if(d=='su'&&det.scrollTop<2)return $('.diag')?.contains(det)?casaV(v):0;if(d!='dx')det.scrollTop+=(d=='giu'?.5:-.5)*det.clientHeight;return}
if(v=='stato'&&a.matches('.voce')){const cop=$$('#stato .cop'),sol=$$('#stato .voci>.voce'),col=[...$$('#stato .tregr>div')].map(x=>[...x.querySelectorAll('.voce')]),su=sol[0]||[...cop].find(x=>x.matches('.ora'))||cop[0],i=[...cop].indexOf(a),c=col.findIndex(x=>x.includes(a)),r=c<0?-1:col[c].indexOf(a),testa=()=>fa(vivi('.fine button')[0]),basso=a.getBoundingClientRect().bottom;let n;
if(i>=0){if(d=='su')return testa();if(d=='giu')return(n=sol[0]||col[0]?.[0])&&fa(n);n=cop[i+(d=='dx'?1:-1)];if(n||d=='sx')return n&&fa(n)}
else if(c<0){if(d=='su')return cop.length?fa([...cop].find(x=>x.matches('.ora'))||cop[0]):testa();if(d=='giu')return col[0]?.[0]&&fa(col[0][0]);if(d=='sx')return}
else{if(d=='su')return(n=col[c][r-1]||su)?fa(n):testa();if(d=='giu'){n=col[c][r+1]||col[c+1]?.[0];return n&&(r<col[c].length-1||n.getBoundingClientRect().top>=basso)&&fa(n)}n=col[c+(d=='dx'?1:-1)];if(n)return fa(n[Math.min(r,n.length-1)]);if(d=='sx')return}}
if(a.matches('.voce')){const i=voci.indexOf(a);if(d=='sx')return;if(d=='dx'){const x=vivi(s+' .det :is('+COSE+')').find(e=>!e.matches('.torna')),b=det.getBoundingClientRect();if(!leggibile(det))return;if(x&&x.getBoundingClientRect().bottom<=b.bottom)return fa(x);det.tabIndex=-1;return det.focus({preventScroll:true})}const n=voci[i+(d=='giu'?1:-1)];if(n)return fa(n)}
const F=[vivi('.fine button'),vivi(`${s} .sopra :is(${COSE})`),vivi(`${s} .mostra :is(${COSE})`).filter(e=>!e.closest('.det')),voci,vivi(s+' .voci .bt'),vivi(s+' .somma button')],q=F.findIndex(l=>l.includes(a));if(q<0)return d=='su'&&a.matches('h1')?fa(F[0][0]):casaV(v);if(q!=3){const m=vicino(a,d,F[q]);if(m)return fa(m)}if(d=='sx'||d=='dx')return;
for(let i=q+(d=='giu'?1:-1);i>=0&&i<F.length;i+=d=='giu'?1:-1)if(F[i].length)return i==3?casaV(v):fa(F[i][0])}
function muovi(d){if(muta){if(muta.type=='number')muta.value=Math.max(0,(+muta.value||0)+({su:10,giu:-10,dx:1,sx:-1})[d]);else muta.selectedIndex=(muta.selectedIndex+(d=='giu'||d=='dx'?1:-1)+muta.length)%muta.length;const i=muta.id;for(const t of['input','change'])muta.dispatchEvent(new Event(t,{bubbles:true}));if(!muta.isConnected&&i&&$('#'+i)){muta=$('#'+i);muta.classList.add('muta');muta.focus({preventScroll:true})}return}
if(!RM)return inF()?passoF(d):muoviV(d);const a=document.activeElement,l=fuochi();if(!l.includes(a))return l[0]?.focus();if(RM.passo=='guarda'&&(d=='su'||d=='giu')){const s=$('#domanda .scrittura');if(s)s.scrollTop+=(d=='giu'?1:-1)*s.clientHeight*.7;return}
const x=RM.file&&RM.passo!='menu'?vicino(a,d,l):l[l.indexOf(a)+(d=='dx'||d=='giu'?1:-1)];if(x){x.focus({preventScroll:true});x.scrollIntoView({block:'nearest'})}}
function smetti(){muta?.classList.remove('muta');muta=null;piedeV()}
function croce(){const a=document.activeElement;if(muta)return smetti();if(a.id=='scq'&&TV)return cercaC();if(a.matches?.('input,select')){muta=a;a.classList.add('muta');return piedeV()}a.click?.()}
/* il cerchio torna indietro di un passo, sempre lo stesso ordine */
function indietro(){if(muta)return smetti();if(RM)return chiudiD();if(document.activeElement.closest?.('.det'))return casaV();if(inF()&&SF.size){SF.clear();return aggiornaF()}if(inF()&&CE)return chiudiC();if(inF()&&FV)return apriF(sopra(FV),FV);if(!$('#spazio').hidden&&SCELTI.size)return svuota();if($('#stato').hidden)vai('stato','','',true)}
function scheda(n){if(RM)return;smetti();vai(viste[(viste.indexOf(qualeV())+n+viste.length)%viste.length],'','',true)}
function premuto(k){if(inF())return tastoF(k);if(RM||muta)return;const v=qualeV();if(k=='quad'&&v=='spazio'&&document.activeElement.matches('.voce'))prendiV(SC.spazio);if(k=='tri'&&v=='scarica')TV?cercaC():$('#scq').focus()}
const evidenzia=()=>{segna();document.activeElement.classList?.add('scelto');piedeV()};
let giu={},gira=0;function pad(t){const g=[...(navigator.getGamepads?.()||[])].find(Boolean);if(!g){gira=0;H.classList.remove('pad');return}const b=i=>g.buttons[i]?.pressed,x=g.axes[0]||0,y=g.axes[1]||0,Y=g.axes[3]||0,ora={su:b(12)||y<-.6,giu:b(13)||y>.6,sx:b(14)||x<-.6,dx:b(15)||x>.6,croce:b(0),cerchio:b(1),quad:b(2),tri:b(3),l1:b(4),r1:b(5),l2:b(6),r2:b(7),menu:b(9)};
for(const k in ora){if(!ora[k]){delete giu[k];continue}const dir=/^(su|giu|sx|dx)$/.test(k);if(giu[k]===undefined)giu[k]=t+380;else if(dir&&t>giu[k])giu[k]=t+110;else continue;H.classList.add('pad');dir?muovi(k):k=='croce'?croce():k=='cerchio'?indietro():/^[lr]1$/.test(k)?scheda(k=='r1'?1:-1):premuto(k);evidenzia()}
if(Math.abs(Y)>.18)(RM?$('#domanda .scrittura')||$('#domanda'):inF()?$('#fe'):$('#'+qualeV()+' .det')).scrollTop+=Y*22;gira=requestAnimationFrame(pad)}
addEventListener('gamepadconnected',()=>{if(!gira)gira=requestAnimationFrame(pad)});addEventListener('pointerdown',()=>{if(!TV)H.classList.remove('pad');if(muta)smetti()});
/* tastiera del computer: le frecce girano l'elenco */
if(!TV)addEventListener('keydown',e=>{const d={ArrowUp:'su',ArrowDown:'giu',ArrowLeft:'sx',ArrowRight:'dx'}[e.key],a=document.activeElement;if(RM||inF()||!d||a.matches('input,select')||!a.closest('.voci,.det'))return;e.preventDefault();muoviV(d)});
/* TV: il browser della PS5 non passa il controller alle pagine. Misurato sul 14.42: L1 e R1 arrivano come F5 e F6, L2 e R2 come F7 e F8, triangolo F1, quadrato F2, Options F3, le frecce come frecce, la croce come un clic dove sta il puntatore, il cerchio torna indietro nella cronologia e, se è finita, chiude */
let frecce=TV,px=null,py=0,guardia=0,torna=0,ripeti=0;
const utile=()=>!!(muta||RM||$('#stato').hidden||document.activeElement.closest?.('.det')),segna=()=>$$('.scelto').forEach(e=>e.classList.remove('scelto'));
function scegli(){const a=document.activeElement;if(!RM&&(a==document.body||a.closest?.('section[hidden]')||!a.getClientRects().length||a.matches('h1')))inF()?casaF():casaV();else if(RM&&!$('#domanda').contains(a))fuochi()[0]?.focus();evidenzia()}
/* una voce in più nella cronologia, solo quando c'è da tornare indietro: così il cerchio non chiude Plancia a metà */
function veglia(){if(!TV)return;piedeV();const u=utile();if(torna)return;if(u&&!guardia){guardia=1;history.pushState({g:1},'')}else if(!u&&guardia){torna=1;history.back()}}
if(TV){history.scrollRestoration='manual';const ferma=()=>{clearInterval(ripeti);ripeti=0},passo=d=>{frecce=true;H.classList.add('pad');muovi(d);scegli();veglia()};
addEventListener('keydown',e=>{const d={ArrowUp:'su',ArrowDown:'giu',ArrowLeft:'sx',ArrowRight:'dx'}[e.key],n={F5:-1,F6:1}[e.key],k={F1:'tri',F2:'quad',F3:'menu',F7:'l2',F8:'r2'}[e.key];if(!d&&!n&&!k)return;e.preventDefault();ferma();if(n||k){frecce=true;H.classList.add('pad');k?premuto(k):scheda(n);scegli();veglia();return}passo(d);const t=Date.now();ripeti=setInterval(()=>{if(Date.now()-t>6000)ferma();else if(Date.now()-t>380)passo(d)},110)},true);
addEventListener('keyup',ferma,true);addEventListener('blur',e=>{if(e.target==window)ferma()},true);
for(const k of['pointerdown','mousedown','pointerup','mouseup'])addEventListener(k,e=>{if(frecce){e.preventDefault();e.stopImmediatePropagation()}},true);
addEventListener('click',e=>{if(!e.isTrusted)return;if(frecce){e.preventDefault();e.stopImmediatePropagation();scegli();croce();setTimeout(scegli)}setTimeout(veglia)},true);
addEventListener('mousemove',e=>{if(px===null){px=e.clientX;py=e.clientY;return}if(Math.hypot(e.clientX-px,e.clientY-py)<6)return;px=e.clientX;py=e.clientY;if(frecce){frecce=false;if(muta)smetti();H.classList.remove('pad');segna()}},true);
const qui=()=>history.replaceState(null,'','#'+qualeV());
addEventListener('popstate',()=>{guardia=0;if(torna){torna=0;qui();return veglia()}indietro();qui();if(frecce)scegli();veglia()});
/* un ridisegno può togliere il fuoco o l'evidenza: tornano da soli */
setInterval(()=>{if(frecce&&(document.activeElement==document.body||!$('.scelto')))scegli()},400)}
addEventListener('resize',misura);document.fonts.ready.then(misura);
/* lingua: traduce i testi fissi e ridisegna quelli che cambiano, senza perdere la scelta fatta */
const nodi=[];(function giro(n){for(const x of n.childNodes)if(x.nodeType==3){const t=x.data.trim();if(FISSI[t])nodi.push([x,x.data,x.data.replace(t,FISSI[t])])}else if(!/SCRIPT|STYLE/.test(x.tagName)){const t=x.getAttribute?.('aria-label');if(FISSI[t])nodi.push([x,t,FISSI[t]]);giro(x)}})(document.body);
function lingua(){H.lang=EN?'en':'it';for(const[x,a,b]of nodi)x.nodeType==3?x.data=EN?b:a:x.setAttribute('aria-label',EN?b:a);$$('[data-l]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.l==(EN?'en':'it')))}
$$('[data-l]').forEach(b=>b.onclick=()=>{if(EN==(b.dataset.l=='en'))return;EN=!EN;try{localStorage.lingua=EN?'en':'it'}catch{}lingua();if(ultimo)ordina(ultimo);stato();spazio();versioni();file();formS();scarica();piedeV();veglia()});
lingua();stato();spazio();versioni();vai(viste.includes(location.hash.slice(1))?location.hash.slice(1):'stato');if(TV){scegli();veglia()}carica();
