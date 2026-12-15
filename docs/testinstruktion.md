# amproam – instruktion för testare

*Avsnitt märkta **[ej testat]** är inte provade än och behöver kompletteras.*

## Vad är amproam?

amproam är ett trådlöst nät för AMPRNets användare, uppbyggt på samma sätt som eduroam. Du loggar
inte in med lösenord utan med ett **personligt certifikat** som du installerar en gång på varje enhet.
Därefter ansluter enheten automatiskt när du är i närheten av en amproam-accesspunkt.

Just nu är amproam ett **testnät**. Längre fram är tanken att:

- du loggar in med ditt amprid-konto i en webbportal eller i appen geteduroam och får ditt
  certifikat automatiskt, i stället för att få filer av oss,
- samma certifikat även fungerar på nätet **eduroam**, på våra platser och hos andra organisationer
  som är med i eduroam.

## Var finns amproam?

amproam sänds från accesspunkter på noder och trygghetspunkter. Fråga din förening eller
nodansvarig var närmaste accesspunkt finns. En Raspberry Pi med inbyggd WiFi sänder på 2,4 GHz
med ganska låg effekt, så var i samma rum eller nära.

## Det här får du av oss

1. **Ditt certifikat**: en fil `<användarnamn>.p12`, t.ex. `sa0bxi@ab.amprid.se.p12`. Den innehåller din personliga nyckel och är skyddad
   med ett lösenord. Du får ett eget certifikat för **varje enhet** (telefon, laptop osv.), så att
   en enhet som kommer bort kan spärras utan att de andra påverkas. Använd varje fil bara på den
   enhet den är gjord för.
2. **Lösenordet** till `.p12`-filen. Det skickas separat från filen, aldrig i samma meddelande.
3. **CA-certifikatet** som bevisar att det är vår server du pratar med:
   `ca.crt` (för Android och Windows) och `ca.pem` (för Linux).
4. För **iPhone, iPad och Mac**: en färdig profil `amproam-<användarnamn>.mobileconfig` i stället för
   filerna ovan. Den innehåller ditt certifikat, CA-certifikatet och inställningarna för nätet.
5. För **Windows** dessutom `amproam.xml` med inställningarna för nätet, och CA-certifikatets
   fingeravtryck så att du kan kontrollera det när du installerar det.

Uppgifter du behöver när du ställer in nätet:

| Fält | Värde |
|---|---|
| Nätverksnamn (SSID) | `amproam` |
| Säkerhet | WPA2-Enterprise (WPA & WPA2 Enterprise) |
| EAP-metod | **TLS** (inte PEAP, inte TTLS/"Tunneled TLS") |
| Identitet | ditt amprid-användarnamn, t.ex. `sa0bxi@ab.amprid.se` |
| Domän (servernamn) | `amproam.amprnet.se` |
| CA-certifikat | amproamCA (filen ovan) |
| Användarcertifikat | din `.p12`-fil |

## Android (testat)

Menynamnen skiljer sig lite mellan märken.

1. Kopiera `ca.crt` och `<användarnamn>.p12` till mobilen, enklast till mappen **Download**
   (USB-kabel, välj "Filöverföring" på mobilen).
2. **Inställningar → Säkerhet → Fler säkerhetsinställningar → Kryptering och inloggningsuppgifter →
   Installera ett certifikat → Wi-Fi-certifikat**. Välj `ca.crt`, ge den namnet `amproam-ca`.
3. Samma väg igen: välj `<användarnamn>.p12`, skriv lösenordet, ge den namnet `amproam-personligt`.
4. **Inställningar → Wi-Fi → amproam**:
   - EAP-metod: **TLS**
   - CA-certifikat: **amproam-ca**
   - Onlinecertifikatstatus: **Verifiera inte**
   - Domän: `amproam.amprnet.se`
   - Användarcertifikat: **amproam-personligt**
   - Identitet: ditt amprid-användarnamn, t.ex. `sa0bxi@ab.amprid.se`
5. Anslut. Du ska få en adress som börjar på `192.168.77.` och kunna surfa.
6. Ta bort filerna från Download. Certifikaten ligger kvar i mobilens certifikatlager.

