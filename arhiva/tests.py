"""Arhiva, faza 1: delovodni broj, podbroj, storno, zaključenje; Lista kategorija; ekrani; obuhvat po registru."""
import datetime
import shutil
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from arhiva.access import predmeti
from arhiva.models import EvidencionaKnjiga, Kategorija, Predmet, VerzijaListe
from arhiva.pretraga import normalizuj
from arhiva.services import delovodnik, kancelarko, lista
from core.models import PermissionCode, Role, RolePermission
from organizacija.models import DodelaUloge, OrgNode, OrgNodeVersion

DAN = datetime.date(2026, 10, 1)


def cvor(nivo, sifra, naziv, roditelj=None):
    node = OrgNode.objects.create(company=1, level=nivo)
    OrgNodeVersion.objects.create(node=node, parent=roditelj, segment=sifra[-2:], full_code=sifra, name=naziv,
                                  valid_from=datetime.date(2020, 1, 1))
    return node


def uloga(slug, *kodovi):
    role = Role.objects.create(name=slug, slug=slug)
    for kod in kodovi:
        RolePermission.objects.create(role=role, permission=PermissionCode.objects.get_or_create(code=kod)[0])
    return role


class RegistarMixin:
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.c43 = cvor(OrgNode.LEVEL_CENTER, "43", "Centar za puteve i geotehniku")
        cls.oj431 = cvor(OrgNode.LEVEL_UNIT, "431", "Laboratorija za geotehniku", cls.c43)
        cls.c41 = cvor(OrgNode.LEVEL_CENTER, "41", "Centar za metale")
        cls.posao = cvor(OrgNode.LEVEL_JOB, "430111", "Stručni nadzor", cls.oj431)
        cls.korisnik = get_user_model().objects.create_user("pisarnica", password="x")

    def zavedi(self, **polja):
        podaci = dict(datum=DAN, naslov="Dopis o ispitivanju", glavna_oj=self.c43, zaveo=self.korisnik,
                      korespondent="Putevi Srbije")
        podaci.update(polja)
        return delovodnik.zavedi(**podaci)


class DelovodnikTests(RegistarMixin, TestCase):
    def test_broj_je_centar_i_redni_broj_u_godini(self):
        prvi, drugi = self.zavedi(), self.zavedi(glavna_oj=self.oj431)
        self.assertEqual((prvi.delovodni_broj, drugi.delovodni_broj), ("43-1", "43-2"))  # OJ daje broj svog centra
        self.assertEqual(self.zavedi(glavna_oj=self.c41).delovodni_broj, "41-3")  # jedan niz za ceo Institut
        self.assertEqual(self.zavedi(datum=datetime.date(2027, 1, 4)).delovodni_broj, "43-1")  # nova godina
        self.assertEqual(prvi.akti.get().delovodni_broj, "43-1")  # osnovni akt nosi broj predmeta

    def test_sifra_posla_se_ne_zavodi(self):
        with self.assertRaises(ValidationError):
            self.zavedi(glavna_oj=self.posao)
        self.assertFalse(Predmet.objects.exists())

    def test_podbroj(self):
        predmet = self.zavedi()
        drugi = delovodnik.dodaj_podbroj(predmet, datum=DAN, opis="Odgovor", zaveo=self.korisnik)
        treci = delovodnik.dodaj_podbroj(predmet, datum=DAN, opis="Dopuna", zaveo=self.korisnik)
        self.assertEqual((drugi.delovodni_broj, treci.delovodni_broj), ("43-1/2", "43-1/3"))
        self.assertEqual(drugi.smer, predmet.smer)

    def test_storno_cuva_broj(self):
        predmet = self.zavedi()
        with self.assertRaises(ValidationError):
            delovodnik.storniraj(predmet, razlog=" ", ko=self.korisnik)
        delovodnik.storniraj(predmet, razlog="Pogrešno zavedeno", ko=self.korisnik)
        predmet.refresh_from_db()
        self.assertEqual((predmet.status, predmet.delovodni_broj), (Predmet.Status.STORNIRAN, "43-1"))
        self.assertEqual(self.zavedi().delovodni_broj, "43-2")  # broj se ne koristi ponovo
        with self.assertRaises(ValidationError):
            delovodnik.dodaj_podbroj(predmet, datum=DAN, opis="x", zaveo=self.korisnik)

    def test_zakljucena_i_istorijska_knjiga_bez_upisa(self):
        self.zavedi()
        knjiga = delovodnik.zakljuci_knjigu(EvidencionaKnjiga.objects.get(godina=2026), ko=self.korisnik)
        self.assertEqual(knjiga.broj_akata_pri_zakljucenju, 1)
        with self.assertRaises(ValidationError):
            self.zavedi()
        EvidencionaKnjiga.objects.create(godina=2024, istorijska=True)
        with self.assertRaises(ValidationError):
            self.zavedi(datum=datetime.date(2024, 5, 5))

    def test_isti_osnovni_broj_odbija_baza(self):
        predmet = self.zavedi()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Predmet.objects.create(knjiga=predmet.knjiga, osnovni_broj=1, delovodni_broj="43-1x", datum_zavodjenja=DAN,
                                   naslov="dupli", glavna_oj=self.c43, oznaka_centra="43")

    @override_settings(ARHIVA_FORMAT_BROJA="{broj}/{centar}", ARHIVA_FORMAT_PODBROJA="{osnovni}-{podbroj}")
    def test_format_iz_podesavanja(self):
        predmet = self.zavedi()
        self.assertEqual(predmet.delovodni_broj, "1/43")
        self.assertEqual(delovodnik.dodaj_podbroj(predmet, datum=DAN, opis="x", zaveo=self.korisnik).delovodni_broj, "1/43-2")

    def test_prazan_predmet(self):
        with self.assertRaises(ValidationError):
            self.zavedi(naslov="  ")


