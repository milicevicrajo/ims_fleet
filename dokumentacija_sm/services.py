"""Dokumentacija SM — pravila nad dokumentima i izdanjima. View-ovi samo prikazuju (AGENTS.md §3)."""
import datetime
import hashlib
import os

from django.core.exceptions import ValidationError
from django.core.files import File
from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone

from core.activity import log_activity
from dokumentacija_sm.models import Dokument, Izdanje

NOVO_DANA = 30
STA_JE_NOVO_DANA = 90


def sha256(fajl):
    h = hashlib.sha256()
    fajl.seek(0)
    for deo in iter(lambda: fajl.read(1024 * 1024), b""):
        h.update(deo)
    fajl.seek(0)
    return h.hexdigest()


def sacuvaj_fajl(izdanje, polje, fajl, naziv=None):
    """Upisuje fajl u skladište modula; pamti originalni naziv i SHA-256. Ne čuva model."""
    naziv = os.path.basename(naziv or fajl.name)
    if polje == "pdf":
        izdanje.sha256_pdf = sha256(fajl)
        izdanje.pdf_naziv = naziv
    else:
        izdanje.sha256_izvorni = sha256(fajl)
        izdanje.izvorni_naziv = naziv
    getattr(izdanje, polje).save(naziv, File(fajl, name=naziv), save=False)


def isti_pdf_postoji(izdanje):
    """Drugo izdanje istog dokumenta sa istim PDF-om (upozorenje, ne zabrana)."""
    if not izdanje.sha256_pdf:
        return None
    return (Izdanje.objects.filter(dokument_id=izdanje.dokument_id, sha256_pdf=izdanje.sha256_pdf)
            .exclude(pk=izdanje.pk).first())


def _zabelezi(request, korisnik, opis, objekat):
    log_activity(request=request, user=korisnik, description=opis, object_instance=objekat)


@transaction.atomic
def objavi(izdanje, *, datum_odobrenja, odobrio, korisnik, request=None):
    """Nacrt postaje važeće izdanje; dotad važeće se povlači u istoj transakciji."""
    dokument = Dokument.objects.select_for_update().get(pk=izdanje.dokument_id)
    izdanje = Izdanje.objects.select_for_update().get(pk=izdanje.pk)
    if izdanje.status != Izdanje.NACRT:
        raise ValidationError("Objaviti se može samo nacrt.")
    if not izdanje.pdf:
        raise ValidationError("Izdanje nema PDF.")
    if not datum_odobrenja:
        raise ValidationError("Upišite datum odobrenja.")
    sada = timezone.now()
    prethodna = list(dokument.izdanja.filter(status=Izdanje.VAZECE).values_list("oznaka", flat=True))
    dokument.izdanja.filter(status=Izdanje.VAZECE).update(status=Izdanje.POVUCENO, povuceno=sada)
    izdanje.status = Izdanje.VAZECE
    izdanje.datum_odobrenja = datum_odobrenja
    izdanje.odobrio = (odobrio or "").strip()
    izdanje.objavio = korisnik
    izdanje.objavljeno = sada
    izdanje.save()
    if dokument.status == Dokument.STATUS_POVUCEN:
        dokument.status = Dokument.STATUS_VAZECI
        dokument.povucen_datum = None
        dokument.povucen_razlog = ""
    dokument.izmenio = korisnik
    dokument.save()
    opis = f"Objavljeno izdanje {izdanje.oznaka} dokumenta {dokument}"
    if prethodna:
        opis += f"; povučeno {', '.join(prethodna)}"
    _zabelezi(request, korisnik, opis, izdanje)
    return izdanje


@transaction.atomic
def povuci(dokument, *, razlog, datum=None, korisnik, request=None):
    """Dokument i njegovo važeće izdanje se povlače. Ništa se ne briše."""
    dokument = Dokument.objects.select_for_update().get(pk=dokument.pk)
    if dokument.status == Dokument.STATUS_POVUCEN:
        raise ValidationError("Dokument je već povučen.")
    if not (razlog or "").strip():
        raise ValidationError("Upišite razlog povlačenja.")
    dokument.izdanja.filter(status=Izdanje.VAZECE).update(status=Izdanje.POVUCENO, povuceno=timezone.now())
    dokument.status = Dokument.STATUS_POVUCEN
    dokument.povucen_datum = datum or timezone.localdate()
    dokument.povucen_razlog = razlog.strip()
    dokument.izmenio = korisnik
    dokument.save()
    _zabelezi(request, korisnik, f"Povučen dokument {dokument}: {dokument.povucen_razlog}", dokument)
    return dokument


@transaction.atomic
def obrisi_nacrt(izdanje, *, korisnik, request=None):
    izdanje = Izdanje.objects.select_for_update().get(pk=izdanje.pk)
    if izdanje.status != Izdanje.NACRT:
        raise ValidationError("Briše se samo nacrt; objavljeno izdanje ostaje.")
    opis = f"Obrisan nacrt {izdanje.oznaka} dokumenta {izdanje.dokument}"
    fajlovi = [f for f in (izdanje.pdf, izdanje.izvorni_fajl) if f]
    _zabelezi(request, korisnik, opis, izdanje)
    izdanje.delete()
    for f in fajlovi:
        transaction.on_commit(lambda f=f: f.storage.delete(f.name))