## Ubuntu / Linux med NetworkManager (testat)

**Enklast är terminalen.** Lägg filerna i en egen mapp, t.ex. `~/amproam-cert/` (inte i samma mapp
som playbooken), och kör (lösenordet skrivs dolt vid prompten och hamnar inte i historiken):

```
read -rsp 'Lösenord till .p12: ' P; echo
nmcli connection add type wifi con-name amproam ssid amproam \
  wifi-sec.key-mgmt wpa-eap 802-1x.eap tls \
  802-1x.identity <användarnamn> \
  802-1x.domain-suffix-match amproam.amprnet.se \
  802-1x.ca-cert $HOME/amproam-cert/ca.pem \
  802-1x.client-cert $HOME/amproam-cert/<användarnamn>.p12 \
  802-1x.private-key $HOME/amproam-cert/<användarnamn>.p12 \
  802-1x.private-key-password "$P"; unset P
nmcli connection up amproam
```

Låt filerna ligga kvar i mappen, NetworkManager läser dem vid varje anslutning. Flyttas eller
tas mappen bort frågar datorn efter lösenordet om och om igen utan att ansluta.

**Med Inställningar (GNOME)** fungerar det också, med några fallgropar:

- Autentisering ska vara **TLS**, inte "Tunneled TLS".
- Fönstret för *User certificate* visar inte `.p12`-filer. Välj i stället `.p12`-filen under
  **Private key**. Att *User certificate* sedan står som "(None)" gör inget, certifikatet hämtas ur
  samma fil.
- Det finns inget fält för domän i den här dialogen. Lägg till domänkontrollen efteråt:
  `nmcli connection modify amproam 802-1x.domain-suffix-match amproam.amprnet.se`

## iPhone, iPad och Mac [ej testat]

Du använder profilen `amproam-<användarnamn>.mobileconfig`. Lösenordet till certifikatet finns inte i
profilen, enheten frågar efter det under installationen.

**iPhone och iPad**

1. Öppna profilen på enheten (t.ex. från Filer eller ett mejl). Den måste installeras inom
   8 minuter, annars raderas den.
2. Öppna **Inställningar** och tryck på raden om den hämtade profilen (*Profile Downloaded*) under
   ditt namn högst upp.
3. Tryck **Installera** (*Install*) uppe till höger, ange enhetens kod och sedan lösenordet till
   certifikatet.

**Mac**

1. Dubbelklicka på profilen.
2. **Systeminställningar → Allmänt → Enhetshantering** (*System Settings → General → Device
   Management*). Dubbelklicka på profilen under *Hämtade* (*Downloaded*).
3. Klicka **Installera** (*Install*), ange lösenordet till Macen och sedan lösenordet till
   certifikatet.

Slå **inte** på amproam-certifikatet under *Certifikatförtroende* (*Certificate Trust Settings*) på
iPhone eller ändra dess förtroende i Nyckelhanterare på Mac. Det behövs inte för amproam, och då
skulle enheten lita på det även för webbplatser.

## Windows [ej testat]

1. Dubbelklicka på `<användarnamn>.p12`, välj **Current User**, skriv lösenordet och välj
   **Automatically select the certificate store based on the type of certificate**.
2. Dubbelklicka på `ca.crt` → **Install Certificate** → **Current User** → **Place all certificates
   in the following store** → **Trusted Root Certification Authorities**. Kontrollera att
   fingeravtrycket (*Thumbprint*) i Windows varning är det du fick av oss innan du klickar **Yes**.
   Windows kräver att CA-certifikatet ligger där för att kunna kontrollera servern.
3. Öppna en kommandoprompt i mappen med `amproam.xml` och kör
   `netsh wlan add profile filename="amproam.xml" user=current`
4. Välj **amproam** i WiFi-listan.

## Om något inte fungerar

Vanliga orsaker:

- EAP-metoden är PEAP eller "Tunneled TLS" i stället för **TLS**.
- Fel identitet eller domän (stavfel, fel domän efter @).
- Fel datum/tid på enheten (certifikat kontrolleras mot klockan).
- För långt från accesspunkten.