def napravi_docx(putanja, redovi):
    """Minimalan .docx sa jednom tabelom (kao Lista kategorija)."""
    def celija(tekst):
        return f"<w:tc><w:p><w:r><w:t xml:space=\"preserve\">{escape(tekst)}</w:t></w:r></w:p></w:tc>"
    telo = "".join("<w:tr>" + "".join(celija(c) for c in red) + "</w:tr>" for red in redovi)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
           f'wordprocessingml/2006/main"><w:body><w:p/><w:tbl>{telo}</w:tbl></w:body></w:document>')
    with zipfile.ZipFile(putanja, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", xml)


LISTA = [
    ["Redni broj", "Klasifikacione oznake", "Kategorija dokumentarnog materijala", "Rok čuvanja"],
    ["", "20", "Osnivanje i organizacija", ""],
    ["1.", "", "Statut", "Trajno"],
    ["2.", "", "Investicioni krediti", "Trajno"],
    ["3.", "", "Investicioni krediti", "Trajno"],
    ["4.", "", "Projekti dogradnje", "Trajno operativno"],
    ["11.", "", "Investicioni  krediti", "Trajno"],
    ["", "81", "Finansijsko poslovanje", ""],
    ["5.", "", "Knjiga izlaznih računa, Izlazni računi (za obveznike PDV)", "10 godina"],
    ["6.", "", "Izlazni račun", "5 godine"],
    ["7.", "", "Ugovori o zakupu", "1 godina od isteka zakupa"],
    ["8.", "", "Personalni dosijei", "70 godina osim Trajno kod istaknutih ličnosti"],
    ["9.", "", "Zapisi sistema menadžmenta", "3 godine nakon prestanka važenja"],
    ["12.", "", "Akta lica za BZR", "6 godina"],
    ["13.", "", "Akta lica za BZR", "Trajno"],
    ["", "426", "Sertifikacija osoba", ""],
    ["10.", "", "Zapisi sistema menadžmenta", "Trajno"],
]


class ListaTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dir = Path(tempfile.mkdtemp())
        cls.docx = cls.dir / "lista.docx"
        napravi_docx(cls.docx, LISTA)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)
        super().tearDownClass()

    def test_citanje_i_rokovi(self):
        stavke = {s.redni_broj: s for s in lista.procitaj(self.docx)}
        self.assertEqual(len(stavke), 13)
        self.assertEqual((stavke[1].oznaka, stavke[1].grupa), ("20", "Osnivanje i organizacija"))
        self.assertTrue(stavke[1].trajno and not stavke[1].operativno)
        self.assertTrue(stavke[4].trajno and stavke[4].operativno)
        self.assertEqual((stavke[5].rok_godina, stavke[5].pocetak_roka), (10, Kategorija.PocetakRoka.ZAVRSETAK_PREDMETA))
        self.assertEqual((stavke[6].rok_godina, stavke[6].pravopis), (5, True))  # „5 godine”
        self.assertEqual(stavke[7].pocetak_roka, Kategorija.PocetakRoka.PRESTANAK_ZAKUPA)
        self.assertTrue(stavke[8].nejasan_rok)
        self.assertEqual(stavke[9].pocetak_roka, Kategorija.PocetakRoka.PRESTANAK_VAZENJA)

    def test_sporne_stavke_po_vaznosti(self):
        sporne = lista.sporne_stavke(lista.procitaj(self.docx))
        po_vrsti = {s.vrsta: s for s in reversed(sporne)}
        razlicit = [s.redni_brojevi for s in sporne if s.vrsta == "isti_naziv_razlicit_rok"]
        self.assertEqual(sporne[0].vrsta, "isti_naziv_razlicit_rok")  # najvažnije prvo
        self.assertEqual(razlicit, [[9, 10], [12, 13]])  # i između grupa i u istoj grupi
        self.assertEqual(po_vrsti["protivrecan_rok"].redni_brojevi, [5, 6])  # izlazni računi 10 i 5 godina
        self.assertEqual(po_vrsti["duplikat"].redni_brojevi, [2, 3, 11])  # tri ista naziva su jedan red
        self.assertEqual(po_vrsti["neobicna_oznaka"].redni_brojevi, [10])
        self.assertEqual(po_vrsti["nejasan_rok"].redni_brojevi, [8])
        self.assertEqual(po_vrsti["trajno_operativno"].redni_brojevi, [4])
        self.assertEqual(po_vrsti["pravopis_roka"].redni_brojevi, [6])

    def test_uvoz_i_izvestaj(self):
        stavke = lista.procitaj(self.docx)
        verzija = lista.uvezi(stavke, naziv="Lista 2023", datum_donosenja=datetime.date(2023, 3, 10), aktivna=True)
        self.assertEqual((verzija.kategorije.count(), verzija.grupe.count()), (13, 3))
        for rb in (3, 11):
            dup = Kategorija.objects.get(verzija=verzija, redni_broj=rb)
            self.assertEqual((dup.duplikat_od.redni_broj, dup.aktivna), (2, False))  # duplikat se ne nudi
        razlicit = Kategorija.objects.get(verzija=verzija, redni_broj=13)
        self.assertEqual((razlicit.duplikat_od, razlicit.aktivna), (None, True))  # različit rok: odlučuje arhivista
        self.assertEqual(Kategorija.objects.get(verzija=verzija, redni_broj=10).klasifikaciona_oznaka, "426")
        lista.uvezi(stavke, naziv="Lista 2024", aktivna=True)
        self.assertEqual(list(VerzijaListe.objects.filter(aktivna=True).values_list("naziv", flat=True)), ["Lista 2024"])
        izvestaj = self.dir / "sporne.xlsx"
        lista.izvestaj_xlsx(stavke, lista.sporne_stavke(stavke), izvestaj)
        from openpyxl import load_workbook
        knjiga = load_workbook(izvestaj)
        self.assertEqual(knjiga.sheetnames, ["Sporne stavke", "Sve kategorije"])
        self.assertEqual(knjiga["Sporne stavke"]["A3"].value, "Isti naziv, različit rok")
        self.assertEqual(knjiga["Sve kategorije"].max_row, 14)

    def test_komanda_samo_izvestaj_ne_upisuje(self):
        call_command("import_lista_kategorija", str(self.docx), "--samo-izvestaj", "--izvestaj", str(self.dir / "r.xlsx"),
                     stdout=open(self.dir / "izlaz.txt", "w", encoding="utf-8"))
        self.assertFalse(VerzijaListe.objects.exists())
        self.assertTrue((self.dir / "r.xlsx").exists())


