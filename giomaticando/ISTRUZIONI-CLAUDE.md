# Le lezioni di Francesca: istruzioni per Claude sul server

Sei Claude e lavori sul server del proprietario del progetto. Questo documento ti dice cos'è il sito, come metterlo online, come verificarlo e come modificarlo in seguito. Leggilo tutto prima di toccare qualcosa. Rispondi al proprietario in italiano.

## 1. Il compito in breve

1. Guarda com'è fatto il server, senza cambiare nulla (sezione 4).
2. Chiedi al proprietario ciò che non puoi scoprire da solo (sezione 3).
3. Pubblica `index.html` come sito statico in HTTPS (sezioni 5 e 6).
4. Verifica, soprattutto che i video partano dentro la pagina (sezione 7).
5. Riferisci cosa hai fatto, cosa hai verificato e cosa no.

Il sito è un solo file statico. **Non servono** database, Node, PHP, Docker o un framework: non aggiungerli.

## 2. Cos'è il sito

Un portale per esplorare le videolezioni di matematica e fisica di Francesca Alloatti, insegnante. È un **regalo a sorpresa**: finché il proprietario non dà il via, il sito non va annunciato, indicizzato o segnalato a nessuno, e nessuno va contattato, nemmeno Francesca.

| Cosa | Quantità |
|---|---|
| Video, ospitati su YouTube | 116 |
| Mondi (palmo e cinque dita della mano) | 6 |
| Argomenti | 22 |
| Mappe concettuali, PDF su giomaticando.com | 24 |
| Animazioni interattive, su giomaticando.com | 5 |

Fonti:

- Canale: <https://www.youtube.com/@FrancescaAlloatti>, ID `UCvoEm6xNsDFqvtrsvxfLW0A`
- Sito didattico di Francesca: <https://www.giomaticando.com/>. È attivo e lei lo aggiorna spesso. Il nostro sito lo **affianca**, non lo sostituisce.

### Come funziona la pagina

- **Mano di parole** in apertura. Con il mouse, una parola apre una lezione; su schermi piccoli o touch, un dito porta al suo mondo.
- **Indice** sempre visibile a lato; sul telefono è una barra in alto con i sei mondi.
- **Ordine didattico / Ordine delle playlist**: un interruttore. Il primo segue la pagina "Videolezioni" di Giomaticando, il secondo le playlist di YouTube.
- **Ricerca** tra lezioni, mappe e animazioni.
- **Lettore** in una finestra, da `youtube-nocookie.com`, con lezione precedente e successiva.
- **Lezioni viste** e ordine scelto restano nel `localStorage` del browser (chiavi `viste` e `ordine`). Nulla viene inviato al server.

## 3. Cosa chiedere al proprietario

Chiedi in un solo messaggio, e solo ciò che non riesci a ricavare dal server:

1. **Quale dominio o sottodominio** usare, e se il DNS punta già qui.
2. **Chi può vederlo adesso**: solo chi ha il link, oppure protetto da password fino alla sorpresa.
3. **Quando va svelato**, per togliere il blocco ai motori di ricerca.

Non inventare un dominio e non riusarne uno già occupato da un altro sito.

## 4. Prima ricognizione, in sola lettura

```bash
cat /etc/os-release
sudo ss -tlnp | grep -E ':(80|443)\b'
command -v nginx caddy apache2 httpd docker
ls /etc/nginx/sites-enabled /etc/nginx/conf.d /etc/caddy /etc/apache2/sites-enabled 2>/dev/null
df -h /
```

Usa il server web che c'è già. Se le porte 80 e 443 sono di un container o di un pannello (Plesk, cPanel, Traefik, Nginx Proxy Manager), pubblica **attraverso quello**. Se non c'è nessun server web, proponi Caddy, perché gestisce HTTPS da solo, e installalo solo dopo il sì del proprietario.

Regole di prudenza:

- Non modificare né riavviare gli altri siti: aggiungi un file di configurazione nuovo.
- Prima di cambiare un file esistente, fanne una copia con la data nel nome.
- Prova la configurazione prima di caricarla, e usa `reload`, non `restart`.
- Non cambiare firewall, DNS, utenti o SSH senza un sì esplicito.
- Se qualcosa non torna, fermati e chiedi.

## 5. Prendere i file

I file sono nella cartella `giomaticando` del repository `bagnasconicolo/nav`, branch `claude/loving-cori-k1ecl7`. Il resto del repository è un altro progetto, con circa 150 MB di mappe: non scaricarlo. Questi comandi prendono solo la cartella giusta:

