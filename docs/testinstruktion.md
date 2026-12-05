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

1. **Ditt certifikat**: en fil `<namn>.p12`. Den innehåller din personliga nyckel och är skyddad
   med ett lösenord.
2. **Lösenordet** till `.p12`-filen. Det skickas separat från filen, aldrig i samma meddelande.
3. **CA-certifikatet** som bevisar att det är vår server du pratar med:
   `ca.crt` (för Android och Windows) och `ca.pem` (för Linux).

Uppgifter du behöver när du ställer in nätet:

| Fält | Värde |
|---|---|
| Nätverksnamn (SSID) | `amproam` |
| Säkerhet | WPA2-Enterprise (WPA & WPA2 Enterprise) |
| EAP-metod | **TLS** (inte PEAP, inte TTLS/"Tunneled TLS") |
| Identitet | `<namn>@amproam.test` *(tillfälligt under testet)* |
| Domän (servernamn) | `amproam.amprnet.se` |
| CA-certifikat | amproam TEST CA (filen ovan) |
| Användarcertifikat | din `.p12`-fil |

## Android (testat)

Menynamnen skiljer sig lite mellan märken.

1. Kopiera `ca.crt` och `<namn>.p12` till mobilen, enklast till mappen **Download**
   (USB-kabel, välj "Filöverföring" på mobilen).
2. **Inställningar → Säkerhet → Fler säkerhetsinställningar → Kryptering och inloggningsuppgifter →
   Installera ett certifikat → Wi-Fi-certifikat**. Välj `ca.crt`, ge den namnet `amproam-ca`.
3. Samma väg igen: välj `<namn>.p12`, skriv lösenordet, ge den namnet `amproam-<namn>`.
4. **Inställningar → Wi-Fi → amproam**:
   - EAP-metod: **TLS**
   - CA-certifikat: **amproam-ca**
   - Onlinecertifikatstatus: **Verifiera inte**
   - Domän: `amproam.amprnet.se`
   - Användarcertifikat: **amproam-<namn>**
   - Identitet: `<namn>@amproam.test`
5. Anslut. Du ska få en adress som börjar på `192.168.77.` och kunna surfa.
6. Ta bort filerna från Download. Certifikaten ligger kvar i mobilens certifikatlager.

## Ubuntu / Linux med NetworkManager (testat)

**Enklast är terminalen.** Lägg filerna i en egen mapp, t.ex. `~/amproam-cert/` (inte i samma mapp
som playbooken), och kör (lösenordet skrivs dolt vid prompten och hamnar inte i historiken):

```
read -rsp 'Lösenord till .p12: ' P; echo
nmcli connection add type wifi con-name amproam ssid amproam \
  wifi-sec.key-mgmt wpa-eap 802-1x.eap tls \
  802-1x.identity <namn>@amproam.test \
  802-1x.domain-suffix-match amproam.amprnet.se \
  802-1x.ca-cert $HOME/amproam-cert/ca.pem \
  802-1x.client-cert $HOME/amproam-cert/<namn>.p12 \
  802-1x.private-key $HOME/amproam-cert/<namn>.p12 \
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

Apple-enheter behöver en färdig **konfigurationsprofil** (`.mobileconfig`) för att ansluta med
certifikat. Vi tar fram en sådan. Installera inte CA-certifikatet för hand som "betrott rotcertifikat":
då litar enheten på det för alla webbplatser, inte bara för amproam.

## Windows [ej testat]

*Att komplettera.* Ungefärlig väg: dubbelklicka på `<namn>.p12` och importera till *Aktuell användare*,
lägg sedan till nätverket manuellt (WPA2-Enterprise, "Smartkort eller annat certifikat", verifiera
servern `amproam.amprnet.se` med amproam TEST CA). Samma varning som ovan: CA-certifikatet ska bara
användas för WiFi, inte läggas som allmänt betrott rotcertifikat.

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
  accesspunkt som användes. Loggarna sparas i ungefär sex månader, enligt Skolfederationens
  rekommendation för eduroam. Vi tittar inte på vad du gör på nätet.
- `.p12`-filen är din personliga inloggning. Dela den inte, och radera kopior du inte behöver.
- Om en enhet med ditt certifikat kommer bort: meddela oss. *(Spärr av enskilda certifikat är inte
  på plats i testet än.)*
- Enheterna på amproam kan inte nå varandra, bara internet.

---

## För administratörer

*Den här delen är för den som delar ut testcertifikat.*

- Testcertifikaten utfärdas av en test-CA vars privata nyckel bara finns på en maskin, läsbar
  för root. RADIUS-servrarna har bara CA-certifikatet och sitt servercertifikat (se `radius.yml`).
- Per testare skapas en `.p12`-fil (certifikat + nyckel, skyddad med ett slumpat lösenord) och
  CA-certifikatet som `ca.crt` och `ca.pem`. Certifikatet gäller ett år.
- Lämna ut `.p12` och CA-filerna på ett säkert sätt, och lösenordet **separat**.
- Inloggningarna syns på RADIUS-servrarna i `/var/log/amproam/auth.log` (tider i UTC), t.ex.
  `sudo grep '<namn>@' /var/log/amproam/auth.log | tail`.
- Identiteten `@amproam.test` byts mot den riktiga domänen när den riktiga CA:n och portalen kommer.
