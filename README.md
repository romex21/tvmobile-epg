# Ghid sport – TV Mobile Romania

Programul TV al canalelor de sport, actualizat automat de 2 ori pe zi (05:17 și 17:17, ora României iarna) și publicat la:

https://romex21.github.io/tvmobile-epg/sport.json

Aplicația TV Mobile Romania descarcă fișierul, îl păstrează local și arată programul în categoria Sport.

**Canale:** Digi Sport 1–4, Prima Sport 1–4, Eurosport 1–2, Pro Arena
**Surse:** programetv.ro (principală) și epgshare01.online (rezervă), descărcate cu [iptv-org/epg](https://github.com/iptv-org/epg)

## Fișiere

| Fișier | Ce face |
|---|---|
| `sport.channels.xml` | canalele și sursele lor, în formatul iptv-org/epg |
| `sport_channels.json` | numele afișate în aplicație, grupele și ordinea surselor |
| `scripts/build_sport_json.py` | transformă ghidul XMLTV în `sport.json` (72 de ore, doar emisiunile neterminate) |
| `.github/workflows/sport-epg.yml` | rularea automată și publicarea pe GitHub Pages |

## Întreținere

- **Rulare manuală:** Actions → Ghid sport → Run workflow.
- **Dacă o sursă pică**, scriptul păstrează ultimele emisiuni publicate pentru canalele fără date noi.
- **GitHub trimite email** când o rulare eșuează.
- **Repo-ul se ține singur activ:** GitHub oprește joburile programate după 60 de zile fără activitate,
  așa că jobul `keepalive` face un commit mic în `.keepalive` când ultimul commit e mai vechi de 50 de zile.
  Dacă totuși s-a oprit, intră în Actions → Ghid sport → Enable workflow.
