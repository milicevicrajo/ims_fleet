"""Potpisivanje (plan 03-11, odeljak 1.00, K4 — prvi korak „preuzmi – potpiši – vrati”).

Arhivar šalje PDF iz upisa potpisniku. Potpisnik ga preuzme, potpiše svojim kvalifikovanim potpisom van aplikacije
(program uz karticu i čitač) i vrati potpisani PDF. Aplikacija proverava potpis i čuva oba fajla: original ostaje,
potpisani postaje novi prilog upisa.

**Šta provera radi:** čita potpise iz PDF-a (polja tipa /Sig) — ko je potpisao (/Name) i kada (/M), i da li poslednji
potpis pokriva ceo fajl (/ByteRange), tj. da fajl nije menjan posle potpisa. Proverava i da je potpisan isti
dokument: programi za potpis dodaju potpis na kraj fajla (inkrementalno), pa potpisani PDF počinje bajtovima
originala. **Kriptografsku ispravnost i važenje sertifikata ne proverava** — za to treba biblioteka (npr. pyHanko)
i spisak sertifikacionih tela; to je naredni korak.
"""
import datetime
import io
from dataclasses import dataclass, field

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from arhiva.models import ZahtevZaPotpis

Z = ZahtevZaPotpis


@dataclass
class Potpis:
    ime: str
    vreme: datetime.datetime | None
    ceo_fajl: bool
    kraj: int


@dataclass
class ProveraPotpisa:
    potpisi: list = field(default_factory=list)
    isti_dokument: bool | None = None
    velicina: int = 0

    @property
    def poslednji(self):
        return max(self.potpisi, key=lambda p: p.kraj) if self.potpisi else None

    @property
    def status(self):
        if not self.potpisi:
            return ""
        return Z.Provera.PRONADJEN if self.poslednji.ceo_fajl else Z.Provera.IZMENJEN

    def opis(self) -> str:
        if not self.potpisi:
            return "U fajlu nema elektronskog potpisa."
        redovi = []
        for p in sorted(self.potpisi, key=lambda p: p.kraj):
            vreme = timezone.localtime(p.vreme).strftime("%d.%m.%Y. %H:%M") if p.vreme else "vreme nije upisano"
            redovi.append(f"Potpis: {p.ime or 'potpisnik nije upisan u potpis'}, {vreme}")
        redovi.append("Fajl nije menjan posle poslednjeg potpisa." if self.poslednji.ceo_fajl
                      else "Fajl je menjan posle poslednjeg potpisa.")
        if self.isti_dokument is True:
            redovi.append("Potpisan je isti dokument koji je poslat na potpis.")
        elif self.isti_dokument is False:
            redovi.append("Nije moguće potvrditi da je potpisan isti dokument (fajl je ponovo snimljen ili je drugi).")
        redovi.append("Kriptografska ispravnost i važenje sertifikata nisu provereni u aplikaciji.")
        return "\n".join(redovi)


def _vreme(tekst):
    """PDF datum „D:20261208153000+01'00'” → datetime (ili None)."""
    tekst = str(tekst or "").strip()
    if tekst.startswith("D:"):
        tekst = tekst[2:]
    try:
        osnova = datetime.datetime.strptime(tekst[:14], "%Y%m%d%H%M%S")
    except ValueError:
        return None
    zona = tekst[14:].replace("'", "")
    if zona[:1] in ("+", "-") and len(zona) >= 5:
        znak = 1 if zona[0] == "+" else -1
        pomak = datetime.timedelta(hours=int(zona[1:3]), minutes=int(zona[3:5]))
        return osnova.replace(tzinfo=datetime.timezone(znak * pomak))
    if zona[:1] == "Z":
        return osnova.replace(tzinfo=datetime.timezone.utc)
    return timezone.make_aware(osnova) if settings.USE_TZ else osnova


