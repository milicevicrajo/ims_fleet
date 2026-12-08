"""Uvoz delovodnika iz Kancelarka i izvoz u istom obliku.

Ulaz je izvoz knjige dokumenata iz Kancelarka (`delovodnik_info.xlsx`, list „Worksheet”, 7 kolona). Pravila (plan,
odeljak 1.00):

- knjiga se određuje po godini iz datuma; svi upisi u fajlu moraju biti iz iste godine;
- upis se prepoznaje po broju: ponovni uvoz dopunjuje i menja, **ništa ne briše**; tekst ostaje kako je upisan;
- smer: „Slanje” popunjeno → izlazni; inače „Prijem” sa nazivom firme → ulazni; inače (prazno ili broj OJ) → interni;
- OJ: šifra centra ili OJ koja postoji u registru vezuje se za registar (`20`/`30` za centre 2/3); ostalo (`41/43`, `43ПЦ`, prazno) ostaje kao
  tekst i ide u izveštaj;
- prazan red (broj bez ijednog podatka) uvozi se kao prazan upis, da niz ostane ceo;
- uvezena knjiga je `istorijska` (samo za čitanje); brojač se postavlja na najveći broj, da aplikacija pri prelasku
  nastavi niz.

`izvoz_xlsx()` pravi fajl sa istim kolonama i vrednostima kao izvoz iz Kancelarka (provera uvoza)."""

import datetime
import io
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from arhiva.models import Akt, BrojacKnjige, EvidencionaKnjiga, Predmet, Smer
from arhiva.pretraga import tekst_pretrage
from arhiva.services.delovodnik import formatiraj_broj, knjiga_za, zakljuci_knjigu

KOLONE = (
    "Nazivi glavnih fajlova",
    "Broj Podbroj",
    "Predmet",
    "Datum zavođenja u knjigu dokumenata",
    "Slanje dokumenta/Firma",
    "Prijem dokumenta/Firma",
    "Organizaciona Jedinica",
)
LIST = "Worksheet"
NAZIV_FAJLA = "delovodnik_info.xlsx"
FORMAT_DATUMA = "%d.%m.%Y"
PAKET = 60  # SQL Server prima najviše 2100 parametara u upitu (upis ima 26 kolona)

_BROJ = re.compile(r"[1-9]\d*|0")
POLJA_UPISA = ("naslov", "datum_zavodjenja", "prijem_firma", "slanje_firma", "oj_tekst", "smer", "korespondent",
               "glavna_oj_id", "oznaka_centra", "delovodni_broj", "napomena")


@dataclass
class Red:
    broj: int
    naslov: str
    datum: datetime.date | None
    slanje: str
    prijem: str
    oj: str
    fajl: str = ""

    @property
    def prazan(self):
        return not (self.naslov or self.datum or self.slanje or self.prijem or self.oj)


@dataclass
class Izvestaj:
    fajl: str = ""
    godina: int | None = None
    redova: int = 0
    novih: int = 0
    izmenjenih: int = 0
    istih: int = 0
    prazni: list = field(default_factory=list)
    praznine: list = field(default_factory=list)
    nepravilne_oj: Counter = field(default_factory=Counter)
    oj_van_registra: Counter = field(default_factory=Counter)
    oba_polja: int = 0
    nijedno_polje: int = 0
    interni_prijem_oj: int = 0
    po_smeru: Counter = field(default_factory=Counter)
    prvi_broj: int | None = None
    poslednji_broj: int | None = None
    zakljucena: bool = False
    probno: bool = False

    def linije(self):
        smer = ", ".join(f"{Smer(k).label.lower()} {v}" for k, v in sorted(self.po_smeru.items()))
        linije = [
            f"{self.fajl}: delovodnik {self.godina}, {self.redova} upisa (brojevi {self.prvi_broj}–{self.poslednji_broj}).",
            f"Novih {self.novih}, izmenjenih {self.izmenjenih}, istih {self.istih}. Smer: {smer}.",
            f"Oba polja firme: {self.oba_polja}; nijedno: {self.nijedno_polje}; „Prijem” je broj OJ (interni): "
            f"{self.interni_prijem_oj}.",
        ]
        if self.praznine:
            linije.append(f"Praznine u nizu: {_opsezi(self.praznine)}")
        if self.prazni:
            linije.append(f"Prazni redovi (uvezeni kao prazan upis): {', '.join(map(str, self.prazni))}")
        if self.nepravilne_oj:
            linije.append("OJ upisana nepravilno (ostaje kao tekst): " + _brojanje(self.nepravilne_oj))
        if self.oj_van_registra:
            linije.append("Šifra OJ koje nema u registru: " + _brojanje(self.oj_van_registra))
        if self.zakljucena:
            linije.append("Knjiga je zaključena.")
        if self.probno:
            linije.append("Probni uvoz — ništa nije upisano.")
        return linije