Skicka i så fall till oss:

- vilken enhet och vilket system (t.ex. "Pixel 7, Android 15"),
- ungefär vilken tid du försökte och var,
- vad som hände (felmeddelande, gärna skärmbild utan lösenord).

Vi kan se i loggen om din inloggning nådde servern och varför den eventuellt nekades.

## Integritet och säkerhet

- Varje inloggning loggas: tid, certifikatets namn och serienummer, enhetens MAC-adress och vilken
  accesspunkt som användes. Loggarna sparas i högst sju månader och raderas sedan
  (Skolfederationen rekommenderar minst sex månader för eduroam). Vi tittar inte på vad du gör på nätet.
- `.p12`-filen är din personliga inloggning. Dela den inte, och radera kopior du inte behöver.
- Om en enhet med ditt certifikat kommer bort: meddela oss direkt. Då spärras certifikatet och
  ingen annan kan använda det.
- Enheterna på amproam kan inte nå varandra, bara internet.

---

## För administratörer

*Den här delen är för den som delar ut certifikat.*

- CA:n (amproamCA) finns på båda RADIUS-servrarna i `/root/amproam-ca` (bara root). Den skapades
  en gång med `files/amproam-ca.sh` och behövs där för spärrlistan (se `radius.yml`). Den gamla
  test-CA:n ligger kvar i `/root/amproam-test-ca` tills den tas bort.
- Ett certifikat **per enhet**. Nytt certifikat: `sudo bash amproam-user-cert.sh <användarnamn> <enhet>`,
  sedan `sudo python3 amproam-profiles.py <användarnamn> <enhet>` (båda skripten finns i `files/` i
  repot). `<enhet>` är ett kort namn med små bokstäver, siffror och `-`, t.ex. `telefon`, `laptop`,
  `ipad`, `laptop-2`. Identiteten (CN) är samma på alla användarens enheter; enhetens namn står i
  OU-fältet och varje certifikat har eget serienummer. Filerna hamnar i
  `/root/amproam-ca/users/<användarnamn>/<enhet>/`:
  `<användarnamn>.p12`, `p12-password`, `<användarnamn>.pem`, `ca.crt`, `ca.pem`, `amproam-<användarnamn>.mobileconfig`
  och `amproam.xml`. Det andra skriptet skriver ut CA-certifikatets fingeravtryck för Windows.
  Certifikatet gäller ett år.
- Utfärda alltid på **samma** RADIUS-server: serienumret (`ca.srl`) delas inte mellan servrarna.
- Lämna ut filerna på ett säkert sätt, och lösenordet (`p12-password`) **separat**.
- Spärra ett certifikat på **båda** RADIUS-servrarna:
  `sudo amproam-crl revoke <användarnamn>/<enhet> keyCompromise` på servern där det utfärdades; skriptet skriver
  då ut kommandot med serienumret för den andra servern. Orsaker: `unspecified`, `keyCompromise`,
  `affiliationChanged`, `superseded`, `cessationOfOperation`. `sudo amproam-crl status` visar
  spärrlistan. Bara den enhetens certifikat spärras; användarens andra enheter fungerar som förut.
  Äldre certifikat utan enhet (`users/<användarnamn>/`) spärras med `revoke <användarnamn>`.
- Spärrlistan förnyas automatiskt varje dag (systemd-timern `amproam-crl.timer`). Om den skulle
  gå ut fungerar **inga** inloggningar. Nästa förnyelsedatum (Unix-tid) står i
  `/var/lib/amproam/crl-next-update`. Serverns certifikat gäller två år; dess slutdatum står i
  `/var/lib/amproam/server-cert-not-after`. Båda övervakas av Zabbix (mallen amproam RADIUS CRL).
- Inloggningarna syns på RADIUS-servrarna i `/var/log/amproam/auth.log` (tider i UTC), t.ex.
  `sudo grep '<användarnamn>' /var/log/amproam/auth.log | tail`.
- Identiteten är användarens fullständiga amprid-användarnamn, t.ex. `sa0bxi@ab.amprid.se`.