def proveri_pdf(sadrzaj: bytes, original: bytes | None = None) -> ProveraPotpisa:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    provera = ProveraPotpisa(velicina=len(sadrzaj))
    try:
        polja = PdfReader(io.BytesIO(sadrzaj)).get_fields() or {}
    except (PdfReadError, ValueError, KeyError, TypeError) as exc:
        raise ValidationError(f"Fajl nije ispravan PDF: {exc}") from exc
    for polje in polja.values():
        if polje.get("/FT") != "/Sig" or not polje.get("/V"):
            continue
        v = polje["/V"].get_object()
        try:
            opseg = [int(x) for x in v.get("/ByteRange", [])]
        except (TypeError, ValueError):
            continue
        sadrzaj_potpisa = v.get("/Contents")
        if isinstance(sadrzaj_potpisa, str):  # pypdf ponekad hex niz čita kao tekst
            sadrzaj_potpisa = getattr(sadrzaj_potpisa, "original_bytes", sadrzaj_potpisa.encode("latin-1", "ignore"))
        if len(opseg) != 4 or not sadrzaj_potpisa or not bytes(sadrzaj_potpisa).strip(b"\x00"):
            continue  # prazno polje za potpis, nije potpisano
        kraj = opseg[2] + opseg[3]
        provera.potpisi.append(Potpis(ime=str(v.get("/Name", "") or ""), vreme=_vreme(v.get("/M")),
                                      ceo_fajl=opseg[0] == 0 and kraj == len(sadrzaj), kraj=kraj))
    if original is not None and provera.potpisi:
        provera.isti_dokument = sadrzaj.startswith(original) and len(sadrzaj) > len(original)
    return provera


def _je_pdf(prilog):
    return prilog.naziv.lower().endswith(".pdf")


@transaction.atomic
def zatrazi(predmet, *, prilog, potpisnik, ko, poruka="") -> ZahtevZaPotpis:
    """Šalje PDF iz upisa potpisniku."""
    from arhiva.services.delovodnik import zabelezi

    if prilog.predmet_id != predmet.pk:
        raise ValidationError("Fajl ne pripada ovom upisu.")
    if not _je_pdf(prilog):
        raise ValidationError("Na potpis se šalje PDF.")
    if predmet.storniran or not predmet.knjiga.otvorena_za_upis:
        raise ValidationError("Upis je storniran ili je knjiga samo za čitanje.")
    if not potpisnik.is_active:
        raise ValidationError("Potpisnik nije aktivan korisnik.")
    if Z.objects.filter(prilog=prilog, potpisnik=potpisnik, status=Z.Status.CEKA).exists():
        raise ValidationError(f"„{prilog.naziv}” već čeka potpis korisnika {ime_korisnika(potpisnik)}.")
    zahtev = Z.objects.create(predmet=predmet, prilog=prilog, potpisnik=potpisnik, zatrazio=ko,
                              poruka=(poruka or "").strip()[:500])
    zabelezi(predmet, "potpis", f"Poslato na potpis: {prilog.naziv} → {ime_korisnika(potpisnik)}", ko)
    _obavesti_potpisnika(zahtev)
    return zahtev


def ime_korisnika(korisnik):
    return (korisnik.get_full_name() or "").strip() or korisnik.get_username()


def _obavesti_potpisnika(zahtev):
    """E-pošta potpisniku, samo kada je slanje iz aplikacije uključeno (ARHIVA_SLANJE_EPOSTOM)."""
    if not settings.ARHIVA_SLANJE_EPOSTOM or not zahtev.potpisnik.email:
        return
    from django.core.mail import send_mail

    tekst = (f"Dokument {zahtev.prilog.naziv} (upis {zahtev.predmet.delovodni_broj}: {zahtev.predmet.naslov}) "
             f"čeka vaš potpis u IMS ERP, Arhiva → Za potpisivanje.")
    if zahtev.poruka:
        tekst += f"\n\nPoruka: {zahtev.poruka}"
    transaction.on_commit(lambda: send_mail(
        f"Za potpis: {zahtev.predmet.delovodni_broj}", tekst,
        settings.ARHIVA_EMAIL_POSILJALAC or settings.DEFAULT_FROM_EMAIL, [zahtev.potpisnik.email],
        fail_silently=True))


def _zahtev_za_potpisnika(zahtev, ko):
    zahtev = Z.objects.select_for_update().select_related("predmet__knjiga", "prilog").get(pk=zahtev.pk)
    if zahtev.potpisnik_id != ko.pk:
        raise ValidationError("Ovaj dokument čeka potpis drugog korisnika.")
    if not zahtev.ceka:
        raise ValidationError(f"Zahtev više ne čeka potpis ({zahtev.get_status_display().lower()}).")
    return zahtev


