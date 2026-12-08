"""Arhivska knjiga (obrazac AK, 11 rubrika; plan 03-11, faza 6a / K3).

Jedna knjiga za sve godine: redni broj se nastavlja iz godine u godinu (pravilnik čl. 43) i daje ga samo ovaj
servis, preko zaključanog brojača (`select_for_update`, na SQL Serveru UPDLOCK), bez `MAX()+1`. Prvi upis u aplikaciji
nastavlja od poslednjeg broja ranije knjige (`Stvaralac.poslednji_raniji_broj`); raniji upisi se mogu prepisati sa
svojim brojem (do tog broja).

Upisuje se kategorija materijala, ne pojedinačni dokument. Papirni upis traži broj jedinica i lokaciju (prostorija i
polica), elektronski format, memorijski kapacitet u MB i uređaj (Pravilnik o obrascu arhivske knjige, Sl. glasnik
34/22; plan O-29: dužni metri samo dodatno).

`rubrike()` je jedini izvor teksta 11 rubrika — isti je na ekranu, u štampi, u Excelu i u PDF prepisu.
"""
import io
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from arhiva.models import BrojacArhivskeKnjige, Stvaralac, UpisArhivskeKnjige

U = UpisArhivskeKnjige

RUBRIKE = (
    "Redni broj",
    "Datum upisa",
    "Godina nastanka",
    "Sadržaj",
    "Klasifikaciona oznaka",
    "Rok čuvanja",
    "Broj saglasnosti na listu kategorija",
    "Količina dokumentarnog materijala",
    "Prostorije i police/uređaji za skladištenje sa lokacijom",
    "Broj i datum zapisnika",
    "Primedba",
)

POLJA = (
    "datum_upisa", "godina_od", "godina_do", "sadrzaj", "kategorija", "klasifikaciona_oznaka", "rok_cuvanja",
    "rok_godina", "trajno", "broj_saglasnosti", "nosac", "kolicina", "jedinica", "duzni_metri", "format",
    "kapacitet_mb", "broj_fajlova", "lokacija", "lokacija_opis", "zapisnik_vrsta", "zapisnik_broj", "zapisnik_datum",
    "primedba",
)

# Predaja arhivu: arhivska građa se predaje posle 30 godina od nastanka (zakon, pravilnik čl. 52).
GODINA_DO_PREDAJE = 30

STATUSI = (
    ("", "Svi upisi"),
    ("izlucivanje", "Spremni za izlučivanje"),
    ("predaja", "Treba poslati arhivu"),
    ("predato", "Poslato arhivu"),
    ("unisteno", "Uništeno"),
)

# Oblici imenice uz broj: 1 / 2–4 / 5 i više (11–14 kao 5).
OBLICI = {
    U.Jedinica.REGISTRATOR: ("registrator", "registratora", "registratora"),
    U.Jedinica.FASCIKLA: ("fascikla", "fascikle", "fascikli"),
    U.Jedinica.KUTIJA: ("kutija", "kutije", "kutija"),
    U.Jedinica.KNJIGA: ("knjiga", "knjige", "knjiga"),
    U.Jedinica.SVEZANJ: ("svežanj", "svežnja", "svežnjeva"),
}


# ---------------------------------------------------------------- tekst rubrika

def _oblik(broj, jedinica):
    oblici = OBLICI.get(jedinica)
    if not oblici:
        return jedinica
    if broj % 10 == 1 and broj % 100 != 11:
        return oblici[0]
    if broj % 10 in (2, 3, 4) and broj % 100 not in (12, 13, 14):
        return oblici[1]
    return oblici[2]


def broj_tekst(vrednost) -> str:
    """350.00 → „350”, 1.50 → „1,5” (srpski decimalni zarez)."""
    if vrednost is None:
        return ""
    d = Decimal(vrednost).normalize()
    tekst = format(d, "f")
    if "." in tekst:
        tekst = tekst.rstrip("0").rstrip(".")
    return tekst.replace(".", ",")


def godine_tekst(upis) -> str:
    if upis.godina_do and upis.godina_do != upis.godina_od:
        return f"{upis.godina_od}–{upis.godina_do}"
    return str(upis.godina_od)


def kolicina_tekst(upis) -> str:
    if upis.elektronski:
        delovi = [upis.format] if upis.format else []
        if upis.kapacitet_mb is not None:
            delovi.append(f"{broj_tekst(upis.kapacitet_mb)} MB")
        if upis.broj_fajlova:
            delovi.append(f"{upis.broj_fajlova} dok.")
        return ", ".join(delovi)
    delovi = []
    if upis.kolicina is not None:
        delovi.append(f"{upis.kolicina} {_oblik(upis.kolicina, upis.jedinica)}".strip())
    if upis.duzni_metri is not None:
        delovi.append(f"{broj_tekst(upis.duzni_metri)} d/m")
    return ", ".join(delovi)