def _brojanje(brojac):
    return ", ".join(f"{k or '(prazno)'} ×{v}" for k, v in brojac.most_common())


def _opsezi(brojevi):
    delovi, brojevi = [], sorted(brojevi)
    pocetak = prethodni = brojevi[0]
    for b in brojevi[1:] + [None]:
        if b is not None and b == prethodni + 1:
            prethodni = b
            continue
        delovi.append(str(pocetak) if pocetak == prethodni else f"{pocetak}–{prethodni}")
        if b is not None:
            pocetak = prethodni = b
    return ", ".join(delovi)


def _tekst(vrednost):
    if vrednost is None:
        return ""
    if isinstance(vrednost, float) and vrednost.is_integer():
        vrednost = int(vrednost)
    return str(vrednost).strip()


def _datum(vrednost, broj):
    if vrednost in (None, ""):
        return None
    if isinstance(vrednost, datetime.datetime):
        return vrednost.date()
    if isinstance(vrednost, datetime.date):
        return vrednost
    try:
        return datetime.datetime.strptime(str(vrednost).strip(), FORMAT_DATUMA).date()
    except ValueError:
        raise ValidationError(f"Broj {broj}: datum „{vrednost}” nije u obliku dd.mm.gggg.")


def procitaj(putanja) -> list[Red]:
    """Čita izvoz iz Kancelarka. Proverava zaglavlje, brojeve i datume; ne dira bazu."""
    from openpyxl import load_workbook

    knjiga = load_workbook(putanja, read_only=True, data_only=True)
    try:
        list_ = knjiga[LIST] if LIST in knjiga.sheetnames else knjiga.worksheets[0]
        redovi = list_.iter_rows(values_only=True)
        zaglavlje = tuple(_tekst(v) for v in next(redovi, ()))[:len(KOLONE)]
        if zaglavlje != KOLONE:
            raise ValidationError(f"Fajl nije izvoz knjige dokumenata iz Kancelarka. Očekivane kolone: {', '.join(KOLONE)}.")
        rezultat, vidjeni = [], set()
        for i, vrednosti in enumerate(redovi, start=2):
            vrednosti = tuple(vrednosti) + (None,) * (len(KOLONE) - len(vrednosti))
            if all(v in (None, "") for v in vrednosti):
                continue
            broj = vrednosti[1]
            if isinstance(broj, float) and broj.is_integer():
                broj = int(broj)
            if isinstance(broj, str) and _BROJ.fullmatch(broj.strip()):
                broj = int(broj)
            if not isinstance(broj, int) or broj < 1:
                raise ValidationError(f"Red {i}: broj „{vrednosti[1]}” nije redni broj.")
            if broj in vidjeni:
                raise ValidationError(f"Red {i}: broj {broj} se ponavlja.")
            vidjeni.add(broj)
            rezultat.append(Red(broj=broj, fajl=_tekst(vrednosti[0]), naslov=_tekst(vrednosti[2]),
                                datum=_datum(vrednosti[3], broj), slanje=_tekst(vrednosti[4]),
                                prijem=_tekst(vrednosti[5]), oj=_tekst(vrednosti[6])))
    finally:
        knjiga.close()
    if not rezultat:
        raise ValidationError("Fajl nema nijedan upis.")
    rezultat.sort(key=lambda r: r.broj)
    return rezultat