@transaction.atomic
def vrati_potpisan(zahtev, fajl, *, ko) -> ZahtevZaPotpis:
    """Potpisnik vraća potpisani PDF. Bez potpisa u fajlu se ne prima."""
    from arhiva.services import prilozi
    from arhiva.services.delovodnik import zabelezi

    zahtev = _zahtev_za_potpisnika(zahtev, ko)
    if not (fajl.name or "").lower().endswith(".pdf"):
        raise ValidationError("Vratite potpisani PDF.")
    prilozi.proveri(fajl)
    fajl.seek(0)
    sadrzaj = fajl.read()
    fajl.seek(0)
    with zahtev.prilog.fajl.open("rb") as f:
        original = f.read()
    provera = proveri_pdf(sadrzaj, original)
    if not provera.potpisi:
        raise ValidationError("U fajlu nema elektronskog potpisa. Potpišite PDF i vratite ga ponovo.")
    potpisani = prilozi.dodaj(zahtev.predmet, fajl, ko=ko, akt=zahtev.prilog.akt)
    zahtev.status, zahtev.potpisani_prilog, zahtev.zavrseno_at = Z.Status.POTPISAN, potpisani, timezone.now()
    zahtev.provera, zahtev.provera_opis = provera.status, provera.opis()
    zahtev.save(update_fields=["status", "potpisani_prilog", "zavrseno_at", "provera", "provera_opis"])
    zabelezi(zahtev.predmet, "potpis",
             f"Potpisan: {zahtev.prilog.naziv} → {potpisani.naziv} ({ime_korisnika(ko)})\n{zahtev.provera_opis}", ko)
    zahtev.potpisani = potpisani
    return zahtev


@transaction.atomic
def odbij(zahtev, *, ko, razlog) -> ZahtevZaPotpis:
    """Potpisnik vraća dokument bez potpisa, uz razlog."""
    from arhiva.services.delovodnik import zabelezi

    if not (razlog or "").strip():
        raise ValidationError("Unesite razlog zbog kog dokument nije potpisan.")
    zahtev = _zahtev_za_potpisnika(zahtev, ko)
    zahtev.status, zahtev.odgovor, zahtev.zavrseno_at = Z.Status.ODBIJEN, razlog.strip(), timezone.now()
    zahtev.save(update_fields=["status", "odgovor", "zavrseno_at"])
    zabelezi(zahtev.predmet, "potpis", f"Vraćen bez potpisa: {zahtev.prilog.naziv} ({ime_korisnika(ko)}): {zahtev.odgovor}", ko)
    return zahtev


@transaction.atomic
def povuci(zahtev, *, ko, razlog="") -> ZahtevZaPotpis:
    """Arhivar povlači zahtev koji još čeka potpis."""
    from arhiva.services.delovodnik import zabelezi

    zahtev = Z.objects.select_for_update().select_related("predmet", "prilog", "potpisnik").get(pk=zahtev.pk)
    if not zahtev.ceka:
        raise ValidationError(f"Zahtev više ne čeka potpis ({zahtev.get_status_display().lower()}).")
    zahtev.status, zahtev.odgovor, zahtev.zavrseno_at = Z.Status.POVUCEN, (razlog or "").strip(), timezone.now()
    zahtev.save(update_fields=["status", "odgovor", "zavrseno_at"])
    zabelezi(zahtev.predmet, "potpis", f"Povučen zahtev za potpis: {zahtev.prilog.naziv} → {ime_korisnika(zahtev.potpisnik)}",
             ko)
    return zahtev


def pdf_fajlovi(predmet):
    return [p for p in predmet.prilozi.order_by("pk") if _je_pdf(p)]


def stanje_potpisa(predmet_ids):
    """Id-jevi upisa po stanju potpisa (za ikone i filtere u pregledu knjige)."""
    redovi = Z.objects.filter(predmet_id__in=predmet_ids).order_by().values_list("predmet_id", "status")
    stanje = {}
    for predmet_id, status in redovi:
        stanje.setdefault(predmet_id, set()).add(status)
    return stanje

