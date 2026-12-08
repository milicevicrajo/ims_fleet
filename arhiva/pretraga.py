"""Pretraga delovodnika nezavisno od pisma i kvačica.

Kancelarko upise čuva ćirilicom, a korisnici kucaju latinicom, često bez kvačica. Zato predmet nosi polje
`pretraga`: broj, predmet, firme i OJ prevedeni u latinicu, malim slovima, bez kvačica (č/ć → c, š → s, ž → z,
đ → dj). Isto se radi sa upitom, pa „cacak”, „čačak” i „Чачак” nalaze isto."""

import re
import unicodedata

_CIRILICA = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e", "ж": "z", "з": "z", "и": "i",
    "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n", "њ": "nj", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "ћ": "c", "у": "u", "ф": "f", "х": "h", "ц": "c", "ч": "c", "џ": "dz", "ш": "s",
}
_POSEBNA = {"đ": "dj", "ð": "dj"}
_RAZMAK = re.compile(r"\s+")

MAX_DUZINA = 1200


def normalizuj(tekst) -> str:
    if tekst is None:
        return ""
    tekst = str(tekst).lower()
    tekst = "".join(_CIRILICA.get(z, _POSEBNA.get(z, z)) for z in tekst)
    tekst = unicodedata.normalize("NFKD", tekst)
    tekst = "".join(z for z in tekst if not unicodedata.combining(z))
    return _RAZMAK.sub(" ", tekst).strip()


def reci_upita(upit) -> list[str]:
    return [r for r in normalizuj(upit).split(" ") if r]


def tekst_pretrage(predmet) -> str:
    delovi = [
        predmet.delovodni_broj,
        predmet.naslov,
        predmet.prijem_firma,
        predmet.slanje_firma,
        predmet.korespondent,
        predmet.broj_akta_posiljaoca,
        predmet.oj_tekst,
    ]
    return normalizuj(" ".join(str(d) for d in delovi if d))[:MAX_DUZINA]