def lokacija_tekst(upis) -> str:
    delovi = [upis.lokacija.puni_naziv] if upis.lokacija_id else []
    if upis.lokacija_opis:
        delovi.append(upis.lokacija_opis)
    return ", ".join(delovi)


def zapisnik_tekst(upis) -> str:
    if not (upis.zapisnik_broj or upis.zapisnik_datum):
        return ""
    tekst = f"br. {upis.zapisnik_broj}" if upis.zapisnik_broj else ""
    if upis.zapisnik_datum:
        tekst = f"{tekst} od {upis.zapisnik_datum:%d.%m.%Y}.".strip()
    if upis.zapisnik_vrsta == U.Zapisnik.UNISTENJE:
        tekst += " (uništenje)"
    elif upis.zapisnik_vrsta == U.Zapisnik.PREDAJA:
        tekst += " (predaja arhivu)"
    return tekst


def rubrike(upis) -> list[str]:
    """Tekst 11 rubrika obrasca AK, redom."""
    return [
        str(upis.redni_broj),
        f"{upis.datum_upisa:%d.%m.%Y}." if upis.datum_upisa else "",
        godine_tekst(upis),
        upis.sadrzaj,
        upis.klasifikaciona_oznaka,
        upis.rok_cuvanja,
        upis.broj_saglasnosti,
        kolicina_tekst(upis),
        lokacija_tekst(upis),
        zapisnik_tekst(upis),
        upis.primedba,
    ]


# ---------------------------------------------------------------- predlog iz Liste kategorija

def saglasnost_tekst(verzija) -> str:
    if verzija is None or not verzija.broj_saglasnosti:
        return ""
    tekst = f"br. {verzija.broj_saglasnosti}"
    if verzija.datum_saglasnosti:
        tekst += f" od {verzija.datum_saglasnosti:%d.%m.%Y}."
    return tekst


def predlog_iz_kategorije(kategorija) -> dict:
    """Rubrike 5–7 iz izabrane kategorije Liste (arhivar ih može promeniti)."""
    return {
        "klasifikaciona_oznaka": kategorija.grupa.klasifikaciona_oznaka,
        "rok_cuvanja": kategorija.rok_tekst,
        "rok_godina": kategorija.rok_godina,
        "trajno": kategorija.trajno,
        "broj_saglasnosti": saglasnost_tekst(kategorija.verzija),
    }


def _dopuni_iz_kategorije(polja):
    """Prazne rubrike 5–7 popunjava iz kategorije; rok (godine, trajno) samo kada se i tekst roka uzima iz nje."""
    kategorija = polja.get("kategorija")
    if not kategorija:
        return
    predlog = predlog_iz_kategorije(kategorija)
    if not (polja.get("rok_cuvanja") or "").strip():
        polja.update(rok_cuvanja=predlog["rok_cuvanja"], rok_godina=predlog["rok_godina"], trajno=predlog["trajno"])
    for kljuc in ("klasifikaciona_oznaka", "broj_saglasnosti"):
        if not (polja.get(kljuc) or "").strip():
            polja[kljuc] = predlog[kljuc]


# ---------------------------------------------------------------- provera

