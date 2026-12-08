"""Adresar (kao u Kancelarku): firme i lica za „Prijem dokumenta/Firma” i „Slanje dokumenta/Firma”.

Upis u delovodnik čuva naziv kao tekst; novi naziv upisan pri zavođenju sam ulazi u adresar. Početno punjenje je
iz delovodnika (`popuni_iz_delovodnika`); isti naziv napisan na više načina ostaje kako jeste."""
import re
import unicodedata

from django.db import IntegrityError, transaction
from django.db.models import Count

from arhiva.models import Korespondent, Predmet
from arhiva.pretraga import normalizuj, reci_upita

PAKET = 150  # SQL Server: najviše 2100 parametara u upitu (10 kolona po firmi)
_SAMO_BROJ = re.compile(r"\d+")


def _cist(naziv):
    return " ".join((naziv or "").split())[:255]


def zapamti(naziv, *, ko=None):
    """Dodaje naziv u adresar ako ga nema (broj OJ u „Prijemu” nije firma). Vraća korespondenta ili None."""
    naziv = _cist(naziv)
    if not naziv or _SAMO_BROJ.fullmatch(naziv):
        return None
    postojeci = Korespondent.objects.filter(naziv=naziv).first()
    if postojeci:
        return postojeci
    try:
        with transaction.atomic():
            return Korespondent.objects.create(naziv=naziv, kreirao=ko)
    except IntegrityError:  # istovremeni upis istog naziva
        return Korespondent.objects.filter(naziv=naziv).first()


def predlozi(upit, *, koliko=15):
    """Nazivi za izbor pri zavođenju: svaka reč upita (latinicom ili ćirilicom) mora da se nađe."""
    reci = reci_upita(upit)
    if not reci:
        return []
    qs = Korespondent.objects.filter(aktivan=True)
    for rec in reci:
        qs = qs.filter(pretraga__icontains=rec)
    pocetak = normalizuj(upit)
    nazivi = list(qs.order_by("naziv").values_list("naziv", flat=True)[:200])
    nazivi.sort(key=lambda n: (not normalizuj(n).startswith(pocetak), len(n), n))
    return nazivi[:koliko]


def _kljuc(naziv):
    """Kako SQL Server poredi naziv (kolacija Latin1_General_CI_AI): bez razlike velikih i malih slova i kvačica."""
    razlozeno = unicodedata.normalize("NFKD", naziv.casefold())
    return "".join(z for z in razlozeno if not unicodedata.combining(z))


def popuni_iz_delovodnika(*, ko=None):
    """Upisuje u adresar sve nazive iz polja „Prijem” i „Slanje” kojih još nema. Vraća broj novih.

    Nazivi koje baza smatra istim („ЕПС” i „Епс”, „Čačak” i „Cacak”) upisuju se jednom, u prvom viđenom obliku.
    Ako baza ipak odbije naziv kao duplikat, on se preskače."""
    postojeci = {_kljuc(n) for n in Korespondent.objects.values_list("naziv", flat=True)}
    novi = {}
    for polje in ("prijem_firma", "slanje_firma"):
        for naziv in Predmet.objects.exclude(**{polje: ""}).values_list(polje, flat=True).distinct().order_by(polje):
            naziv = _cist(naziv)
            kljuc = _kljuc(naziv)
            if naziv and not _SAMO_BROJ.fullmatch(naziv) and kljuc not in postojeci:
                novi.setdefault(kljuc, Korespondent(naziv=naziv, kreirao=ko, pretraga=normalizuj(naziv)[:600]))
    novi = list(novi.values())
    upisano = 0
    for i in range(0, len(novi), PAKET):
        paket = novi[i:i + PAKET]
        try:
            with transaction.atomic():
                Korespondent.objects.bulk_create(paket)
            upisano += len(paket)
        except IntegrityError:
            for k in paket:
                try:
                    with transaction.atomic():
                        k.pk = None
                        k.save()
                    upisano += 1
                except IntegrityError:
                    pass
    return upisano


def broj_upisa(nazivi):
    """Koliko upisa u delovodniku nosi svaki naziv (u „Prijemu” ili „Slanju”)."""
    nazivi = list(nazivi)
    rezultat = dict.fromkeys(nazivi, 0)
    for polje in ("prijem_firma", "slanje_firma"):
        for naziv, n in (Predmet.objects.filter(**{f"{polje}__in": nazivi}).order_by().values_list(polje)
                         .annotate(n=Count("pk"))):
            rezultat[naziv] = rezultat.get(naziv, 0) + n
    return rezultat