def smer_reda(red):
    if red.slanje:
        return Smer.IZLAZNI
    if red.prijem and not _BROJ.fullmatch(red.prijem):
        return Smer.ULAZNI
    return Smer.INTERNI


def _cvorovi_registra(sifre):
    """Šifra → čvor (centar ili OJ) sa važećom verzijom; šifra koja se javlja više puta se ne vezuje.

    Kancelarko poslovni i naučni blok vodi kao `20` i `30` (kao knjiženja), a u registru su centri `2` i `3`
    (`OZNAKA_CENTRA_IZ_KNJIZENJA`; odlučeno 08.12.2026.). Vezuje se za centar; oznaka i broj ostaju kako su upisani."""
    from organizacija.models import OrgNode, OrgNodeVersion
    from organizacija.services.classification import OZNAKA_CENTRA_IZ_KNJIZENJA

    u_registru = {s: OZNAKA_CENTRA_IZ_KNJIZENJA.get(s, s) for s in sifre}
    nadjeno = {}
    for sifra, node_id in (OrgNodeVersion.objects
                           .filter(valid_to__isnull=True, full_code__in=set(u_registru.values()),
                                   node__level__in=[OrgNode.LEVEL_CENTER, OrgNode.LEVEL_UNIT])
                           .values_list("full_code", "node_id")):
        nadjeno.setdefault(sifra, set()).add(node_id)
    jedinstveni = {s: next(iter(ids)) for s, ids in nadjeno.items() if len(ids) == 1}
    return {s: jedinstveni[r] for s, r in u_registru.items() if r in jedinstveni}


def _godina(redovi):
    godine = Counter(r.datum.year for r in redovi if r.datum)
    if not godine:
        raise ValidationError("Nijedan upis nema datum zavođenja.")
    if len(godine) > 1:
        raise ValidationError("U fajlu su upisi iz više godina ("
                              + ", ".join(f"{g}: {n}" for g, n in sorted(godine.items()))
                              + "). Knjiga dokumenata je jedna godina — izvezite svaku knjigu posebno.")
    return next(iter(godine))