def proveri(polja) -> dict:
    """Pravila obrasca AK. Vraća očišćena polja ili diže ValidationError (rečnik polje → poruka)."""
    p = {k: (v.strip() if isinstance(v, str) else v) for k, v in polja.items()}
    greske = {}
    if not p.get("sadrzaj"):
        greske["sadrzaj"] = "Unesite sadržaj (vrstu materijala)."
    if not p.get("datum_upisa"):
        greske["datum_upisa"] = "Unesite datum upisa."
    od, do = p.get("godina_od"), p.get("godina_do")
    if not od:
        greske["godina_od"] = "Unesite godinu nastanka."
    elif do and do < od:
        greske["godina_do"] = "Godina „do” ne može biti pre godine „od”."
    ova_godina = timezone.localdate().year
    if od and od > ova_godina:
        greske["godina_od"] = "Godina nastanka ne može biti u budućnosti."
    if do and do > ova_godina:
        greske["godina_do"] = "Godina nastanka ne može biti u budućnosti."
    if do == od:
        p["godina_do"] = None
    if not p.get("rok_cuvanja"):
        greske["rok_cuvanja"] = "Unesite rok čuvanja (ili izaberite kategoriju iz Liste)."
    if p.get("trajno"):
        p["rok_godina"] = None
    lokacija = p.get("lokacija")
    elektronski = p.get("nosac") == U.Nosac.ELEKTRONSKI
    if elektronski:
        if not p.get("format"):
            greske["format"] = "Za elektronski materijal unesite format (npr. PDF, XML)."
        if p.get("kapacitet_mb") is None:
            greske["kapacitet_mb"] = "Za elektronski materijal unesite memorijski kapacitet u MB."
        if not lokacija and not p.get("lokacija_opis"):
            greske["lokacija"] = "Za elektronski materijal izaberite uređaj na kome se čuva."
        elif lokacija and not lokacija.elektronska:
            greske["lokacija"] = "Za elektronski materijal izaberite uređaj, ne prostoriju ili policu."
        p.update(kolicina=None, jedinica="", duzni_metri=None)
    else:
        if not p.get("kolicina"):
            greske["kolicina"] = "Za papirni materijal unesite broj jedinica (registratora, fascikli, kutija)."
        if not p.get("jedinica"):
            greske["jedinica"] = "Izaberite jedinicu (registrator, fascikla, kutija …)."
        if not lokacija and not p.get("lokacija_opis"):
            greske["lokacija"] = "Za papirni materijal izaberite prostoriju i policu."
        elif lokacija and lokacija.elektronska:
            greske["lokacija"] = "Za papirni materijal izaberite prostoriju ili policu, ne uređaj."
        p.update(format="", kapacitet_mb=None, broj_fajlova=None)
    if (p.get("zapisnik_broj") or p.get("zapisnik_datum")) and not p.get("zapisnik_vrsta"):
        greske["zapisnik_vrsta"] = "Izaberite da li je zapisnik o uništenju ili o predaji arhivu."
    if p.get("zapisnik_vrsta") and not (p.get("zapisnik_broj") and p.get("zapisnik_datum")):
        greske["zapisnik_broj"] = "Unesite broj i datum zapisnika."
    if greske:
        raise ValidationError(greske)
    return p


# ---------------------------------------------------------------- upis i izmena

def _brojac():
    """Zaključan brojač (jedan red). Pri prvom upisu kreće od poslednjeg broja ranije knjige."""
    BrojacArhivskeKnjige.objects.get_or_create(pk=1)
    return BrojacArhivskeKnjige.objects.select_for_update().get(pk=1)


def sledeci_broj() -> int:
    poslednji = BrojacArhivskeKnjige.objects.filter(pk=1).values_list("poslednji_broj", flat=True).first() or 0
    return max(poslednji, Stvaralac.podaci().poslednji_raniji_broj) + 1


@transaction.atomic
def upisi(*, ko, redni_broj=None, **polja) -> UpisArhivskeKnjige:
    """Novi red arhivske knjige. Bez `redni_broj` dobija sledeći broj; sa njim se prepisuje raniji upis (samo broj do
    poslednjeg broja ranije knjige, koji još nije upisan)."""
    nepoznata = set(polja) - set(POLJA)
    if nepoznata:
        raise ValidationError(f"Nepoznata polja: {', '.join(sorted(nepoznata))}.")
    _dopuni_iz_kategorije(polja)
    polja = proveri(polja)
    brojac = _brojac()
    stvaralac = Stvaralac.podaci()
    if redni_broj:
        if redni_broj > stvaralac.poslednji_raniji_broj:
            raise ValidationError({"redni_broj": (
                f"Svoj broj dobijaju samo raniji upisi (do {stvaralac.poslednji_raniji_broj}). "
                "Novi upis dobija sledeći broj sam.")})
        if U.objects.filter(redni_broj=redni_broj).exists():
            raise ValidationError({"redni_broj": f"Redni broj {redni_broj} je već upisan."})
        broj = redni_broj
    else:
        broj = max(brojac.poslednji_broj, stvaralac.poslednji_raniji_broj) + 1
        brojac.poslednji_broj = broj
        brojac.save(update_fields=["poslednji_broj"])
    return U.objects.create(redni_broj=broj, kreirao=ko, izmenio=ko, **polja)