class EkraniTests(RegistarMixin, TestCase):
    KODOVI = ("arhiva:delovodnik", "arhiva:pisarnica", "arhiva:predmet_detail", "arhiva:akt_add",
              "arhiva:predmet_storniraj", "arhiva:kategorije")

    def setUp(self):
        self.korisnik.roles.add(uloga("arhiva-pisarnica", *self.KODOVI))
        self.client.force_login(self.korisnik)

    def upis(self, **polja):
        podaci = {"smer": "ulazni", "datum_zavodjenja": "2026-10-01", "naslov": "Zahtev za ispitivanje",
                  "korespondent": "Putevi Srbije", "mesto": "Beograd", "glavna_oj": str(self.oj431.pk)}
        podaci.update(polja)
        return self.client.post(reverse("arhiva:pisarnica"), podaci, follow=True)

    def test_pisarnica_zavodi_i_pamti_oj(self):
        self.assertEqual(self.client.get(reverse("arhiva:pisarnica")).status_code, 200)
        odgovor = self.upis()
        self.assertContains(odgovor, "Zavedeno pod brojem 43-1")
        self.assertEqual(odgovor.context["forma"].initial["glavna_oj"], str(self.oj431.pk))  # sledeći upis, ista OJ
        predmet = Predmet.objects.get()
        self.assertEqual((predmet.korespondent, predmet.zaveo), ("Putevi Srbije", self.korisnik))

    def test_ulazna_posta_trazi_posiljaoca(self):
        odgovor = self.upis(korespondent="")
        self.assertEqual(odgovor.status_code, 400)
        self.assertFalse(Predmet.objects.exists())

    def test_delovodnik_detalj_podbroj_storno(self):
        self.upis()
        predmet = Predmet.objects.get()
        spisak = self.client.get(reverse("arhiva:delovodnik"), {"godina": 2026}, follow=True)  # stara adresa → knjiga
        self.assertEqual(spisak.redirect_chain[-1][0], reverse("arhiva:knjiga", args=[predmet.knjiga_id]))
        self.assertContains(spisak, "Zahtev za ispitivanje")
        self.assertContains(spisak, "431 · Laboratorija za geotehniku")
        self.assertContains(spisak, "Sledeći broj: <strong>2</strong>")
        self.assertContains(spisak, "Zavedi dokument u knjigu dokumenata")
        self.assertEqual((predmet.prijem_firma, predmet.oj_tekst), ("Putevi Srbije", "431"))
        self.assertContains(self.client.get(reverse("arhiva:predmet_detail", args=[predmet.pk])), "Novi akt u predmetu")
        self.client.post(reverse("arhiva:akt_add", args=[predmet.pk]), {"datum": "2026-10-02", "opis": "Odgovor", "smer": "izlazni"})
        self.assertEqual(list(predmet.akti.values_list("delovodni_broj", flat=True)), ["43-1", "43-1/2"])
        self.client.post(reverse("arhiva:predmet_storniraj", args=[predmet.pk]), {"razlog": "Pogrešna OJ"})
        predmet.refresh_from_db()
        self.assertTrue(predmet.storniran)
        self.assertContains(self.client.get(reverse("arhiva:predmet_detail", args=[predmet.pk])), "Pogrešna OJ")

    def test_kategorije(self):
        verzija = VerzijaListe.objects.create(naziv="Lista 2023", aktivna=True)
        grupa = verzija.grupe.create(redosled=1, klasifikaciona_oznaka="82", naziv="Pravni poslovi")
        Kategorija.objects.create(verzija=verzija, grupa=grupa, redni_broj=26, naziv="Izveštaji o radu", rok_tekst="Trajno",
                                  trajno=True)
        self.assertContains(self.client.get(reverse("arhiva:kategorije")), "Izveštaji o radu")
        self.assertContains(self.client.get(reverse("arhiva:pisarnica")), "26. Izveštaji o radu · Trajno")

    def test_izbor_oj_po_centrima_sa_nazivom_iz_kadrova(self):
        from arhiva import oj
        from hr.models import UgovorZaposlenog

        bez_naziva = cvor(OrgNode.LEVEL_UNIT, "449", "", self.c43)
        nepoznata = cvor(OrgNode.LEVEL_UNIT, "410", "", self.c41)
        nauka = cvor(OrgNode.LEVEL_CENTER, "3", "Naučni blok")
        projekat = cvor(OrgNode.LEVEL_UNIT, "3-190170", "", nauka)
        UgovorZaposlenog.objects.create(employee_code=1, redni_broj=1, datum_od=DAN, oj="449",
                                        naziv_oj="Laboratorija za topl.tehniku i zas.od pozara")
        zajednicko = OrgNode.objects.create(company=1, level=OrgNode.LEVEL_UNIT)
        OrgNodeVersion.objects.create(node=zajednicko, parent=self.c43, segment="0", full_code="430", name="",
                                      valid_from=datetime.date(2020, 1, 1))
        grupe = dict(oj.izbor())
        # isti predlog naziva kao u stablu organizacije (jedinica sa cifrom 0)
        self.assertEqual(dict(grupe["43 · Centar za puteve i geotehniku"])[str(zajednicko.pk)], "430 · Zajednički troškovi centra")
        opcije_43 = dict(grupe["43 · Centar za puteve i geotehniku"])
        self.assertEqual(opcije_43[str(self.c43.pk)], "43 · Centar za puteve i geotehniku (ceo centar)")
        self.assertEqual(opcije_43[str(bez_naziva.pk)], "449 · Laboratorija za topl.tehniku i zas.od pozara")
        self.assertEqual(dict(grupe["41 · Centar za metale"])[str(nepoznata.pk)], "410 · bez naziva u registru")
        self.assertNotIn(str(projekat.pk), dict(grupe["3 · Naučni blok"]))  # naučni projekat se ne nudi
        odgovor = self.upis(glavna_oj=str(bez_naziva.pk))
        self.assertContains(odgovor, "Zavedeno pod brojem 43-1")
        knjiga = Predmet.objects.get().knjiga
        self.assertContains(self.client.get(reverse("arhiva:knjiga", args=[knjiga.pk])), "449 · Laboratorija za topl.tehniku")

    def test_bez_dozvole(self):
        drugi = get_user_model().objects.create_user("bez-arhive", password="x")
        self.client.force_login(drugi)
        self.assertEqual(self.client.get(reverse("arhiva:delovodnik")).status_code, 403)
        self.assertEqual(self.upis().status_code, 403)

    def test_meni(self):
        odgovor = self.client.get(reverse("arhiva:delovodnik"))
        self.assertContains(odgovor, reverse("arhiva:pisarnica"))
        self.assertContains(odgovor, "Knjige dokumenata")
        self.assertContains(odgovor, "switch-app/arhiva/")

    def test_knjige_dokumenata(self):
        self.upis()
        odgovor = self.client.get(reverse("arhiva:delovodnik"))
        self.assertContains(odgovor, "Delovodnik 2026")
        self.assertContains(odgovor, reverse("arhiva:knjiga", args=[Predmet.objects.get().knjiga_id]))