```bash
git clone --filter=blob:none --no-checkout --depth 1 \
  --branch claude/loving-cori-k1ecl7 \
  https://github.com/bagnasconicolo/nav.git lezioni-sorgenti
cd lezioni-sorgenti
git sparse-checkout set --no-cone /giomaticando/
git checkout
ls giomaticando
```

Se il branch non esiste più, chiedi al proprietario dove sono stati spostati i file, oppure usa quelli che ti ha dato direttamente.

```
giomaticando/
├── index.html              il sito completo, pronto da pubblicare (circa 1,2 MB)
├── ISTRUZIONI-CLAUDE.md    questo documento
└── sorgenti/
    ├── costruisci.py       genera index.html (solo Python 3, nessuna libreria)
    ├── modello.html        struttura, stile e codice
    ├── dati.json           video, argomenti, ordini, mappe, animazioni
    ├── mano.json           forma e parole della mano
    └── img/                copertine e miniature in WebP
```

**Va pubblicato solo `index.html`.** Sorgenti, istruzioni e `.git` non devono essere raggiungibili dal web.

## 6. Pubblicare

Negli esempi il dominio è `lezioni.example.it` e la cartella `/var/www/lezioni`: sostituiscili.

```bash
sudo mkdir -p /var/www/lezioni
sudo install -m 644 giomaticando/index.html /var/www/lezioni/index.html
```

### Caddy

```caddy
lezioni.example.it {
	root * /var/www/lezioni
	encode zstd gzip
	file_server
	header {
		X-Robots-Tag "noindex, nofollow"
		Cache-Control "no-cache"
		X-Content-Type-Options "nosniff"
		Referrer-Policy "strict-origin-when-cross-origin"
		Content-Security-Policy "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'unsafe-inline'; frame-src https://www.youtube-nocookie.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
	}
}
```

```bash
sudo caddy validate --config /etc/caddy/Caddyfile && sudo systemctl reload caddy
```

### Nginx

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name lezioni.example.it;
    root /var/www/lezioni;
    index index.html;

    gzip on;
    gzip_types text/html;

    add_header X-Robots-Tag "noindex, nofollow" always;
    add_header Cache-Control "no-cache" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'unsafe-inline'; frame-src https://www.youtube-nocookie.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" always;

    location / { try_files $uri $uri/ =404; }
}
```

`text/html` è già compresso di default: se Nginx avvisa di un tipo duplicato, togli la riga `gzip_types`.

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d lezioni.example.it --redirect
```

Se Certbot non è installato, chiedi prima di installarlo. Il DNS deve già puntare al server, altrimenti il certificato non viene emesso.

### Attenzione a `Referrer-Policy`

YouTube vuole sapere da quale sito parte il video. Con `no-referrer` o `same-origin` il lettore mostra un **errore 153**. Lascia `strict-origin-when-cross-origin`, e controlla che un proxy o una configurazione globale non lo sovrascrivano.

### Se serve una password fino alla sorpresa

Usa l'autenticazione del server web (`basic_auth` in Caddy, `auth_basic` in Nginx). La password la sceglie il proprietario: non scriverla in chiaro nei file, nei log o nel repository.

## 7. Verifiche

```bash
curl -sSI https://lezioni.example.it/ | grep -iE '^HTTP|content-type|referrer|robots|security'
curl -sSI http://lezioni.example.it/ | grep -iE '^HTTP|location'
curl -sS https://lezioni.example.it/ | sha256sum; sha256sum giomaticando/index.html
curl -sS -o /dev/null -w '%{http_code}\n' https://lezioni.example.it/sorgenti/dati.json
curl -sS -o /dev/null -w '%{http_code}\n' https://lezioni.example.it/.git/config
```

Risultati attesi: 200 in HTTPS, reindirizzamento da HTTP, le due impronte uguali, 404 sugli ultimi due.

Poi in un browser vero. Se non ne hai uno, chiedi al proprietario di fare questa prova:

- [ ] **Un video parte dentro la pagina, con audio.** È la prova più importante: finora è stato verificato solo che il lettore si carica, mai la riproduzione.
- [ ] "Lezione successiva" cambia video e "Chiudi" ferma l'audio.
- [ ] Una parola della mano apre una lezione; sul telefono un dito porta al suo mondo.
- [ ] L'interruttore cambia l'ordine e la scelta resta dopo aver ricaricato.
- [ ] La ricerca di `ruffini` trova l'animazione e quella di `mediana` due lezioni.
- [ ] Una mappa e un'animazione si aprono in una nuova scheda.
- [ ] A 390 pixel di larghezza la pagina non scorre in orizzontale.
- [ ] La console non mostra errori della nostra pagina. Quelli interni al lettore di YouTube si possono ignorare.

Non dire che una prova è riuscita se non l'hai fatta: scrivi quali mancano.

## 8. Il giorno della sorpresa

Solo quando il proprietario lo dice:

1. Togli `X-Robots-Tag` e l'eventuale password.
2. Prova la configurazione e ricaricala.
3. Ripeti le verifiche della sezione 7.

## 9. Modificare i contenuti

Non modificare mai `index.html` a mano: viene riscritto. Cambia i file in `sorgenti/`, poi:

```bash
python3 giomaticando/sorgenti/costruisci.py
```

Se trova un errore, lo script lo elenca e **non** tocca `index.html`. Se va bene stampa, per esempio: `116 video, 22 argomenti, 29 mappe e animazioni`.

### Aggiungere un video

1. L'ID è la parte dopo `v=` nell'indirizzo, 11 caratteri.
2. Copertina, larga 400 pixel, senza le bande nere:
   ```bash
   curl -o /tmp/c.jpg https://i.ytimg.com/vi/ID/hqdefault.jpg
   cwebp -q 72 -resize 400 0 /tmp/c.jpg -o giomaticando/sorgenti/img/video/ID.webp
   ```
   Le bande si tolgono con l'opzione `-crop x y larghezza altezza` di `cwebp`. Se l'ID comincia con un trattino, scrivi il percorso completo del file.
3. In `dati.json`, sotto `video`:
   ```json
   "ID": { "titolo": "Titolo leggibile", "durata": "12:34" }
   ```
4. Aggiungi l'ID all'argomento giusto, in `didattico` e in `playlist`. Se il video non è in nessuna playlist di YouTube, mettilo solo in `didattico`.
5. Aggiorna i numeri nella frase di apertura di `modello.html` ("116 video, 24 mappe e 5 animazioni").
6. Costruisci, pubblica, verifica.

### Aggiungere un argomento, una mappa o un'animazione

Un argomento sta dentro `mondi` → `argomenti`:

```json
{
  "id": "parabola",
  "nome": "La parabola",
  "didattico": ["ID1", "ID2"],
  "playlist": ["ID2", "ID1"],
  "mappe": [{ "nome": "La parabola", "url": "https://…pdf", "miniatura": "img/risorse/mappe-la-parabola.webp" }],
  "animazioni": []
}
```

`id` è unico, minuscolo e senza spazi. Mappe e animazioni si **collegano** al sito di Francesca, non si copiano: così restano aggiornate. Copia solo la miniatura.

### Cambiare le parole della mano

In `mano.json`, il campo `w` contiene coppie `["parola", "ID"]`. L'ID deve stare in un argomento dello stesso mondo. Gli altri campi sono la geometria (posizione, angolo, lunghezza, larghezza, corpo dei caratteri): cambiali solo se richiesto, e guarda il risultato.

### Come decidere l'ordine

- **`didattico`**: comanda l'ordine della pagina <https://www.giomaticando.com/?page_id=117>. Non correggerlo di tua iniziativa. Se un video lì manca, mettilo dove è più naturale e dillo al proprietario.
- **`playlist`**: è l'ordine delle playlist su YouTube, anche quando sembra strano.

### Pubblicare un aggiornamento

```bash
sudo cp /var/www/lezioni/index.html /var/backups/lezioni-$(date +%F-%H%M).html
sudo install -m 644 giomaticando/index.html /var/www/lezioni/index.html
```

Per tornare indietro, ricopia l'ultima copia di sicurezza nella cartella del sito.

## 10. Nuovi video sul canale

Il sito **non** si aggiorna da solo. YouTube offre un elenco pubblico degli ultimi video, senza chiavi:

```
https://www.youtube.com/feeds/videos.xml?channel_id=UCvoEm6xNsDFqvtrsvxfLW0A
```

Se il proprietario lo vuole, prepara un controllo settimanale che confronti quell'elenco con gli ID in `dati.json` e **segnali** i video nuovi. Non farli pubblicare in automatico: argomento, posizione e copertina vanno scelti da una persona. Non attivare controlli periodici senza averlo chiesto.