@transaction.atomic
def izmeni(upis, *, ko, **polja) -> UpisArhivskeKnjige:
    """Izmena rubrika (redni broj se ne menja). Upis zapisnika o uništenju ili predaji ide ovde (rubrika 10)."""
    nepoznata = set(polja) - set(POLJA)
    if nepoznata:
        raise ValidationError(f"Nepoznata polja: {', '.join(sorted(nepoznata))}.")
    upis = U.objects.select_for_update().get(pk=upis.pk)
    trenutno = {k: getattr(upis, k) for k in POLJA}
    trenutno.update(polja)
    for kljuc, vrednost in proveri(trenutno).items():
        setattr(upis, kljuc, vrednost)
    upis.izmenio = ko
    upis.save()
    return upis


@transaction.atomic
def sacuvaj_stvaraoca(stvaralac, *, ko):
    """Podaci o stvaraocu. Poslednji broj ranije knjige menja se samo dok aplikacija nije dala nijedan broj, i ne
    ispod već prepisanih ranijih upisa."""
    stari = Stvaralac.objects.filter(pk=stvaralac.pk).values_list("poslednji_raniji_broj", flat=True).first()
    novi = stvaralac.poslednji_raniji_broj
    if stari is not None and novi != stari:
        brojac = _brojac()
        if brojac.poslednji_broj > stari:
            raise ValidationError({"poslednji_raniji_broj": (
                f"Aplikacija je već dala brojeve od {stari + 1} do {brojac.poslednji_broj}; poslednji broj ranije "
                "knjige se više ne menja.")})
        if U.objects.filter(redni_broj__gt=novi).exists():
            raise ValidationError({"poslednji_raniji_broj": (
                "Već su prepisani raniji upisi sa većim brojem; poslednji broj ne može biti manji od njih.")})
    stvaralac.izmenio = ko
    stvaralac.save()
    return stvaralac


# ---------------------------------------------------------------- filteri

def _poslednja_godina():
    return Coalesce(F("godina_do"), F("godina_od"))


def za_godinu(qs, godina):
    """Upisi čiji period nastanka obuhvata godinu (prepis za prethodnu godinu)."""
    return qs.annotate(_do=_poslednja_godina()).filter(godina_od__lte=godina, _do__gte=godina)


def po_statusu(qs, status, godina=None):
    """Filteri kao u Kancelarku. Rok ističe po isteku `rok_godina` od godine nastanka (poslednje godine perioda):
    materijal iz 2020. sa rokom 5 godina spreman je za izlučivanje od 2026. Trajni materijal se predaje arhivu
    posle 30 godina. Upis sa zapisnikom nije više ni spreman ni za predaju."""
    godina = godina or timezone.localdate().year
    bez_zapisnika = Q(zapisnik_vrsta="")
    if status == "izlucivanje":
        return (qs.annotate(_istek=_poslednja_godina() + F("rok_godina"))
                .filter(bez_zapisnika, trajno=False, rok_godina__isnull=False, _istek__lt=godina))
    if status == "predaja":
        return (qs.annotate(_istek=_poslednja_godina() + GODINA_DO_PREDAJE)
                .filter(bez_zapisnika, trajno=True, _istek__lt=godina))
    if status == "predato":
        return qs.filter(zapisnik_vrsta=U.Zapisnik.PREDAJA)
    if status == "unisteno":
        return qs.filter(zapisnik_vrsta=U.Zapisnik.UNISTENJE)
    return qs


# ---------------------------------------------------------------- izvoz

def izvoz_xlsx(upisi_) -> bytes:
    """Excel sa 11 rubrika obrasca AK (red sa nazivima i red sa brojevima rubrika)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Arhivska knjiga"
    ws.append(list(RUBRIKE))
    ws.append(list(range(1, len(RUBRIKE) + 1)))
    for red in (1, 2):
        for celija in ws[red]:
            celija.font = Font(bold=True)
            celija.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    sirine = [10, 12, 12, 50, 14, 18, 22, 22, 34, 22, 30]
    for upis in upisi_:
        vrednosti = rubrike(upis)
        vrednosti[0] = upis.redni_broj
        ws.append(vrednosti)
        for celija in ws[ws.max_row]:
            celija.alignment = Alignment(vertical="top", wrap_text=True)
    for i, sirina in enumerate(sirine, start=1):
        ws.column_dimensions[get_column_letter(i)].width = sirina
    ws.freeze_panes = "A3"
    izlaz = io.BytesIO()
    wb.save(izlaz)
    return izlaz.getvalue()


def _fontovi():
    """TrueType font sa latinicom i ćirilicom (Arial iz Windowsa; `ARHIVA_PDF_FONT` za drugi)."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    if "ArhivaFont" in pdfmetrics.getRegisteredFontNames():
        return "ArhivaFont", "ArhivaFontBold"
    obican = getattr(settings, "ARHIVA_PDF_FONT", r"C:\Windows\Fonts\arial.ttf")
    podebljan = getattr(settings, "ARHIVA_PDF_FONT_BOLD", r"C:\Windows\Fonts\arialbd.ttf")
    try:
        pdfmetrics.registerFont(TTFont("ArhivaFont", obican))
        pdfmetrics.registerFont(TTFont("ArhivaFontBold", podebljan))
    except Exception as exc:  # noqa: BLE001 — poruka korisniku umesto 500
        raise ValidationError(f"PDF prepis traži font sa ćirilicom i latinicom ({obican}): {exc}") from exc
    return "ArhivaFont", "ArhivaFontBold"


