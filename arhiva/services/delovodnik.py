"""Delovodnik: dodela delovodnog broja, podbroj, storno, zaključenje knjige.

Broj daje samo ovaj servis. Brojač knjige se zaključava (`select_for_update`, na SQL Serveru
UPDLOCK), pa dva istovremena zavođenja ne mogu dobiti isti broj; unique ograničenje na
(knjiga, osnovni broj) je druga linija zaštite. Ne koristi se `MAX()+1`.

Format broja dolazi iz podešavanja (`ARHIVA_FORMAT_BROJA`, `ARHIVA_FORMAT_PODBROJA`) jer je
to još otvorena odluka (plan, O-1). Podrazumevano `{centar}-{broj}` i `{osnovni}/{podbroj}`,
kao brojevi zahteva u Kadrovima (`43-15238`, `43-15238/2`).
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from arhiva.models import Akt, BrojacKnjige, EvidencionaKnjiga, Predmet, Smer

FORMAT_BROJA = "{centar}-{broj}"
FORMAT_PODBROJA = "{osnovni}/{podbroj}"


def formatiraj_broj(centar, broj):
    sablon = getattr(settings, "ARHIVA_FORMAT_BROJA", FORMAT_BROJA)
    centar = str(centar or "").strip()
    if not centar:
        return str(broj)
    return sablon.format(centar=centar, broj=broj)


def formatiraj_podbroj(osnovni, podbroj):
    if podbroj <= 1:
        return osnovni
    return getattr(settings, "ARHIVA_FORMAT_PODBROJA", FORMAT_PODBROJA).format(osnovni=osnovni, podbroj=podbroj)


def oznaka_centra(cvor):
    """Oznaka centra za čvor registra: centar daje svoju šifru, OJ šifru nadređenog centra."""
    from organizacija.models import OrgNode, OrgNodeVersion

    verzija = OrgNodeVersion.objects.filter(node=cvor, valid_to__isnull=True).select_related("parent").first()
    if verzija is None:
        raise ValidationError("Organizaciona jedinica nema važeću verziju u registru.")
    if cvor.level == OrgNode.LEVEL_CENTER:
        return verzija.full_code
    if cvor.level == OrgNode.LEVEL_UNIT and verzija.parent_id:
        roditelj = OrgNodeVersion.objects.filter(node_id=verzija.parent_id, valid_to__isnull=True).first()
        if roditelj:
            return roditelj.full_code
    raise ValidationError("Predmet se zavodi na centar ili organizacionu jedinicu, ne na šifru posla.")


def sifra_cvora(cvor):
    """Šifra čvora registra (važeća verzija) — kako se OJ prikazuje u knjizi, npr. `43` ili `431`."""
    from organizacija.models import OrgNodeVersion

    verzija = OrgNodeVersion.objects.filter(node=cvor, valid_to__isnull=True).only("full_code").first()
    return verzija.full_code if verzija else ""


def knjiga_za(godina, vrsta=EvidencionaKnjiga.Vrsta.DELOVODNIK):
    knjiga, _ = EvidencionaKnjiga.objects.get_or_create(
        vrsta=vrsta, godina=godina, oznaka="",
        defaults={"naziv": f"{EvidencionaKnjiga.Vrsta(vrsta).label} {godina}"})
    return knjiga


def smer_iz_firmi(prijem, slanje):
    """Kao u Kancelarku: „Slanje” popunjeno → izlazni; „Prijem” sa nazivom firme → ulazni; inače interni.

    Broj u „Prijemu” je oznaka OJ (interni akt), ne firma."""
    prijem, slanje = (prijem or "").strip(), (slanje or "").strip()
    if slanje:
        return Smer.IZLAZNI
    if prijem and not prijem.isdigit():
        return Smer.ULAZNI
    return Smer.INTERNI


def zabelezi(predmet, radnja, opis="", ko=None):
    from arhiva.models import IstorijaUpisa

    return IstorijaUpisa.objects.create(predmet=predmet, radnja=radnja, opis=opis[:4000], ko=ko)


def _knjiga_za_upis(knjiga, datum):
    if knjiga is None:
        knjiga = knjiga_za(datum.year)
    if knjiga.vrsta != EvidencionaKnjiga.Vrsta.DELOVODNIK:
        raise ValidationError("Upis se zavodi u knjigu dokumenata (delovodnik).")
    if knjiga.zakljucena:
        raise ValidationError(f"{knjiga} je zaključen. Upis nije moguć.")
    if knjiga.istorijska:
        raise ValidationError(f"{knjiga} je uvezen iz ranijeg programa i služi samo za čitanje.")
    if knjiga.godina != datum.year:
        raise ValidationError(f"Datum zavođenja mora biti u {knjiga.godina}. godini ({knjiga}).")
    return knjiga


def _proveri_izmenu(predmet):
    if predmet.knjiga.istorijska:
        raise ValidationError(f"{predmet.knjiga} je uvezen iz ranijeg programa i služi samo za čitanje.")
    if predmet.knjiga.zakljucena:
        raise ValidationError(f"{predmet.knjiga} je zaključen.")


@transaction.atomic
def zavedi(*, datum, naslov, glavna_oj, zaveo, smer=None, knjiga=None, glavni_fajl=None, prilozi=(), **polja):
    """Zavodi novi upis sa osnovnim aktom (podbroj 1) i vraća ga.

    Bez `knjiga` zavodi u delovodnik godine iz datuma (zavođenje iz drugih modula). Smer se, ako nije dat,
    izvodi iz polja „Prijem” i „Slanje”. Firme se pamte u Adresaru; fajlovi idu u skladište Arhive."""
    from arhiva.services import adresar, prilozi as servis_priloga

    if not (naslov or "").strip():
        raise ValidationError("Unesite predmet (sadržaj akta).")
    knjiga = _knjiga_za_upis(knjiga, datum)
    centar = oznaka_centra(glavna_oj)
    dodatne = polja.pop("dodatne_oj", None)
    korespondent = (polja.get("korespondent") or "").strip()
    if smer is None:  # bez firmi (npr. zavođenje iz drugih modula sa korespondentom) — ulazni, kao do sada
        ima_firmu = (polja.get("prijem_firma") or "").strip() or (polja.get("slanje_firma") or "").strip()
        smer = smer_iz_firmi(polja.get("prijem_firma"), polja.get("slanje_firma")) if ima_firmu else (
            Smer.ULAZNI if korespondent else Smer.INTERNI)
    if korespondent and smer == Smer.ULAZNI:
        polja.setdefault("prijem_firma", korespondent)
    elif korespondent and smer == Smer.IZLAZNI:
        polja.setdefault("slanje_firma", korespondent)
    for kljuc in ("prijem_firma", "slanje_firma"):
        polja[kljuc] = " ".join((polja.get(kljuc) or "").split())
    if not korespondent:
        polja["korespondent"] = polja["slanje_firma"] or polja["prijem_firma"]
    polja.setdefault("oj_tekst", sifra_cvora(glavna_oj))
    BrojacKnjige.objects.get_or_create(knjiga=knjiga)
    brojac = BrojacKnjige.objects.select_for_update().get(knjiga=knjiga)
    brojac.poslednji_broj += 1
    brojac.save(update_fields=["poslednji_broj"])
    predmet = Predmet.objects.create(
        knjiga=knjiga, osnovni_broj=brojac.poslednji_broj, delovodni_broj=formatiraj_broj(centar, brojac.poslednji_broj),
        datum_zavodjenja=datum, naslov=naslov.strip(), smer=smer, glavna_oj=glavna_oj, oznaka_centra=centar,
        zaveo=zaveo, **polja)
    if dodatne:
        predmet.dodatne_oj.set(dodatne)
    Akt.objects.create(predmet=predmet, podbroj=1, delovodni_broj=predmet.delovodni_broj, datum=datum,
                       opis=predmet.naslov, smer=smer, zaveo=zaveo)
    for naziv in (predmet.prijem_firma, predmet.slanje_firma):
        adresar.zapamti(naziv, ko=zaveo)
    zabelezi(predmet, "zaveden", f"Zaveden pod brojem {predmet.delovodni_broj} u {knjiga}.", zaveo)
    servis_priloga.dodaj_sve(predmet, glavni_fajl=glavni_fajl, prilozi=prilozi, ko=zaveo)
    return predmet


IZMENJIVA_POLJA = {
    "naslov": "Predmet",
    "prijem_firma": "Prijem dokumenta/Firma",
    "slanje_firma": "Slanje dokumenta/Firma",
    "kategorija": "Kategorija",
    "napomena": "Napomena",
}


@transaction.atomic
def izmeni(predmet, *, ko, **polja):
    """Izmena upisa (samo arhivar, O-11). Broj, datum i OJ se ne menjaju — pogrešan broj ili OJ ispravlja se
    stornom i novim upisom. Svaka izmena se upisuje u istoriju (staro → novo)."""
    from arhiva.services import adresar

    predmet = Predmet.objects.select_for_update().select_related("knjiga", "kategorija").get(pk=predmet.pk)
    _proveri_izmenu(predmet)
    if predmet.storniran:
        raise ValidationError("Predmet je storniran i ne menja se.")
    nepoznata = set(polja) - set(IZMENJIVA_POLJA)
    if nepoznata:
        raise ValidationError(f"Ova polja se ne menjaju: {', '.join(sorted(nepoznata))}.")
    if "naslov" in polja and not (polja["naslov"] or "").strip():
        raise ValidationError("Unesite predmet (sadržaj akta).")
    promene = []
    for kljuc, nova in polja.items():
        if isinstance(nova, str):
            nova = " ".join(nova.split()) if kljuc != "napomena" else nova.strip()
        stara = getattr(predmet, kljuc)
        if stara != nova:
            promene.append(f"{IZMENJIVA_POLJA[kljuc]}: „{stara or '—'}” → „{nova or '—'}”")
            setattr(predmet, kljuc, nova)
    if not promene:
        return predmet, []
    predmet.smer = smer_iz_firmi(predmet.prijem_firma, predmet.slanje_firma)
    predmet.korespondent = (predmet.slanje_firma or predmet.prijem_firma)[:255]
    predmet.save()
    if "naslov" in polja:
        Akt.objects.filter(predmet=predmet, podbroj=1).update(opis=predmet.naslov, smer=predmet.smer)
    for naziv in (predmet.prijem_firma, predmet.slanje_firma):
        adresar.zapamti(naziv, ko=ko)
    zabelezi(predmet, "izmena", "\n".join(promene), ko)
    return predmet, promene


@transaction.atomic
def dodaj_podbroj(predmet, *, datum, opis, zaveo, smer=None, fajl=None):
    """Novi akt u postojećem predmetu (odgovor, dopis). Predmet se zaključava dok se računa podbroj."""
    from arhiva.services import prilozi as servis_priloga

    predmet = Predmet.objects.select_for_update().select_related("knjiga").get(pk=predmet.pk)
    if predmet.storniran:
        raise ValidationError("Predmet je storniran. U njega se ne upisuju novi akti.")
    _proveri_izmenu(predmet)
    if not (opis or "").strip():
        raise ValidationError("Unesite opis akta.")
    podbroj = (predmet.akti.aggregate(n=Max("podbroj"))["n"] or 0) + 1
    akt = Akt.objects.create(predmet=predmet, podbroj=podbroj,
                             delovodni_broj=formatiraj_podbroj(predmet.delovodni_broj, podbroj),
                             datum=datum, opis=opis.strip(), smer=smer or predmet.smer, zaveo=zaveo)
    zabelezi(predmet, "podbroj", f"Akt {akt.delovodni_broj}: {akt.opis}", zaveo)
    if fajl:
        servis_priloga.dodaj(predmet, fajl, ko=zaveo, akt=akt)
    return akt


@transaction.atomic
def storniraj(predmet, *, razlog, ko):
    """Pogrešan upis se ne briše: broj ostaje, upisuje se razlog."""
    predmet = Predmet.objects.select_for_update().select_related("knjiga").get(pk=predmet.pk)
    if predmet.knjiga.istorijska:
        raise ValidationError(f"{predmet.knjiga} je uvezen iz ranijeg programa i služi samo za čitanje.")
    if predmet.storniran:
        raise ValidationError("Predmet je već storniran.")
    if not (razlog or "").strip():
        raise ValidationError("Unesite razlog storna.")
    predmet.status = Predmet.Status.STORNIRAN
    predmet.razlog_storna = razlog.strip()
    predmet.stornirao, predmet.stornirano_at = ko, timezone.now()
    predmet.save(update_fields=["status", "razlog_storna", "stornirao", "stornirano_at"])
    zabelezi(predmet, "storno", predmet.razlog_storna, ko)
    return predmet


@transaction.atomic
def nova_knjiga(*, godina, ko, naziv="", oznaka="", probna=False):
    """Nova knjiga dokumenata (Kancelarko: Knjige dokumenata „+”). Probna knjiga je za probni rad i ima oznaku."""
    oznaka = (oznaka or "").strip().upper()
    if probna and not oznaka:
        oznaka = "PROBA"
    if not probna and oznaka:
        raise ValidationError("Delovodnik Instituta je jedan za godinu i nema oznaku; oznaka je samo za probnu knjigu.")
    if EvidencionaKnjiga.objects.filter(vrsta=EvidencionaKnjiga.Vrsta.DELOVODNIK, godina=godina, oznaka=oznaka).exists():
        raise ValidationError("Knjiga za tu godinu" + (f" sa oznakom {oznaka}" if oznaka else "") + " već postoji.")
    naziv = (naziv or "").strip() or (f"Probna knjiga {godina}" if probna else f"Delovodnik {godina}")
    knjiga = EvidencionaKnjiga.objects.create(vrsta=EvidencionaKnjiga.Vrsta.DELOVODNIK, godina=godina, oznaka=oznaka,
                                              naziv=naziv, probna=probna)
    BrojacKnjige.objects.create(knjiga=knjiga)
    return knjiga


@transaction.atomic
def zakljuci_knjigu(knjiga, *, ko, zabeleska=""):
    """Zaključenje službenom zabeleškom: upisuje broj akata; posle toga knjiga je samo za čitanje."""
    knjiga = EvidencionaKnjiga.objects.select_for_update().get(pk=knjiga.pk)
    if knjiga.zakljucena:
        raise ValidationError("Knjiga je već zaključena.")
    broj = knjiga.predmeti.count()
    knjiga.status = EvidencionaKnjiga.Status.ZAKLJUCENA
    knjiga.zakljucena_at, knjiga.zakljucio = timezone.now(), ko
    knjiga.broj_akata_pri_zakljucenju = broj
    knjiga.zabeleska = zabeleska.strip() or (
        f"Zaključeno sa {broj} upisa, poslednji osnovni broj {getattr(getattr(knjiga, 'brojac', None), 'poslednji_broj', 0)}.")
    knjiga.save(update_fields=["status", "zakljucena_at", "zakljucio", "broj_akata_pri_zakljucenju", "zabeleska"])
    return knjiga