@transaction.atomic
def uvezi(putanja, *, ko=None, zakljuci=False, dry_run=False) -> Izvestaj:
    """Uvozi (ili dopunjuje) knjigu za godinu iz fajla. Vraća izveštaj; uz `dry_run` ništa ne ostaje upisano."""
    putanja = Path(putanja)
    redovi = procitaj(putanja)
    godina = _godina(redovi)
    izvestaj = Izvestaj(fajl=putanja.name, godina=godina, redova=len(redovi), probno=dry_run,
                        prvi_broj=redovi[0].broj, poslednji_broj=redovi[-1].broj)
    brojevi = {r.broj for r in redovi}
    izvestaj.praznine = [b for b in range(1, redovi[-1].broj + 1) if b not in brojevi]

    knjiga = knjiga_za(godina)
    knjiga = EvidencionaKnjiga.objects.select_for_update().get(pk=knjiga.pk)
    if knjiga.zakljucena:
        raise ValidationError(f"Delovodnik {godina} je zaključen. Uvoz u zaključenu knjigu nije moguć.")
    iz_aplikacije = knjiga.predmeti.exclude(izvor=Predmet.Izvor.KANCELARKO).count()
    if iz_aplikacije:
        raise ValidationError(f"U delovodnik {godina} je u aplikaciji već zavedeno {iz_aplikacije} upisa. Uvoz iz "
                              "Kancelarka bi pomešao dva niza brojeva — prvo odlučite šta sa njima (npr. probna knjiga).")

    registar = _cvorovi_registra({r.oj for r in redovi if _BROJ.fullmatch(r.oj)})
    postojeci = {p.osnovni_broj: p for p in knjiga.predmeti.all()}
    novi, izmenjeni, prethodni_datum = [], [], None
    for red in redovi:
        podaci = _podaci_upisa(red, registar, izvestaj, prethodni_datum)
        prethodni_datum = podaci["datum_zavodjenja"]
        predmet = postojeci.get(red.broj)
        if predmet is None:
            predmet = Predmet(knjiga=knjiga, osnovni_broj=red.broj, izvor=Predmet.Izvor.KANCELARKO,
                              status=Predmet.Status.ZAVEDEN, **podaci)
            predmet.pretraga = tekst_pretrage(predmet)
            novi.append(predmet)
            continue
        if all(getattr(predmet, k) == v for k, v in podaci.items()):
            izvestaj.istih += 1
            continue
        for k, v in podaci.items():
            setattr(predmet, k, v)
        predmet.pretraga = tekst_pretrage(predmet)
        izmenjeni.append(predmet)
    izvestaj.novih, izvestaj.izmenjenih = len(novi), len(izmenjeni)

    Predmet.objects.bulk_create(novi, batch_size=PAKET)
    if izmenjeni:
        Predmet.objects.bulk_update(izmenjeni, [*POLJA_UPISA, "pretraga"], batch_size=PAKET)
    _osnovni_akti(knjiga, bool(novi), izmenjeni)

    brojac, _ = BrojacKnjige.objects.get_or_create(knjiga=knjiga)
    brojac.poslednji_broj = max(brojac.poslednji_broj, redovi[-1].broj)
    brojac.save(update_fields=["poslednji_broj"])
    knjiga.istorijska = True
    knjiga.uvezeno_iz, knjiga.uvezeno_at = putanja.name[:255], timezone.now()
    knjiga.naziv = knjiga.naziv or f"Delovodnik {godina}"
    knjiga.save(update_fields=["istorijska", "uvezeno_iz", "uvezeno_at", "naziv"])
    if zakljuci:
        zakljuci_knjigu(knjiga, ko=ko, zabeleska=(
            f"Delovodnik {godina} uvezen iz programa Kancelarko ({putanja.name}): {len(redovi)} upisa, "
            f"poslednji broj {redovi[-1].broj}. Knjiga je vođena u Kancelarku i zaključena je pri uvozu."))
        izvestaj.zakljucena = True
    if dry_run:
        transaction.set_rollback(True)
    return izvestaj


def _podaci_upisa(red, registar, izvestaj, prethodni_datum):
    smer = smer_reda(red)
    izvestaj.po_smeru[smer] += 1
    if red.prazan:
        izvestaj.prazni.append(red.broj)
    if red.slanje and red.prijem:
        izvestaj.oba_polja += 1
    elif not (red.slanje or red.prijem):
        izvestaj.nijedno_polje += 1
    if red.prijem and _BROJ.fullmatch(red.prijem) and not red.slanje:
        izvestaj.interni_prijem_oj += 1
    cvor_id, oznaka, delovodni_broj = None, "", str(red.broj)
    if _BROJ.fullmatch(red.oj):
        oznaka, delovodni_broj = red.oj, formatiraj_broj(red.oj, red.broj)
        cvor_id = registar.get(red.oj)
        if cvor_id is None:
            izvestaj.oj_van_registra[red.oj] += 1
    elif not red.prazan:
        izvestaj.nepravilne_oj[red.oj] += 1
    napomena = ""
    if red.prazan:
        napomena = "Prazan red u izvozu iz Kancelarka (broj bez podataka). Datum je preuzet od prethodnog upisa."
    elif red.fajl and red.fajl != red.naslov:
        napomena = f"Naziv glavnog fajla u Kancelarku: {red.fajl}"
    datum = red.datum or prethodni_datum
    if datum is None:
        raise ValidationError(f"Broj {red.broj}: nema datuma zavođenja.")
    return {
        "naslov": red.naslov[:500],
        "datum_zavodjenja": datum,
        "prijem_firma": red.prijem[:255],
        "slanje_firma": red.slanje[:255],
        "korespondent": (red.slanje or red.prijem)[:255],
        "oj_tekst": red.oj[:40],
        "smer": smer,
        "glavna_oj_id": cvor_id,
        "oznaka_centra": oznaka[:40],
        "delovodni_broj": delovodni_broj,
        "napomena": napomena,
    }


