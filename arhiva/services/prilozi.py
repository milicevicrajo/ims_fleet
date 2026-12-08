"""Fajlovi upisa: glavni fajl (dokument koji se zavodi) i prilozi.

Fajlovi su van MEDIA_ROOT (`ARHIVA_STORAGE_ROOT`) i otvaraju se samo kroz `arhiva:prilog`. Pamte se originalni
naziv, veličina i SHA-256; isti fajl već zaveden pod drugim brojem javlja se kao upozorenje (plan, ekran 1).
Fajl se ne briše (O-11). Fajlovi se snimaju kao poslednji korak upisa; ako snimanje nekog padne, već snimljeni
fajlovi tog upisa se brišu, a transakcija upisa se poništava."""
import hashlib
import os

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files import File

from arhiva.models import Prilog

DOZVOLJENI = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt", ".ods", ".rtf", ".txt", ".csv", ".jpg", ".jpeg",
              ".png", ".tif", ".tiff", ".msg", ".eml", ".zip", ".7z", ".xml", ".p7m", ".p7s", ".asice", ".edoc"}


def sha256(fajl):
    h = hashlib.sha256()
    fajl.seek(0)
    for deo in iter(lambda: fajl.read(1024 * 1024), b""):
        h.update(deo)
    fajl.seek(0)
    return h.hexdigest()


def proveri(fajl):
    naziv = os.path.basename(fajl.name or "")
    if not naziv:
        raise ValidationError("Fajl nema naziv.")
    if os.path.splitext(naziv)[1].lower() not in DOZVOLJENI:
        raise ValidationError(f"{naziv}: ova vrsta fajla se ne prima.")
    najvise = settings.ARHIVA_MAX_FAJL
    if fajl.size and fajl.size > najvise:
        raise ValidationError(f"{naziv}: fajl je veći od {najvise // (1024 * 1024)} MB.")
    return naziv


def _obrisi(ime):
    try:
        Prilog._meta.get_field("fajl").storage.delete(ime)
    except OSError:
        pass


def dodaj(predmet, fajl, *, ko, glavni=False, akt=None):
    """Snima fajl uz upis i beleži ga u istoriji. Vraća prilog; `prilog.isti` su raniji upisi sa istim fajlom."""
    from arhiva.services.delovodnik import zabelezi

    naziv = proveri(fajl)
    if glavni and predmet.prilozi.filter(glavni=True).exists():
        raise ValidationError("Upis već ima glavni fajl; novi fajl dodajte kao prilog.")
    prilog = Prilog(predmet=predmet, akt=akt, glavni=glavni, naziv=naziv[:255], sha256=sha256(fajl),
                    velicina=fajl.size or 0, dodao=ko)
    prilog.fajl.save(naziv, File(fajl, name=naziv), save=False)
    try:
        prilog.save()
        vrsta = "Glavni fajl" if glavni else (f"Prilog uz {akt.delovodni_broj}" if akt else "Prilog")
        zabelezi(predmet, "prilog", f"{vrsta}: {naziv}", ko)
    except Exception:
        _obrisi(prilog.fajl.name)
        raise
    prilog.isti = list(Prilog.objects.filter(sha256=prilog.sha256).exclude(predmet=predmet)
                       .select_related("predmet__knjiga").order_by("pk")[:5])
    return prilog


def dodaj_sve(predmet, *, glavni_fajl=None, prilozi=(), ko=None):
    """Glavni fajl i prilozi novog upisa. Ako jedan padne, brišu se i ranije snimljeni (upis se poništava)."""
    rezultat = []
    try:
        if glavni_fajl:
            rezultat.append(dodaj(predmet, glavni_fajl, ko=ko, glavni=True))
        for fajl in prilozi or ():
            rezultat.append(dodaj(predmet, fajl, ko=ko))
    except Exception:
        for prilog in rezultat:
            _obrisi(prilog.fajl.name)
        raise
    predmet.novi_prilozi = rezultat
    return rezultat


def isti_fajlovi(prilozi):
    """Upozorenje: isti fajl (SHA-256) već je zaveden pod drugim brojem."""
    poruke = []
    for p in prilozi:
        for drugi in getattr(p, "isti", []):
            poruke.append(f"„{p.naziv}” je već zaveden uz {drugi.predmet.delovodni_broj} ({drugi.predmet.knjiga}).")
    return poruke
