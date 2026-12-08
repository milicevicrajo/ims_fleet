"""Slanje dokumenata iz upisa (plan 03-11, odeljak 1.00, K4).

E-pošta iz aplikacije šalje izabrane fajlove upisa (obično potpisani PDF) na e-adresu iz Adresara i beleži vreme, ko je
poslao i ishod. Uključuje se podešavanjem `ARHIVA_SLANJE_EPOSTOM` tek kada postoji nalog za slanje (EMAIL_*,
saglasnost Uprave) — do tada se slanje e-poštom van aplikacije, poštom i lično samo beleži. Povratnica (P-3) za
poštu ostaje na papiru; e-Poštar (dokaz o prijemu) nije uključen (pitanje K-2).
"""
import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from arhiva.models import Korespondent, Otprema

O = Otprema


def e_adrese(tekst) -> list[str]:
    adrese = [a.strip() for a in re.split(r"[,;\s]+", tekst or "") if a.strip()]
    for adresa in adrese:
        try:
            validate_email(adresa)
        except ValidationError as exc:
            raise ValidationError({"adresa": f"Neispravna e-adresa: {adresa}"}) from exc
    return adrese


def predlog_adrese(naziv) -> str:
    """E-adresa firme iz Adresara (po nazivu, bez obzira na velika i mala slova)."""
    if not (naziv or "").strip():
        return ""
    k = Korespondent.objects.filter(naziv__iexact=" ".join(naziv.split())).exclude(e_adresa="").first()
    return k.e_adresa if k else ""


def predlog_poruke(predmet):
    naslov = f"{predmet.naslov} — naš broj {predmet.delovodni_broj}"
    tekst = (f"Poštovani,\n\nu prilogu dostavljamo dokument „{predmet.naslov}”, naš broj {predmet.delovodni_broj} "
             f"od {predmet.datum_zavodjenja:%d.%m.%Y}.\n\nS poštovanjem,\nInstitut IMS")
    return naslov[:300], tekst


@transaction.atomic
def posalji(predmet, *, nacin, primalac, datum, ko, adresa="", prilozi=(), naslov="", tekst="") -> Otprema:
    """Šalje (e-pošta iz aplikacije) ili beleži slanje. Neuspelo slanje e-poštom se beleži sa greškom i vraća."""
    from arhiva.services.delovodnik import zabelezi

    if predmet.storniran or not predmet.knjiga.otvorena_za_upis:
        raise ValidationError("Upis je storniran ili je knjiga samo za čitanje.")
    primalac = " ".join((primalac or "").split())
    if not primalac:
        raise ValidationError({"primalac": "Unesite primaoca."})
    prilozi = list(prilozi)
    if any(p.predmet_id != predmet.pk for p in prilozi):
        raise ValidationError("Fajl ne pripada ovom upisu.")
    elektronski = nacin in (O.Nacin.EPOSTA, O.Nacin.EPOSTA_VAN)
    adrese = e_adrese(adresa) if elektronski else []
    if elektronski and not adrese:
        raise ValidationError({"adresa": "Unesite e-adresu primaoca."})
    if nacin == O.Nacin.EPOSTA:
        if not settings.ARHIVA_SLANJE_EPOSTOM:
            raise ValidationError({"nacin": (
                "Slanje e-poštom iz aplikacije još nije uključeno (nema naloga za slanje). Pošaljite dokument iz svoje "
                "pošte i izaberite „E-pošta van aplikacije”.")})
        if not prilozi:
            raise ValidationError({"prilozi": "Izaberite fajl koji se šalje."})
        ukupno = sum(p.velicina for p in prilozi)
        if ukupno > settings.ARHIVA_MAX_EPOSTA:
            raise ValidationError({"prilozi": (
                f"Fajlovi zajedno imaju {ukupno // (1024 * 1024)} MB; e-poštom se šalje najviše "
                f"{settings.ARHIVA_MAX_EPOSTA // (1024 * 1024)} MB.")})
    otprema = O.objects.create(predmet=predmet, nacin=nacin, primalac=primalac[:255],
                               adresa=", ".join(adrese) if elektronski else (adresa or "").strip()[:500],
                               datum=datum, naslov=(naslov or "").strip()[:300], tekst=tekst or "", poslao=ko)
    otprema.prilozi.set(prilozi)
    if nacin == O.Nacin.EPOSTA:
        try:
            _posalji_epostu(otprema, adrese, prilozi)
        except Exception as exc:  # noqa: BLE001 — SMTP i skladište: beleži se ishod, korisnik vidi grešku
            otprema.ishod, otprema.greska = O.Ishod.GRESKA, str(exc)[:2000] or exc.__class__.__name__
            otprema.save(update_fields=["ishod", "greska"])
    if elektronski and otprema.ishod == O.Ishod.POSLATO:
        Korespondent.objects.filter(naziv__iexact=primalac, e_adresa="").update(e_adresa=adrese[0][:254])
    fajlovi = ", ".join(p.naziv for p in prilozi) or "bez fajla"
    opis = f"{otprema.get_nacin_display()} → {primalac}{f' ({otprema.adresa})' if otprema.adresa else ''}: {fajlovi}"
    if otprema.ishod == O.Ishod.GRESKA:
        opis = f"NIJE POSLATO — {opis}\n{otprema.greska}"
    zabelezi(predmet, "otprema", opis, ko)
    return otprema


def _posalji_epostu(otprema, adrese, prilozi):
    from django.core.mail import EmailMessage

    poruka = EmailMessage(subject=otprema.naslov or otprema.predmet.naslov, body=otprema.tekst,
                          from_email=settings.ARHIVA_EMAIL_POSILJALAC or settings.DEFAULT_FROM_EMAIL, to=adrese)
    for p in prilozi:
        with p.fajl.open("rb") as f:
            poruka.attach(p.naziv, f.read())
    poruka.send(fail_silently=False)


def poslati_upisi(predmet_ids):
    return set(O.objects.filter(predmet_id__in=predmet_ids, ishod=O.Ishod.POSLATO).order_by()
               .values_list("predmet_id", flat=True))
