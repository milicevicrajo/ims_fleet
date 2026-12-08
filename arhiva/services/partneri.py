"""Firme za „Prijem dokumenta/Firma”, „Slanje dokumenta/Firma” i slanje: iz centralnog šifarnika partnera
(`ugovori.Partner`, modul Ugovori — isti šifarnik koriste Nabavka, Potraživanja i Menice). Arhiva nema svoj adresar.

Upis u delovodniku čuva naziv firme kao tekst (kao Kancelarko), pa se može upisati i naziv kog nema u šifarniku.
Arhiva u šifarnik partnera **ne upisuje** — novog partnera i e-adresu unosi Pravna služba u Ugovorima.

Partneri su upisani latinicom; upit može biti latinicom (sa kvačicama ili bez) ili ćirilicom. Na SQL Serveru kolona
ima kolaciju bez razlike velikih i malih slova i kvačica, pa „cacak” nalazi „Čačak”.
"""
from django.db.models import Q

from arhiva.pretraga import normalizuj

_LATINICA = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž", "з": "z", "и": "i",
    "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n", "њ": "nj", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "ћ": "ć", "у": "u", "ф": "f", "х": "h", "ц": "c", "ч": "č", "џ": "dž", "ш": "š",
}


def latinica(tekst) -> str:
    """Ćirilica → latinica sa kvačicama (velika slova postaju mala)."""
    return "".join(_LATINICA.get(z, z) for z in (tekst or "").lower())


def _partneri():
    from ugovori.models import Partner

    return Partner.objects.filter(is_active=True)


def predlozi(upit, *, koliko=15) -> list[dict]:
    """Partneri za izbor: svaka reč upita mora da se nađe u nazivu (ili je PIB / matični broj)."""
    reci = [r for r in latinica(" ".join((upit or "").split())).split(" ") if r]
    if not reci:
        return []
    qs = _partneri()
    for rec in reci:
        uslov = Q(name__icontains=rec)
        bez_kvacica = normalizuj(rec)
        if bez_kvacica != rec:
            uslov |= Q(name__icontains=bez_kvacica)
        if rec.isdigit():
            uslov |= Q(pib__startswith=rec) | Q(maticni_broj__startswith=rec)
        qs = qs.filter(uslov)
    pocetak = normalizuj(upit)
    redovi = list(qs.order_by("name").values("name", "city", "pib")[:200])
    redovi.sort(key=lambda r: (not normalizuj(r["name"]).startswith(pocetak), len(r["name"]), r["name"]))
    return [{"naziv": r["name"], "opis": " · ".join(v for v in (r["city"], f"PIB {r['pib']}" if r["pib"] else "") if v)}
            for r in redovi[:koliko]]


def email_za(naziv) -> str:
    """E-adresa partnera sa tim nazivom (bez obzira na velika i mala slova), ili prazno."""
    naziv = " ".join((naziv or "").split())
    if not naziv:
        return ""
    partner = (_partneri().filter(name__iexact=naziv).exclude(email__isnull=True).exclude(email="")
               .values_list("email", flat=True).first())
    return partner or ""