def _osnovni_akti(knjiga, ima_novih, izmenjeni):
    """Podbroj 1 za svaki upis bez akta; kod izmenjenih se osnovni akt usklađuje sa upisom.

    Bez `IN` liste brojeva — knjiga ima i 16.000 upisa, a SQL Server prima najviše 2100 parametara."""
    if ima_novih:
        akti = [Akt(predmet_id=pk, podbroj=1, delovodni_broj=delovodni, datum=datum, opis=naslov, smer=smer)
                for pk, delovodni, datum, naslov, smer in knjiga.predmeti
                .filter(akti__isnull=True)
                .values_list("pk", "delovodni_broj", "datum_zavodjenja", "naslov", "smer")]
        Akt.objects.bulk_create(akti, batch_size=PAKET)
    if izmenjeni:
        po_predmetu = {p.pk: p for p in izmenjeni}
        akti = [a for a in Akt.objects.filter(predmet__knjiga=knjiga, podbroj=1) if a.predmet_id in po_predmetu]
        for akt in akti:
            p = po_predmetu[akt.predmet_id]
            akt.delovodni_broj, akt.datum, akt.opis, akt.smer = p.delovodni_broj, p.datum_zavodjenja, p.naslov, p.smer
        Akt.objects.bulk_update(akti, ["delovodni_broj", "datum", "opis", "smer"], batch_size=PAKET)


# ------------------------------------------------------------------------------------------------ izvoz

def _vrednost(tekst):
    """Kao Kancelarko: vrednost koja je ceo broj upisuje se kao broj, prazna kao prazna ćelija."""
    if not tekst:
        return None
    return int(tekst) if _BROJ.fullmatch(tekst) else tekst


def redovi_izvoza(predmeti):
    """Redovi u obliku izvoza iz Kancelarka (rastuće po broju)."""
    for p in predmeti:
        prazan = p.izvor == Predmet.Izvor.KANCELARKO and not p.naslov
        yield (
            p.naslov or None,
            p.osnovni_broj,
            p.naslov or None,
            None if prazan else p.datum_zavodjenja.strftime(FORMAT_DATUMA),
            _vrednost(p.slanje_firma),
            _vrednost(p.prijem_firma),
            _vrednost(p.oj_tekst),
        )


def izvoz_xlsx(predmeti) -> bytes:
    """Excel sa istim listom, kolonama i vrednostima kao izvoz knjige dokumenata iz Kancelarka."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    knjiga = Workbook()
    list_ = knjiga.active
    list_.title = LIST
    list_.append(KOLONE)
    for celija in list_[1]:
        celija.font = Font(bold=True)
    duzine = [len(k) for k in KOLONE]
    for red in redovi_izvoza(predmeti):
        list_.append(red)
        for i, v in enumerate(red):
            if v is not None:
                duzine[i] = max(duzine[i], len(str(v)))
    for i, duzina in enumerate(duzine, start=1):
        list_.column_dimensions[get_column_letter(i)].width = round(duzina * 1.19 + 1, 1)
    izlaz = io.BytesIO()
    knjiga.save(izlaz)
    return izlaz.getvalue()


def uporedi(putanja_kancelarko, predmeti) -> list[str]:
    """Razlike između izvoza iz Kancelarka i izvoza iz aplikacije (prazna lista = isti)."""
    from openpyxl import load_workbook

    def redovi(putanja_ili_tok):
        wb = load_workbook(putanja_ili_tok, read_only=True, data_only=True)
        try:
            return [tuple(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
        finally:
            wb.close()

    ocekivano = redovi(putanja_kancelarko)
    dobijeno = redovi(io.BytesIO(izvoz_xlsx(predmeti)))
    razlike = []
    if len(ocekivano) != len(dobijeno):
        razlike.append(f"Broj redova: Kancelarko {len(ocekivano)}, aplikacija {len(dobijeno)}.")
    for i, (a, b) in enumerate(zip(ocekivano, dobijeno), start=1):
        if a != b:
            razlike.append(f"Red {i}: Kancelarko {a!r} ≠ aplikacija {b!r}")
            if len(razlike) > 20:
                break
    return razlike
