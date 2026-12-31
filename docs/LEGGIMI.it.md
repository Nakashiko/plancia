# Plancia

La plancia di comando della tua PS5: una pagina sola per vedere cosa c'è sulla console, liberare spazio, gestire i file, installare homebrew e capire i blocchi. È un payload per PS5 che già avviano homebrew. Si usa dalla TV con il controller, oppure da telefono o computer sulla stessa rete.

Se Plancia ti è utile, una stella aiuta altri a trovarla. Plancia è gratuita e resta gratuita; se vuoi sostenerla, puoi [donare con PayPal](https://paypal.me/nakashiko).

## Cosa fa

- **Home**: gli ultimi giochi e app che hai aperto, con le loro immagini a tutto schermo, cosa è in funzione e cosa richiede attenzione. Sulla TV un codice QR apre Plancia sul telefono.
- **Spazio**: ogni gioco e app con il peso vero, compresi aggiornamenti, contenuti aggiuntivi e lo spazio che la PS5 gli tiene da parte. Vedi cosa è fermo da mesi, scegli più titoli per sapere quanto libererebbero e li rimuovi uno alla volta, ognuno dopo averlo confermato.
- **File**: copia, sposta, rinomina ed elimina su memoria interna e dischi. Cerchi per nome in tutte le sottocartelle, ordini per tipo e guardi immagini e testi senza scaricarli. Da telefono e computer puoi anche inviare e ricevere file, con ripresa se la rete cade.
- **Scarica**: un elenco solo con le app del catalogo pubblico di [ProsperoStore](https://prosperostore.net) e i programmi di Payload Manager. Puoi anche incollare il link di un progetto GitHub o di un file.
- **Versioni**: un elenco solo per giochi, app homebrew e programmi, da qualunque parte arrivino, con la versione che hai davvero. Per le app homebrew apri una volta Scarica e Plancia le confronta con il catalogo della comunità. Se un programma è un installatore non ancora avviato, lo dice.
- **Diagnosi**: gli errori recenti della console, spiegati. Mostra quali giochi si sono chiusi da soli e quando, in tutto il registro, e prepara un rapporto per chiedere aiuto: i giochi sono numerati, a meno che tu scelga di scriverne il nome, e account, indirizzi di rete e orari restano fuori.

Sul telefono le sezioni stanno in basso, come in un'app. La campanella apre Versioni e Diagnosi; nell'ingranaggio ci sono lingua, tema chiaro, stella e donazioni.

## Installazione

Provata su **una sola console, con firmware 14.42**. Con altri firmware potrebbe funzionare, ma nessuno l'ha ancora provata.

**Con Payload Manager:** *Settings → Manage Sources → Add Source*, poi incolla:

```
https://raw.githubusercontent.com/Nakashiko/plancia/main/payloads.json
```

**A mano:** scarica il file `.elf` da [Releases](https://github.com/Nakashiko/plancia/releases) e mandalo al tuo ELF loader, o caricalo in Payload Manager.

All'avvio si apre sulla TV. Dagli altri dispositivi vai su `http://<indirizzo della PS5>:9190`. Per installare le app del catalogo, e per rimuovere i giochi, deve essere in funzione [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus).

## Da sapere prima di usarla

- **Può cancellare.** Rimuovere un gioco o un file è definitivo. Plancia chiede conferma e, da un altro dispositivo, anche un codice mostrato sulla TV.
- **Il codice protegge Plancia, non la console.** Payload Manager, server FTP ed ELF loader sulla stessa rete non hanno password: usali solo su una rete fidata.
- **Aggiunge un'icona** in Contenuti multimediali al primo avvio. Se la elimini, non torna da sola.
- **Non parte da sola** all'accensione.
- **Non tocca** file di sistema, licenze, account o il contenuto dei salvataggi.
- **Non è un negozio di giochi.** Non elenca né installa giochi commerciali e non installa file PKG.
- Le app del catalogo sono fatte da altri. Plancia controlla la firma del catalogo e l'impronta di ogni file: prova che il file è quello elencato, non che sia sicuro.

Su Internet va per quello che chiedi da Scarica. Una sola cosa succede da sé: quando apri Plancia, al massimo una volta al giorno, chiede a GitHub se ne è uscita una nuova. Lo spegni da Home, alla voce Console. I siti vedono il tuo indirizzo IP, come con qualsiasi browser. Non c'è telemetria: di te, della console e dei giochi non parte niente.

Il confronto con l'ultima versione ufficiale dei giochi è **spento** nel file pubblicato: serve un piccolo server proprio, vedi [`servizio/`](../servizio).