@override_settings(PRAVA_PO_REGISTRU={"arhiva": True})
class ObuhvatTests(RegistarMixin, TestCase):
    def setUp(self):
        self.p431 = self.zavedi(glavna_oj=self.oj431)
        self.p41 = self.zavedi(glavna_oj=self.c41)
        self.uloga = uloga("arhiva-referent", "arhiva:delovodnik", "arhiva:predmet_detail")
        self.radnik = get_user_model().objects.create_user("referent-43", password="x")
        self.radnik.roles.add(self.uloga)

    def vidi(self):
        return set(predmeti(Predmet.objects.all(), get_user_model().objects.get(pk=self.radnik.pk)))

    def dodeli(self, **obuhvat):
        DodelaUloge.objects.create(korisnik=self.radnik, uloga=self.uloga, vazi_od=datetime.date(2026, 1, 1),
                                   status=DodelaUloge.STATUS_AKTIVNA, **obuhvat)

    def test_bez_dodele_samo_svoje(self):
        self.assertEqual(self.vidi(), set())
        Predmet.objects.filter(pk=self.p41.pk).update(referent=self.radnik)
        self.assertEqual(self.vidi(), {self.p41})  # zaduženi referent uvek vidi svoj predmet

    def test_centar_vidi_svoje_oj_i_dodatne(self):
        self.dodeli(cvor_id=self.c43.pk)
        self.assertEqual(self.vidi(), {self.p431})  # OJ 431 pripada centru 43
        self.p41.dodatne_oj.add(self.oj431)
        self.assertEqual(self.vidi(), {self.p431, self.p41})
        self.client.force_login(self.radnik)
        self.assertEqual(self.client.get(reverse("arhiva:predmet_detail", args=[self.p41.pk])).status_code, 200)

    def test_tudji_predmet_404(self):
        self.dodeli(cvor_id=self.c43.pk)
        self.client.force_login(self.radnik)
        self.assertEqual(self.client.get(reverse("arhiva:predmet_detail", args=[self.p41.pk])).status_code, 404)

    def test_cela_firma(self):
        self.dodeli(cela_firma=True)
        self.assertEqual(self.vidi(), {self.p431, self.p41})


