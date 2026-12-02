# Instruktioner per AP-modell

En Raspberry Pi räcker för en nod med få användare (`ap.yml`). På trygghetspunkter där många
kan dyka upp behövs ofta dedikerade accesspunkter. Här samlar vi instruktioner för hur olika
AP-modeller konfigureras mot amproams RADIUS-servrar.

## Det en accesspunkt behöver

- **Säkerhet:** WPA2-Enterprise (802.1X), AES/CCMP. Inloggningen sker med EAP-TLS, men det
  hanterar RADIUS-servern; accesspunkten skickar bara vidare.
- **RADIUS-servrar:** alla servrar i ordning (första = primär), UDP 1812, med en egen
  hemlighet per accesspunkt. Accesspunktens adress måste läggas in på RADIUS-servrarna
  (`ap.yml` gör det för Pier; för andra modeller läggs en klientfil in i
  `/etc/freeradius/3.0/clients.d/` och brandväggen öppnas för adressen).
- **NAS-Identifier:** ett namn för accesspunkten (syns i inloggningsloggen).
- **Klientisolering:** på, så att enheterna inte når varandra.
- **SSID:** `amproam` (inte `eduroam` innan anslutningen till eduroam är klar).
- **Valfritt:** RADIUS accounting (för tidskvoter), dynamiska VLAN (om olika användargrupper
  ska ut på olika vägar).

## Mall för en ny modell

Skapa en fil `<tillverkare>-<modell>.md` med:

1. Modell och firmwareversion som instruktionen är provad med.
2. Steg för steg: SSID, säkerhet, RADIUS-servrar, NAS-Identifier, klientisolering, ev. VLAN.
3. Hur man ser att det fungerar (accesspunktens logg och raden i `auth.log` på RADIUS-servern).
4. Kända egenheter.