## 11. Identità visiva da rispettare

Il proprietario ha già scartato tre versioni: una troppo fredda e generica, una da "girare" come un tavolo, troppo complicata, e una con texture di legno e sei colori che stonavano. Non tornare lì.

| Ruolo | Colore |
|---|---|
| Rosso, colore del marchio | `#c5303c` |
| Prugna, testi e fondo pagina | `#43182f` |
| Pesca, bordi ed evidenziazioni | `#ffd8c6` |
| Velo, sfondo | `#fff3ed` |
| Bianco, schede | `#ffffff` |
| Prugna tenue, testi secondari | `#80566a` |

- **Una sola famiglia di colori.** Niente colori diversi per ogni mondo, texture, ombre pesanti o sfumature.
- **Gochi Hand** solo per titolo, mano e nomi dei mondi. **Nunito** per tutto il resto.
- **La mano** è il simbolo: viene da quella di parole che apre i video di Francesca.
- Il nome è **"Le lezioni di Francesca"**. "Giomaticando" è il nome del suo sito, che ha già un logo: qui compare solo come fonte.
- La pagina resta semplice da scorrere, con un elenco ordinato.
- Testi in italiano, brevi e concreti, senza slogan.
- Contrasto leggibile, tutto usabile da tastiera, comandi alti almeno 44 pixel.

## 12. Diritti e riservatezza

- Mappe e animazioni sono di Francesca Alloatti, con licenza **CC BY-NC-SA** indicata sul suo sito: servono attribuzione, uso non commerciale e stessa licenza. Lascia l'attribuzione in fondo alla pagina e non aggiungere pubblicità.
- Non scaricare né ripubblicare i video: si guardano da YouTube.
- Non inserire indirizzi email, telefoni, nome della scuola o altri dati personali.
- Non collegare né copiare le pagine delle classi o i loro file di Google Drive: sono per gli studenti.
- Niente statistiche o tracciamento senza una richiesta esplicita.
- I caratteri arrivano da Google Fonts, quindi il browser di chi visita contatta Google. Un miglioramento consigliato è ospitarli sul server: scarica i WOFF2 di Gochi Hand e Nunito (licenza OFL), sostituisci il collegamento in `modello.html` con regole `@font-face`, togli i due domini Google dalla `Content-Security-Policy` e aggiungi `font-src 'self'`. Proponilo prima di farlo.

## 13. Limiti noti

- "Gli istogrammi" (`uWeNps4Dc1Q`), collegato da Giomaticando, sembra privato o rimosso: è escluso.
- La playlist "Safe internet" è esclusa perché non è di matematica.
- Il canale dichiara 140 video: quelli che non sono in nessuna playlist, circa venti, non sono nel sito.
- Mappe e animazioni dipendono dagli indirizzi di giomaticando.com. Se li controlli, fai **una richiesta alla volta con almeno due secondi di pausa**: il sito limita le richieste (errore 429).
- Sul sito di Francesca, la mappa "Scomposizione di un polinomio di I e II grado" apre il PDF sbagliato. Qui il collegamento è già quello giusto.

## 14. Problemi frequenti

| Sintomo | Causa probabile | Cosa fare |
|---|---|---|
| Il lettore mostra "Errore 153" | manca il referrer | controlla `Referrer-Policy` e apri il sito in HTTPS, non come file |
| Il riquadro del video è vuoto | `frame-src` nella CSP | deve contenere `https://www.youtube-nocookie.com` |
| Caratteri sbagliati | CSP o Google Fonts bloccato | controlla `style-src` e `font-src` |
| Pagina senza mano ed elenco | script bloccato | controlla `script-src 'unsafe-inline'` |
| Si vede la versione vecchia | cache del browser o di una CDN | ricarica forzando, poi svuota la cache della CDN |
| `costruisci.py` dà errori | dati incoerenti | correggi ciò che elenca: `index.html` è rimasto intatto |

## 15. Resoconto finale

Quando hai finito, scrivi al proprietario, in poche righe:

- l'indirizzo del sito e chi può vederlo ora;
- quali file hai creato o cambiato sul server, e dove sono le copie di sicurezza;
- quali verifiche sono riuscite e quali restano da fare;
- come tornare indietro;
- che il blocco ai motori di ricerca è ancora attivo, e che lo toglierai al suo via.