def prepis_pdf(upisi_, *, godina=None, stvaralac=None) -> bytes:
    """PDF prepis arhivske knjige po obrascu AK: zaglavlje stvaraoca, 11 numerisanih rubrika, mesto za potpis."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from xml.sax.saxutils import escape

    font, font_b = _fontovi()
    stvaralac = stvaralac or Stvaralac.podaci()
    celija = ParagraphStyle("celija", fontName=font, fontSize=7.5, leading=9)
    zaglavlje_kol = ParagraphStyle("zaglavlje", parent=celija, fontName=font_b, alignment=1)
    naslov = ParagraphStyle("naslov", fontName=font_b, fontSize=13, leading=16, alignment=1, spaceAfter=2 * mm)
    obican = ParagraphStyle("obican", fontName=font, fontSize=9, leading=12)

    def p(tekst, stil=celija):
        return Paragraph(escape(tekst or "").replace("\n", "<br/>"), stil)

    sirine = [11, 19, 14, 52, 22, 20, 25, 26, 36, 24, 24]  # mm, zbir 273 = A4 položeno bez margina
    podaci = [[p(r, zaglavlje_kol) for r in RUBRIKE], [p(str(i), zaglavlje_kol) for i in range(1, 12)]]
    for upis in upisi_:
        podaci.append([p(v) for v in rubrike(upis)])
    if len(podaci) == 2:
        podaci.append([p("Nema upisa.")] + [p("")] * 10)
    tabela = Table(podaci, colWidths=[s * mm for s in sirine], repeatRows=2)
    tabela.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("BACKGROUND", (0, 0), (-1, 1), colors.HexColor("#e8eef4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]))

    identitet = [f"Stvaralac i imalac: {stvaralac.naziv}"]
    if stvaralac.sediste:
        identitet.append(f"Sedište: {stvaralac.sediste}")
    brojevi = [f"{oznaka}: {vrednost}" for oznaka, vrednost in (
        ("Matični broj", stvaralac.maticni_broj), ("PIB", stvaralac.pib), ("JBKJS", stvaralac.jbkjs)) if vrednost]
    if brojevi:
        identitet.append(" · ".join(brojevi))
    elementi = [p(red, obican) for red in identitet]
    elementi += [Spacer(1, 3 * mm),
                 p("PREPIS ARHIVSKE KNJIGE" + (f" ZA {godina}. GODINU" if godina else ""), naslov)]
    if stvaralac.nadlezni_arhiv:
        elementi.append(p(f"Dostavlja se: {stvaralac.nadlezni_arhiv}", obican))
    elementi += [Spacer(1, 3 * mm), tabela, Spacer(1, 10 * mm)]
    potpis = Table([
        [p("U ____________________, dana ______________", obican), p("M.P.", obican),
         p("Ovlašćeno lice", obican)],
        [p("", obican), p("", obican), p("______________________________", obican)],
        [p("", obican), p("", obican), p(stvaralac.ovlasceno_lice, obican)],
    ], colWidths=[110 * mm, 40 * mm, 90 * mm])
    potpis.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    elementi.append(potpis)

    def podnozje(canvas, doc):
        canvas.saveState()
        canvas.setFont(font, 7.5)
        canvas.drawString(12 * mm, 7 * mm, f"{stvaralac.naziv} · prepis arhivske knjige"
                                           + (f" za {godina}." if godina else ""))
        canvas.drawRightString(landscape(A4)[0] - 12 * mm, 7 * mm, f"Strana {doc.page}")
        canvas.restoreState()

    izlaz = io.BytesIO()
    doc = SimpleDocTemplate(izlaz, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=12 * mm, bottomMargin=14 * mm,
                            title="Prepis arhivske knjige" + (f" za {godina}." if godina else ""),
                            author=stvaralac.naziv)
    doc.build(elementi, onFirstPage=podnozje, onLaterPages=podnozje)
    return izlaz.getvalue()