def _vazece_prefetch():
    return Prefetch("izdanja", queryset=Izdanje.objects.filter(status=Izdanje.VAZECE), to_attr="vazeca")


def dokumenti(*, urednik=False, q="", vrsta="", povuceni=False):
    """Spisak za ekran. Zaposleni vide samo važeće dokumente sa važećim izdanjem."""
    qs = Dokument.objects.select_related("proistice_iz").prefetch_related(_vazece_prefetch())
    if not (urednik and povuceni):
        qs = qs.filter(status=Dokument.STATUS_VAZECI)
    if not urednik:
        qs = qs.filter(izdanja__status=Izdanje.VAZECE)
    if vrsta:
        qs = qs.filter(vrsta=vrsta)
    for rec in (q or "").split():
        qs = qs.filter(Q(oznaka__icontains=rec) | Q(naziv__icontains=rec))
    lista = list(qs.distinct())
    granica = timezone.now() - datetime.timedelta(days=NOVO_DANA)
    if urednik:
        nacrti = set(Izdanje.objects.filter(status=Izdanje.NACRT).values_list("dokument_id", flat=True))
    for d in lista:
        d.vazece = d.vazeca[0] if d.vazeca else None
        d.novo = bool(d.vazece and d.vazece.objavljeno and d.vazece.objavljeno >= granica)
        d.ima_nacrt = urednik and d.pk in nacrti
    return lista


def po_vrstama(lista):
    """[(vrsta, naziv vrste, [dokumenti])] redom kao u šablonu fascikli."""
    grupe = []
    for vrednost, naziv in Dokument.Vrsta.choices:
        clanovi = [d for d in lista if d.vrsta == vrednost]
        if clanovi:
            grupe.append((vrednost, naziv, clanovi))
    return grupe


def sta_je_novo(dana=STA_JE_NOVO_DANA):
    od = timezone.now() - datetime.timedelta(days=dana)
    objavljena = (Izdanje.objects.filter(status=Izdanje.VAZECE, objavljeno__gte=od,
                                         dokument__status=Dokument.STATUS_VAZECI)
                  .select_related("dokument").order_by("-objavljeno"))
    povuceni = Dokument.objects.filter(status=Dokument.STATUS_POVUCEN,
                                       povucen_datum__gte=timezone.localdate() - datetime.timedelta(days=dana))
    return list(objavljena), list(povuceni.order_by("-povucen_datum"))


def istorija(dokument, *, urednik=False):
    """Izdanja za istoriju izmena; zaposleni ne vide nacrte."""
    qs = dokument.izdanja.select_related("objavio", "postavio")
    if not urednik:
        qs = qs.exclude(status=Izdanje.NACRT)
    return list(qs)


def moze_fajl(izdanje, vrsta_fajla, *, urednik):
    """Da li korisnik sme da otvori fajl izdanja (D-4, D-5)."""
    if urednik:
        return True
    if izdanje.status != Izdanje.VAZECE or izdanje.dokument.status != Dokument.STATUS_VAZECI:
        return False
    if vrsta_fajla == "izvorni":
        return izdanje.dokument.ima_izvorni_za_sve
    return True


# ------------------------------------------------------------------ izvoz (IZ 004, IZ 006)

def lista_vazecih_redovi():
    """Lista važećih dokumenata (IZ 004)."""
    redovi = []
    for d in (d for _, _, clanovi in po_vrstama(dokumenti()) for d in clanovi):
        v = d.vazece
        redovi.append([d.get_vrsta_display(), d.oznaka, d.naziv, v.oznaka if v else "",
                       v.datum_odobrenja.strftime("%d.%m.%Y.") if v and v.datum_odobrenja else "",
                       d.proistice_iz.oznaka if d.proistice_iz else "", d.vlasnik])
    return ["Vrsta", "Oznaka", "Naziv", "Izdanje", "Datum odobrenja", "Proističe iz", "Vlasnik"], redovi


def evidencija_izdanja_redovi():
    """Evidencija izdanja dokumenata (IZ 006): sva objavljena izdanja, sa opisom izmene."""
    redovi = []
    qs = (Izdanje.objects.exclude(status=Izdanje.NACRT).select_related("dokument")
          .order_by("dokument__oznaka", "dokument__naziv", "datum_odobrenja", "pk"))
    red_vrste = {v: n for n, (v, _) in enumerate(Dokument.Vrsta.choices)}
    for i in sorted(qs, key=lambda i: red_vrste.get(i.dokument.vrsta, 99)):  # vrste redom kao na spisku
        redovi.append([i.dokument.oznaka, i.dokument.naziv, i.oznaka,
                       i.datum_odobrenja.strftime("%d.%m.%Y.") if i.datum_odobrenja else "",
                       i.get_status_display(), i.odobrio, i.opis_izmene])
    return ["Oznaka", "Naziv", "Izdanje", "Datum odobrenja", "Status", "Odobrio", "Opis izmene"], redovi