# ------------------------------------------------------------------------------- uvoz iz Kancelarka (K1)

KANCELARKO_REDOVI = [
    # naziv fajla, broj, predmet, datum, slanje, prijem, OJ — kako ih daje izvoz iz Kancelarka
    ("Захтев за испитивање", 1, "Захтев за испитивање", "05.01.2025", None, "Путеви Србије", 43),
    ("Ponuda Grad Čačak", 2, "Ponuda Grad Čačak", "05.01.2025", "Град Чачак", None, "41/43"),
    ("Интерни акт", 3, "Интерни акт", "06.01.2025", None, 431, 431),
    (None, 4, None, None, None, None, None),
    ("Уговор", 5, "Уговор", "07.01.2025", "ЈП Србијагас", "ЕПС", 2090),
    ("Понуда", 6, "Понуда", "07.01.2025", "ЕПС", None, 20),
]


def kancelarko_xlsx(redovi, putanja, zaglavlje=kancelarko.KOLONE):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Worksheet"
    ws.append(zaglavlje)
    for red in redovi:
        ws.append(red)
    wb.save(putanja)
    return putanja


class KancelarkoTests(RegistarMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.c2 = cvor(OrgNode.LEVEL_CENTER, "2", "Poslovni blok")

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.fajl = kancelarko_xlsx(KANCELARKO_REDOVI, self.dir / "delovodnik_info.xlsx")

    def knjiga(self):
        return EvidencionaKnjiga.objects.get(godina=2025)

    def test_uvoz(self):
        izvestaj = kancelarko.uvezi(self.fajl)
        self.assertEqual((izvestaj.godina, izvestaj.redova, izvestaj.novih, izvestaj.prazni), (2025, 6, 6, [4]))
        self.assertEqual(dict(izvestaj.nepravilne_oj), {"41/43": 1})
        self.assertEqual(dict(izvestaj.oj_van_registra), {"2090": 1})
        self.assertEqual((izvestaj.oba_polja, izvestaj.interni_prijem_oj), (1, 1))
        knjiga = self.knjiga()
        self.assertTrue(knjiga.istorijska)
        self.assertEqual((knjiga.brojac.poslednji_broj, knjiga.uvezeno_iz), (6, "delovodnik_info.xlsx"))
        upisi = {p.osnovni_broj: p for p in knjiga.predmeti.all()}
        self.assertEqual({b: p.smer for b, p in upisi.items()},
                         {1: "ulazni", 2: "izlazni", 3: "interni", 4: "interni", 5: "izlazni", 6: "izlazni"})
        # Kancelarko vodi poslovni blok kao 20, registar kao centar 2: veza na centar, oznaka i broj kako su upisani
        self.assertEqual((upisi[6].glavna_oj, upisi[6].oj_tekst, upisi[6].delovodni_broj), (self.c2, "20", "20-6"))
        self.assertEqual((upisi[1].glavna_oj, upisi[1].delovodni_broj, upisi[1].prijem_firma), (self.c43, "43-1", "Путеви Србије"))
        self.assertEqual((upisi[3].glavna_oj, upisi[3].delovodni_broj), (self.oj431, "431-3"))  # OJ iz registra
        self.assertEqual((upisi[2].glavna_oj, upisi[2].oj_tekst, upisi[2].delovodni_broj), (None, "41/43", "2"))
        self.assertEqual((upisi[5].glavna_oj, upisi[5].oj_tekst, upisi[5].delovodni_broj), (None, "2090", "2090-5"))
        self.assertTrue(upisi[4].prazan)
        self.assertEqual(upisi[4].datum_zavodjenja, datetime.date(2025, 1, 6))  # datum prethodnog upisa
        self.assertEqual(knjiga.predmeti.filter(izvor=Predmet.Izvor.KANCELARKO).count(), 6)
        self.assertEqual(sorted(knjiga.predmeti.values_list("akti__podbroj", flat=True)), [1] * 6)

    def test_ponovni_uvoz_dopunjuje_i_ne_brise(self):
        kancelarko.uvezi(self.fajl)
        self.assertEqual(kancelarko.uvezi(self.fajl).istih, 6)
        redovi = [list(r) for r in KANCELARKO_REDOVI[:3]]
        redovi[0][2] = "Захтев за испитивање — допуна"
        redovi.append(("Ново", 7, "Ново", "08.01.2025", None, "НИС", 43))
        izvestaj = kancelarko.uvezi(kancelarko_xlsx(redovi, self.dir / "drugi.xlsx"))
        self.assertEqual((izvestaj.novih, izvestaj.izmenjenih, izvestaj.istih), (1, 1, 2))
        knjiga = self.knjiga()
        self.assertEqual(knjiga.predmeti.count(), 7)  # 4, 5 i 6 nisu u novom fajlu, ali se ne brišu
        self.assertEqual(knjiga.brojac.poslednji_broj, 7)
        prvi = knjiga.predmeti.get(osnovni_broj=1)
        self.assertEqual(prvi.akti.get(podbroj=1).opis, "Захтев за испитивање — допуна")

    def test_izvoz_isti_kao_kancelarko(self):
        kancelarko.uvezi(self.fajl)
        self.assertEqual(kancelarko.uporedi(self.fajl, self.knjiga().predmeti.order_by("osnovni_broj")), [])

    def test_probni_uvoz_i_zakljucenje(self):
        izvestaj = kancelarko.uvezi(self.fajl, dry_run=True)
        self.assertEqual(izvestaj.novih, 6)
        self.assertFalse(Predmet.objects.exists())
        kancelarko.uvezi(self.fajl, zakljuci=True, ko=self.korisnik)
        knjiga = self.knjiga()
        self.assertTrue(knjiga.zakljucena)
        self.assertEqual(knjiga.broj_akata_pri_zakljucenju, 6)
        with self.assertRaises(ValidationError):
            kancelarko.uvezi(self.fajl)  # zaključena knjiga se ne menja

    def test_odbija_los_fajl(self):
        with self.assertRaises(ValidationError):
            kancelarko.uvezi(kancelarko_xlsx(KANCELARKO_REDOVI, self.dir / "z.xlsx", zaglavlje=("Broj", "Predmet")))
        dve_godine = KANCELARKO_REDOVI + [("X", 7, "X", "05.01.2026", None, "Y", 43)]
        with self.assertRaises(ValidationError):
            kancelarko.uvezi(kancelarko_xlsx(dve_godine, self.dir / "g.xlsx"))
        self.zavedi(datum=datetime.date(2025, 3, 3))  # u knjizi već ima upisa iz aplikacije
        with self.assertRaises(ValidationError):
            kancelarko.uvezi(self.fajl)

    def test_uvezena_knjiga_samo_za_citanje(self):
        kancelarko.uvezi(self.fajl)
        with self.assertRaises(ValidationError):
            self.zavedi(datum=datetime.date(2025, 3, 3))
        predmet = self.knjiga().predmeti.get(osnovni_broj=1)
        with self.assertRaises(ValidationError):
            delovodnik.dodaj_podbroj(predmet, datum=datetime.date(2025, 3, 3), opis="x", zaveo=self.korisnik)
        with self.assertRaises(ValidationError):
            delovodnik.storniraj(predmet, razlog="x", ko=self.korisnik)

    def test_komanda(self):
        from io import StringIO

        izlaz = StringIO()
        call_command("import_delovodnik_kancelarko", str(self.fajl), "--provera", stdout=izlaz)
        self.assertIn("6 upisa", izlaz.getvalue())
        self.assertIn("isti kao izvoz iz Kancelarka", izlaz.getvalue())


class PregledKnjigeTests(RegistarMixin, TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.fajl = kancelarko_xlsx(KANCELARKO_REDOVI, self.dir / "delovodnik_info.xlsx")
        kancelarko.uvezi(self.fajl)
        self.knjiga = EvidencionaKnjiga.objects.get(godina=2025)
        self.korisnik.roles.add(uloga("arhiva-citanje", "arhiva:delovodnik", "arhiva:pisarnica", "arhiva:predmet_detail"))
        self.client.force_login(self.korisnik)
        self.url = reverse("arhiva:knjiga", args=[self.knjiga.pk])

    def brojevi(self, **filteri):
        odgovor = self.client.get(self.url, filteri)
        self.assertEqual(odgovor.status_code, 200)
        return [p.osnovni_broj for p in odgovor.context["redovi"]]

    def test_normalizacija(self):
        self.assertEqual(normalizuj("  Град ЧАЧАК, Đurđevdan  "), "grad cacak, djurdjevdan")
        self.assertEqual(normalizuj("Љиљана Њиве Џеп Ћуприја"), "ljiljana njive dzep cuprija")

    def test_pregled_i_pretraga_latinicom(self):
        odgovor = self.client.get(self.url)
        self.assertContains(odgovor, "Захтев за испитивање")
        self.assertContains(odgovor, "samo za čitanje")
        self.assertNotContains(odgovor, "Zavedi dokument u knjigu dokumenata")
        self.assertContains(odgovor, 'izvoz=xlsx" download')
        self.assertEqual(self.brojevi(), [6, 5, 4, 3, 2, 1])
        self.assertEqual(self.brojevi(q="cacak"), [2])
        self.assertEqual(self.brojevi(q="putevi srbije"), [1])
        self.assertEqual(self.brojevi(q="Путеви"), [1])
        self.assertEqual(self.brojevi(q="srbijagas"), [5])

    def test_filteri(self):
        self.assertEqual(self.brojevi(oj="43"), [1])
        self.assertEqual(self.brojevi(vrsta="izlazni"), [6, 5, 2])
        self.assertEqual(self.brojevi(od="2025-01-06", do="2025-01-06"), [4, 3])
        self.assertEqual(len(self.client.get(self.url, {"po_strani": 10}).context["redovi"]), 6)
        self.assertEqual(self.client.get(self.url, {"po_strani": 10}).context["strana"].paginator.per_page, 10)

    def test_izvoz_u_excel(self):
        from io import BytesIO

        from openpyxl import load_workbook

        odgovor = self.client.get(self.url, {"izvoz": "xlsx"})
        self.assertEqual(odgovor.status_code, 200)
        self.assertIn("delovodnik_info_2025.xlsx", odgovor["Content-Disposition"])
        ws = load_workbook(BytesIO(odgovor.content)).active
        self.assertEqual(ws.title, "Worksheet")
        ocekivano = [tuple(r) for r in load_workbook(self.fajl).active.iter_rows(values_only=True)]
        self.assertEqual([tuple(r) for r in ws.iter_rows(values_only=True)], ocekivano)
        filtrirano = load_workbook(BytesIO(self.client.get(self.url, {"izvoz": "xlsx", "q": "cacak"}).content)).active
        self.assertEqual(filtrirano.max_row, 2)

    def test_detalj_uvezenog_upisa(self):
        predmet = self.knjiga.predmeti.get(osnovni_broj=2)
        odgovor = self.client.get(reverse("arhiva:predmet_detail", args=[predmet.pk]))
        self.assertContains(odgovor, "Град Чачак")
        self.assertContains(odgovor, "bez veze sa registrom")
        self.assertNotContains(odgovor, "Novi akt u predmetu")

    def test_knjige_dokumenata(self):
        odgovor = self.client.get(reverse("arhiva:delovodnik"))
        self.assertContains(odgovor, "Delovodnik 2025")
        self.assertContains(odgovor, "Uvezena iz Kancelarka")
