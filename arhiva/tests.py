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
from arhiva.services import delovodnik, kancelarko, lista, partneri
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

    def test_isti_naziv_trazi_slicne_reci_koje_se_razlikuju(self):
        akt = "Zapisnici, rešenja, odluke i drugi akti inspekcijskih i nadležnih organa iz oblasti "
        self.assertFalse(lista._isti_naziv(akt + "BZR", akt + "ZOP"))  # Lista 2022: 400 i 415 nisu duplikati
        self.assertTrue(lista._isti_naziv("Dokumentacija sistemskog i aplikativnog softvera",
                                          "Dokumentacija sistematskog i aplikativnog softvera"))
        self.assertTrue(lista._isti_naziv("Projektna dokumentacija u poslovima u eksploataciji",
                                          "Projektna dokumentacija po poslovima u eksploataciji"))

    def test_ispravke_kucanja_ne_menjaju_smisao(self):
        self.assertEqual(lista.ispravi_kucanje("Predlog i rešenja o postavljenju direkora,"),
                         "Predlog i rešenja o postavljenju direktora")
        self.assertEqual(lista.ispravi_kucanje("Ugovori o zakupu ( po prestanku zakupa)"), "Ugovori o zakupu (po prestanku zakupa)")
        self.assertEqual(lista.ispravi_kucanje("PP PDV (od 2014. u elektronskom obliku"), "PP PDV (od 2014. u elektronskom obliku)")
        self.assertEqual(lista.ispravi_kucanje("Takse, povraćaj, žalbe na takse i sl.)"), "Takse, povraćaj, žalbe na takse i sl.")
        self.assertEqual(lista.ispravi_kucanje("Projekti,planovi, elaborati"), "Projekti, planovi, elaborati")
        self.assertEqual(lista.ispravi_kucanje("Zapisnici i oduke"), "Zapisnici i odluke")
        self.assertEqual(lista.ispravi_kucanje("Proizvoduke"), "Proizvoduke")  # samo cele reči
        self.assertEqual([lista.ispravi_rok(r) for r in ("5 godine", "3 godina", "22 godina", "12 godine", "Trajno",
                                                          "6 godina od dana prestanka važenja")],
                         ["5 godina", "3 godine", "22 godine", "12 godina", "Trajno", "6 godina od dana prestanka važenja"])

    def test_uvoz_ispravlja_kucanje_a_cuva_brojeve_i_duplikate(self):
        verzija = lista.uvezi(lista.procitaj(self.docx), naziv="Lista", aktivna=True)
        self.assertEqual(Kategorija.objects.get(verzija=verzija, redni_broj=6).rok_tekst, "5 godina")  # bilo „5 godine”
        self.assertEqual(sorted(verzija.kategorije.values_list("redni_broj", flat=True)), list(range(1, 14)))
        self.assertEqual(Kategorija.objects.get(verzija=verzija, redni_broj=3).duplikat_od.redni_broj, 2)
        Kategorija.objects.filter(verzija=verzija, redni_broj=1).update(naziv="Akt o osnivanju,")
        izmene = lista.ispravi_verziju(verzija, sacuvaj=False)
        self.assertEqual(izmene, [("1.", "Akt o osnivanju,", "Akt o osnivanju")])
        self.assertEqual(Kategorija.objects.get(verzija=verzija, redni_broj=1).naziv, "Akt o osnivanju,")  # proba
        lista.ispravi_verziju(verzija)
        self.assertEqual(Kategorija.objects.get(verzija=verzija, redni_broj=1).naziv, "Akt o osnivanju")
        self.assertEqual(lista.ispravi_verziju(verzija), [])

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
        self.knjiga = delovodnik.nova_knjiga(godina=2026, ko=self.korisnik)

    def upis(self, **polja):
        podaci = {"knjiga": str(self.knjiga.pk), "datum_zavodjenja": "2026-10-01", "naslov": "Zahtev za ispitivanje",
                  "prijem_firma": "Putevi Srbije", "glavna_oj": str(self.oj431.pk)}
        podaci.update(polja)
        return self.client.post(reverse("arhiva:pisarnica"), podaci, follow=True)

    def test_pisarnica_zavodi_i_pamti_oj(self):
        self.assertEqual(self.client.get(reverse("arhiva:pisarnica")).status_code, 200)
        odgovor = self.upis()
        self.assertContains(odgovor, "Zavedeno pod brojem 43-1")
        self.assertEqual(odgovor.context["forma"].initial["glavna_oj"], str(self.oj431.pk))  # sledeći upis, ista OJ
        self.assertEqual(odgovor.context["forma"].initial["knjiga"], str(self.knjiga.pk))
        predmet = Predmet.objects.get()
        self.assertEqual((predmet.prijem_firma, predmet.smer, predmet.zaveo), ("Putevi Srbije", "ulazni", self.korisnik))
        self.assertEqual(predmet.istorija.get().radnja, "zaveden")

    def test_bez_predmeta_ne_zavodi(self):
        odgovor = self.upis(naslov="")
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

    def test_lista_prikazuje_duplikate_kao_u_odobrenoj_listi(self):
        verzija = VerzijaListe.objects.create(naziv="Lista 2022", aktivna=True, broj_saglasnosti="02-375/2")
        grupa = verzija.grupe.create(redosled=1, klasifikaciona_oznaka="20", naziv="Investicije")
        prvi = Kategorija.objects.create(verzija=verzija, grupa=grupa, redni_broj=80, naziv="Investicioni krediti",
                                         rok_tekst="Trajno", trajno=True)
        Kategorija.objects.create(verzija=verzija, grupa=grupa, redni_broj=100, naziv="Investicioni krediti",
                                  rok_tekst="Trajno", trajno=True, duplikat_od=prvi, aktivna=False)
        Kategorija.objects.create(verzija=verzija, grupa=grupa, redni_broj=81, naziv="Atesti", rok_tekst="Trajno",
                                  trajno=True)
        strana = self.client.get(reverse("arhiva:kategorije"))
        self.assertContains(strana, "Duplikat stavke 80.")
        self.assertContains(strana, "Ponavlja se kao 100.")
        self.assertContains(strana, "02-375/2")
        self.assertContains(strana, 'id="KategorijeTable"')
        self.assertEqual([k.redni_broj for k in strana.context["kategorije"]], [80, 81, 100])
        samo = self.client.get(reverse("arhiva:kategorije"), {"duplikati": "da"}).context["kategorije"]
        self.assertEqual([k.redni_broj for k in samo], [80, 100])
        bez = self.client.get(reverse("arhiva:kategorije"), {"duplikati": "ne"}).context["kategorije"]
        self.assertEqual([k.redni_broj for k in bez], [80, 81])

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


# ------------------------------------------------------------------- zavođenje, firme, fajlovi (K2)

def pdf(naziv="dopis.pdf", sadrzaj=b"%PDF-1.4 dopis"):
    from django.core.files.uploadedfile import SimpleUploadedFile

    return SimpleUploadedFile(naziv, sadrzaj, content_type="application/pdf")


class SkladisteMixin:
    def setUp(self):
        super().setUp()
        self.skladiste = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.skladiste, ignore_errors=True)
        podesavanja = override_settings(ARHIVA_STORAGE_ROOT=self.skladiste)
        podesavanja.enable()
        self.addCleanup(podesavanja.disable)


class ZavodjenjeTests(RegistarMixin, SkladisteMixin, TestCase):
    def test_probna_knjiga_ima_svoj_niz(self):
        probna = delovodnik.nova_knjiga(godina=2026, probna=True, ko=self.korisnik)
        self.assertEqual((probna.oznaka, probna.naziv, probna.probna), ("PROBA", "Probna knjiga 2026", True))
        self.assertEqual(self.zavedi(knjiga=probna).delovodni_broj, "43-1")
        self.assertEqual(self.zavedi(knjiga=probna).delovodni_broj, "43-2")
        self.assertEqual(self.zavedi().delovodni_broj, "43-1")  # delovodnik Instituta ima svoj niz
        with self.assertRaises(ValidationError):
            delovodnik.nova_knjiga(godina=2026, probna=True, ko=self.korisnik)  # već postoji
        with self.assertRaises(ValidationError):
            delovodnik.nova_knjiga(godina=2027, oznaka="X", ko=self.korisnik)  # oznaka samo za probnu

    def test_knjiga_za_upis(self):
        probna = delovodnik.nova_knjiga(godina=2026, probna=True, ko=self.korisnik)
        with self.assertRaises(ValidationError):
            self.zavedi(knjiga=probna, datum=datetime.date(2025, 12, 31))  # druga godina
        uvezena = EvidencionaKnjiga.objects.create(godina=2024, istorijska=True)
        with self.assertRaises(ValidationError):
            self.zavedi(knjiga=uvezena, datum=datetime.date(2024, 5, 5))

    def test_smer_iz_firmi(self):
        from ugovori.models import Partner

        ulazni = self.zavedi(korespondent="", prijem_firma="  ПУТЕВИ   СРБИЈЕ ")
        izlazni = self.zavedi(korespondent="", prijem_firma="", slanje_firma="Grad Čačak")
        interni = self.zavedi(korespondent="", prijem_firma="431")
        self.assertEqual((ulazni.smer, izlazni.smer, interni.smer), ("ulazni", "izlazni", "interni"))
        self.assertEqual(ulazni.prijem_firma, "ПУТЕВИ СРБИЈЕ")
        self.assertFalse(Partner.objects.exists())  # Arhiva ne upisuje u šifarnik partnera

    def test_predlozi_iz_sifarnika_partnera(self):
        from ugovori.models import Partner

        Partner.objects.create(name="PUTEVI SRBIJE JP", city="Beograd", pib="100000001")
        Partner.objects.create(name="Putevi Užice doo", city="Užice")
        Partner.objects.create(name="Putevi stari", is_active=False)
        Partner.objects.create(name="Grad Čačak", email="pisarnica@cacak.example")
        self.assertEqual([p["naziv"] for p in partneri.predlozi("putevi")], ["PUTEVI SRBIJE JP", "Putevi Užice doo"])
        self.assertEqual(partneri.predlozi("putevi srbije"), [{"naziv": "PUTEVI SRBIJE JP", "opis": "Beograd · PIB 100000001"}])
        self.assertEqual([p["naziv"] for p in partneri.predlozi("ужице")], ["Putevi Užice doo"])  # ćirilica
        self.assertEqual([p["naziv"] for p in partneri.predlozi("10000000")], ["PUTEVI SRBIJE JP"])  # PIB
        self.assertEqual(partneri.predlozi("x"), [])
        self.assertEqual(partneri.email_za("grad  Čačak"), "pisarnica@cacak.example")
        self.assertEqual(partneri.email_za("Nepoznata firma"), "")

    def test_izmena_i_istorija(self):
        predmet = self.zavedi(prijem_firma="Putevi Srbije")
        predmet, promene = delovodnik.izmeni(predmet, ko=self.korisnik, naslov="Dopis — ispravljeno",
                                              prijem_firma="", slanje_firma="Grad Čačak")
        self.assertEqual(len(promene), 3)
        self.assertEqual((predmet.smer, predmet.korespondent), ("izlazni", "Grad Čačak"))
        self.assertEqual(predmet.akti.get(podbroj=1).opis, "Dopis — ispravljeno")
        self.assertIn("„Dopis o ispitivanju” → „Dopis — ispravljeno”", predmet.istorija.get(radnja="izmena").opis)
        self.assertEqual(delovodnik.izmeni(predmet, ko=self.korisnik, naslov="Dopis — ispravljeno")[1], [])
        with self.assertRaises(ValidationError):
            delovodnik.izmeni(predmet, ko=self.korisnik, datum_zavodjenja=DAN)  # broj, datum i OJ se ne menjaju
        delovodnik.storniraj(predmet, razlog="greška", ko=self.korisnik)
        with self.assertRaises(ValidationError):
            delovodnik.izmeni(predmet, ko=self.korisnik, naslov="x")
        self.assertEqual(list(predmet.istorija.values_list("radnja", flat=True)), ["zaveden", "izmena", "storno"])

    def test_fajlovi_upisa(self):
        predmet = self.zavedi(glavni_fajl=pdf(), prilozi=[pdf("prilog.pdf", b"%PDF prilog")])
        self.assertEqual([(p.naziv, p.glavni) for p in predmet.prilozi.all()], [("dopis.pdf", True), ("prilog.pdf", False)])
        prilog = predmet.prilozi.get(glavni=True)
        self.assertTrue(prilog.fajl.name.startswith(f"2026/{predmet.knjiga_id}/1/"))
        self.assertTrue(Path(self.skladiste, prilog.fajl.name).exists())
        drugi = self.zavedi(prilozi=[pdf("kopija.pdf")])  # isti sadržaj kao glavni fajl prvog upisa
        self.assertEqual([p.predmet for p in drugi.novi_prilozi[0].isti], [predmet])
        akt = delovodnik.dodaj_podbroj(predmet, datum=DAN, opis="Odgovor", zaveo=self.korisnik, fajl=pdf("odgovor.pdf", b"x"))
        self.assertEqual(akt.prilozi.get().naziv, "odgovor.pdf")
        with self.assertRaises(ValidationError):
            from arhiva.services import prilozi

            prilozi.dodaj(predmet, pdf("drugi.pdf", b"y"), ko=self.korisnik, glavni=True)  # glavni već postoji

    def test_neuspeo_upis_ne_trosi_broj_ni_ostavlja_fajl(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        with self.assertRaises(ValidationError):
            self.zavedi(prilozi=[pdf(), SimpleUploadedFile("virus.exe", b"MZ")])
        self.assertFalse(Predmet.objects.exists())
        self.assertEqual(self.zavedi().osnovni_broj, 1)
        self.assertEqual([p for p in Path(self.skladiste).rglob("*") if p.is_file()], [])


class EkraniK2Tests(RegistarMixin, SkladisteMixin, TestCase):
    KODOVI = ("arhiva:delovodnik", "arhiva:pisarnica", "arhiva:predmet_detail", "arhiva:akt_add",
              "arhiva:predmet_storniraj", "arhiva:predmet_izmena", "arhiva:prilog_dodaj", "arhiva:knjiga_nova",
              )

    def setUp(self):
        super().setUp()
        self.korisnik.roles.add(uloga("arhiva-arhivista", *self.KODOVI))
        self.client.force_login(self.korisnik)

    def nova_probna(self):
        odgovor = self.client.post(reverse("arhiva:knjiga_nova"), {"godina": 2026, "probna": "on"})
        knjiga = EvidencionaKnjiga.objects.get(probna=True)
        self.assertRedirects(odgovor, reverse("arhiva:knjiga", args=[knjiga.pk]))
        return knjiga

    def upis(self, knjiga, **polja):
        podaci = {"knjiga": str(knjiga.pk), "datum_zavodjenja": "2026-10-01", "naslov": "Zahtev za ispitivanje",
                  "slanje_firma": "Grad Čačak", "glavna_oj": str(self.c43.pk)}
        podaci.update(polja)
        return self.client.post(reverse("arhiva:pisarnica"), podaci, follow=True)

    def test_bez_otvorene_knjige(self):
        EvidencionaKnjiga.objects.create(godina=2026, istorijska=True, naziv="Delovodnik 2026")
        odgovor = self.client.get(reverse("arhiva:pisarnica"))
        self.assertContains(odgovor, "Nema otvorene knjige za zavođenje")
        self.assertContains(odgovor, reverse("arhiva:knjiga_nova"))

    def test_zavodjenje_sa_fajlovima_i_preuzimanje(self):
        knjiga = self.nova_probna()
        self.assertContains(self.client.get(reverse("arhiva:pisarnica"), {"knjiga": knjiga.pk}), "Sledeći broj: <strong>1</strong>")
        odgovor = self.upis(knjiga, glavni_fajl=pdf(), prilozi=[pdf("a.pdf", b"a"), pdf("b.pdf", b"b")])
        self.assertContains(odgovor, "Zavedeno pod brojem 43-1")
        self.assertContains(odgovor, "fajlova: 3")
        predmet = Predmet.objects.get()
        self.assertEqual((predmet.knjiga, predmet.smer, predmet.prilozi.count()), (knjiga, "izlazni", 3))
        glavni = predmet.prilozi.get(glavni=True)
        fajl = self.client.get(reverse("arhiva:prilog", args=[glavni.pk]))
        self.assertEqual(b"".join(fajl.streaming_content), b"%PDF-1.4 dopis")
        self.assertIn("inline", fajl["Content-Disposition"])
        detalj = self.client.get(reverse("arhiva:predmet_detail", args=[predmet.pk]))
        self.assertContains(detalj, "dopis.pdf")
        self.assertContains(detalj, "probnoj knjizi")
        self.assertContains(self.upis(knjiga, prilozi=[pdf("kopija.pdf")]), "je već zaveden uz 43-1")

    def test_los_fajl_vraca_formu(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        knjiga = self.nova_probna()
        odgovor = self.upis(knjiga, prilozi=[SimpleUploadedFile("virus.exe", b"MZ")])
        self.assertEqual(odgovor.status_code, 400)
        self.assertContains(odgovor, "ova vrsta fajla se ne prima", status_code=400)
        self.assertFalse(Predmet.objects.exists())

    def test_izmena_prilog_podbroj_kroz_ekran(self):
        knjiga = self.nova_probna()
        self.upis(knjiga)
        predmet = Predmet.objects.get()
        self.assertContains(self.client.get(reverse("arhiva:predmet_izmena", args=[predmet.pk])), "Grad Čačak")
        odgovor = self.client.post(reverse("arhiva:predmet_izmena", args=[predmet.pk]),
                                   {"naslov": "Zahtev — dopuna", "prijem_firma": "НИС", "slanje_firma": "", "napomena": ""},
                                   follow=True)
        self.assertContains(odgovor, "je izmenjen")
        self.assertContains(odgovor, "Zahtev — dopuna")
        predmet.refresh_from_db()
        self.assertEqual(predmet.smer, "ulazni")
        self.client.post(reverse("arhiva:prilog_dodaj", args=[predmet.pk]), {"fajlovi": [pdf("x.pdf", b"x")], "glavni": "on"})
        self.assertTrue(predmet.prilozi.get().glavni)
        self.client.post(reverse("arhiva:akt_add", args=[predmet.pk]),
                         {"datum": "2026-10-02", "opis": "Odgovor", "smer": "izlazni", "fajl": pdf("odg.pdf", b"o")})
        self.assertEqual(predmet.prilozi.get(akt__podbroj=2).naziv, "odg.pdf")
        istorija = self.client.get(reverse("arhiva:predmet_detail", args=[predmet.pk]))
        for tekst in ("Zaveden", "Izmena", "Prilog", "Podbroj", "43-1/2"):
            self.assertContains(istorija, tekst)

    def test_uvezena_knjiga_bez_izmena(self):
        knjiga = EvidencionaKnjiga.objects.create(godina=2025, istorijska=True, naziv="Delovodnik 2025")
        predmet = Predmet.objects.create(knjiga=knjiga, osnovni_broj=1, delovodni_broj="1", naslov="Стари", izvor="kancelarko",
                                         datum_zavodjenja=datetime.date(2025, 1, 1))
        detalj = self.client.get(reverse("arhiva:predmet_detail", args=[predmet.pk]))
        self.assertNotContains(detalj, reverse("arhiva:predmet_izmena", args=[predmet.pk]))
        self.assertNotContains(detalj, "Dodaj fajlove")
        odgovor = self.client.post(reverse("arhiva:predmet_izmena", args=[predmet.pk]), {"naslov": "Нови"})
        self.assertEqual(odgovor.status_code, 400)
        predmet.refresh_from_db()
        self.assertEqual(predmet.naslov, "Стари")

    def test_pregled_stampa_i_filter_fajla(self):
        knjiga = self.nova_probna()
        self.upis(knjiga, glavni_fajl=pdf())
        self.upis(knjiga, naslov="Bez fajla")
        url = reverse("arhiva:knjiga", args=[knjiga.pk])
        self.assertEqual([p.osnovni_broj for p in self.client.get(url, {"fajl": "da"}).context["redovi"]], [1])
        self.assertEqual([p.osnovni_broj for p in self.client.get(url, {"fajl": "ne"}).context["redovi"]], [2])
        pregled = self.client.get(url)
        self.assertContains(pregled, "Probna knjiga")
        self.assertContains(pregled, f"{reverse('arhiva:pisarnica')}?knjiga={knjiga.pk}")
        self.assertContains(pregled, 'izvoz=stampa" target="_blank"')
        stampa = self.client.get(url, {"izvoz": "stampa"})
        self.assertContains(stampa, "Bez fajla")
        self.assertContains(stampa, "window.print()")

    def test_predlozi_partnera_kroz_ekran(self):
        from ugovori.models import Partner

        Partner.objects.create(name="PUTEVI SRBIJE JP", city="Beograd")
        odgovor = self.client.get(reverse("arhiva:partneri_predlozi"), {"q": "srbije"})
        self.assertEqual(odgovor.json(), {"partneri": [{"naziv": "PUTEVI SRBIJE JP", "opis": "Beograd"}]})
        self.assertContains(self.client.get(reverse("arhiva:pisarnica")), "data-partner")

    def test_prava(self):
        knjiga = self.nova_probna()
        self.upis(knjiga, glavni_fajl=pdf())
        predmet = Predmet.objects.get()
        citalac = get_user_model().objects.create_user("citalac", password="x")
        citalac.roles.add(uloga("arhiva-citanje", "arhiva:delovodnik", "arhiva:predmet_detail"))
        self.client.force_login(citalac)
        self.assertEqual(self.client.get(reverse("arhiva:predmet_detail", args=[predmet.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("arhiva:prilog", args=[predmet.prilozi.get().pk])).status_code, 200)
        for url in (reverse("arhiva:predmet_izmena", args=[predmet.pk]), reverse("arhiva:pisarnica"),
                    reverse("arhiva:knjiga_nova"), reverse("arhiva:partneri_predlozi")):
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.post(reverse("arhiva:prilog_dodaj", args=[predmet.pk]), {}).status_code, 403)

    @override_settings(PRAVA_PO_REGISTRU={"arhiva": True})
    def test_fajl_van_obuhvata(self):
        knjiga = self.nova_probna()
        self.upis(knjiga, glavni_fajl=pdf())
        predmet = Predmet.objects.get()
        drugi = get_user_model().objects.create_user("drugi", password="x")
        drugi.roles.add(uloga("arhiva-citanje", "arhiva:delovodnik", "arhiva:predmet_detail"))
        self.client.force_login(drugi)
        self.assertEqual(self.client.get(reverse("arhiva:prilog", args=[predmet.prilozi.get().pk])).status_code, 404)


class UlogaArhivistaTests(TestCase):
    def test_sync_daje_arhivisti_sve_kodove_modula(self):
        from arhiva import dozvole
        from core.models import Role
        from core.permissions import sync_permission_codes

        sync_permission_codes()
        arhivista = Role.objects.get(slug=dozvole.ARHIVISTA_SLUG)
        kodovi = set(arhivista.permissions.filter(code__startswith="arhiva:").values_list("code", flat=True))
        self.assertEqual(kodovi, set(dozvole.kodovi_modula()))  # (čitanje Dokumentacije SM dobija svaka aktivna uloga)
        for kod in ("arhiva:pisarnica", "arhiva:predmet_izmena", "arhiva:prilog_dodaj", "arhiva:knjiga_nova",
                    "arhiva:arhivska_knjiga", "arhiva:otprema", "arhiva:delovodnik"):
            self.assertIn(kod, kodovi)
        # šifarnik partnera samo čita (prečica u meniju Arhive), ne menja ga
        ugovori = set(arhivista.permissions.filter(code__startswith="ugovori:").values_list("code", flat=True))
        self.assertEqual(ugovori, set(dozvole.PARTNERI))


# ---------------------------------------------------------------- arhivska knjiga (K3)

class ArhivskaKnjigaMixin:
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        from arhiva.models import GrupaKategorija, Lokacija

        cls.ko = get_user_model().objects.create_user("arhivista", password="x")
        cls.verzija = VerzijaListe.objects.create(naziv="Lista 2023", aktivna=True, broj_saglasnosti="02-1234/23",
                                                  datum_saglasnosti=datetime.date(2023, 3, 10))
        grupa = GrupaKategorija.objects.create(verzija=cls.verzija, redosled=1, klasifikaciona_oznaka="50",
                                               naziv="Finansije")
        cls.fakture = Kategorija.objects.create(verzija=cls.verzija, grupa=grupa, redni_broj=12, naziv="Ulazne fakture",
                                                rok_tekst="10 godina", rok_godina=10)
        cls.statut = Kategorija.objects.create(verzija=cls.verzija, grupa=grupa, redni_broj=1, naziv="Statut",
                                               rok_tekst="trajno", trajno=True)
        cls.arhiva = Lokacija.objects.create(naziv="Arhiva, prizemlje")
        cls.regal = Lokacija.objects.create(naziv="Regal 2", vrsta=Lokacija.Vrsta.REGAL, roditelj=cls.arhiva)
        cls.polica = Lokacija.objects.create(naziv="Polica 3", vrsta=Lokacija.Vrsta.POLICA, roditelj=cls.regal)
        cls.server = Lokacija.objects.create(naziv="Lokalni server IMS", vrsta=Lokacija.Vrsta.UREDJAJ)

    def papir(self, **polja):
        from arhiva.services import arhivska_knjiga

        podaci = dict(datum_upisa=datetime.date(2026, 3, 1), godina_od=2025, sadrzaj="Ulazne fakture",
                      kategorija=self.fakture, nosac="papir", kolicina=12, jedinica="registrator", lokacija=self.polica)
        podaci.update(polja)
        return arhivska_knjiga.upisi(ko=self.ko, **podaci)

    def elektronski(self, **polja):
        podaci = dict(nosac="elektronski", kolicina=None, jedinica="", lokacija=self.server, format="PDF, XML",
                      kapacitet_mb="350.50", broj_fajlova=4120)
        podaci.update(polja)
        return self.papir(**podaci)


class ArhivskaKnjigaTests(ArhivskaKnjigaMixin, TestCase):
    def test_redni_broj_se_nastavlja_iz_godine_u_godinu(self):
        from arhiva.models import Stvaralac
        from arhiva.services import arhivska_knjiga

        stvaralac = Stvaralac.podaci()
        stvaralac.poslednji_raniji_broj = 57
        arhivska_knjiga.sacuvaj_stvaraoca(stvaralac, ko=self.ko)
        self.assertEqual(arhivska_knjiga.sledeci_broj(), 58)
        prvi = self.papir(godina_od=2025)
        drugi = self.papir(godina_od=2026, datum_upisa=datetime.date(2027, 3, 1))
        self.assertEqual((prvi.redni_broj, drugi.redni_broj), (58, 59))
        # raniji upis se prepisuje sa svojim brojem i ne pomera niz
        raniji = self.papir(godina_od=2019, redni_broj=40)
        self.assertEqual((raniji.redni_broj, self.papir().redni_broj), (40, 60))
        with self.assertRaises(ValidationError):
            self.papir(redni_broj=40)  # već upisan
        with self.assertRaises(ValidationError):
            self.papir(redni_broj=70)  # nije raniji broj
        stvaralac.poslednji_raniji_broj = 100
        with self.assertRaises(ValidationError):
            arhivska_knjiga.sacuvaj_stvaraoca(stvaralac, ko=self.ko)  # aplikacija je već dala 58–60

    def test_poslednji_raniji_broj_ne_ispod_prepisanih(self):
        from arhiva.models import Stvaralac
        from arhiva.services import arhivska_knjiga

        stvaralac = Stvaralac.podaci()
        stvaralac.poslednji_raniji_broj = 50
        arhivska_knjiga.sacuvaj_stvaraoca(stvaralac, ko=self.ko)
        self.papir(redni_broj=45)
        stvaralac.poslednji_raniji_broj = 40
        with self.assertRaises(ValidationError):
            arhivska_knjiga.sacuvaj_stvaraoca(stvaralac, ko=self.ko)
        stvaralac.poslednji_raniji_broj = 60
        arhivska_knjiga.sacuvaj_stvaraoca(stvaralac, ko=self.ko)
        self.assertEqual(self.papir().redni_broj, 61)

    def test_papir_trazi_broj_jedinica_i_lokaciju(self):
        with self.assertRaises(ValidationError) as greska:
            self.papir(kolicina=None, jedinica="", lokacija=None)
        self.assertEqual(set(greska.exception.message_dict), {"kolicina", "jedinica", "lokacija"})
        with self.assertRaises(ValidationError) as greska:
            self.papir(lokacija=self.server)
        self.assertIn("ne uređaj", greska.exception.message_dict["lokacija"][0])
        self.assertEqual(self.papir(lokacija=None, lokacija_opis="Arhiva, kutije 1–12").lokacija_opis,
                         "Arhiva, kutije 1–12")

    def test_elektronski_trazi_format_mb_i_uredjaj(self):
        with self.assertRaises(ValidationError) as greska:
            self.elektronski(format="", kapacitet_mb=None, lokacija=None)
        self.assertEqual(set(greska.exception.message_dict), {"format", "kapacitet_mb", "lokacija"})
        with self.assertRaises(ValidationError) as greska:
            self.elektronski(lokacija=self.polica)
        self.assertIn("izaberite uređaj", greska.exception.message_dict["lokacija"][0])
        upis = self.elektronski(kolicina=5)
        self.assertIsNone(upis.kolicina)  # papirna polja se brišu kod el. upisa

    def test_rubrike_i_predlog_iz_kategorije(self):
        from arhiva.services import arhivska_knjiga

        upis = self.papir(godina_od=2020, godina_do=2025, duzni_metri="1.20", primedba="Iz podruma")
        self.assertEqual((upis.klasifikaciona_oznaka, upis.rok_cuvanja, upis.rok_godina, upis.broj_saglasnosti),
                         ("50", "10 godina", 10, "br. 02-1234/23 od 10.03.2023."))
        self.assertEqual(arhivska_knjiga.rubrike(upis), [
            str(upis.redni_broj), "01.03.2026.", "2020–2025", "Ulazne fakture", "50", "10 godina",
            "br. 02-1234/23 od 10.03.2023.", "12 registratora, 1,2 d/m", "Arhiva, prizemlje › Regal 2 › Polica 3", "",
            "Iz podruma"])
        el = self.elektronski()
        self.assertEqual(arhivska_knjiga.rubrike(el)[7:9], ["PDF, XML, 350,5 MB, 4120 dok.", "Lokalni server IMS"])
        self.assertEqual(arhivska_knjiga.kolicina_tekst(self.papir(kolicina=1, jedinica="fascikla")), "1 fascikla")
        self.assertEqual(arhivska_knjiga.kolicina_tekst(self.papir(kolicina=3, jedinica="fascikla")), "3 fascikle")
        self.assertEqual(arhivska_knjiga.kolicina_tekst(self.papir(kolicina=11, jedinica="kutija")), "11 kutija")

    def test_zapisnik_i_filteri_po_statusu(self):
        from arhiva.models import UpisArhivskeKnjige
        from arhiva.services import arhivska_knjiga

        stara = self.papir(godina_od=2014)  # rok 10 godina istekao krajem 2024.
        nova = self.papir(godina_od=2025)
        trajna = self.papir(godina_od=1990, kategorija=self.statut, sadrzaj="Statut")
        sve = UpisArhivskeKnjige.objects.all()
        self.assertEqual(list(arhivska_knjiga.po_statusu(sve, "izlucivanje", godina=2026)), [stara])
        self.assertEqual(list(arhivska_knjiga.po_statusu(sve, "predaja", godina=2026)), [trajna])
        with self.assertRaises(ValidationError):
            arhivska_knjiga.izmeni(stara, ko=self.ko, zapisnik_broj="7")  # bez vrste i datuma
        arhivska_knjiga.izmeni(stara, ko=self.ko, zapisnik_vrsta="unistenje", zapisnik_broj="7",
                               zapisnik_datum=datetime.date(2026, 5, 4))
        self.assertEqual(list(arhivska_knjiga.po_statusu(sve, "izlucivanje", godina=2026)), [])
        self.assertEqual(list(arhivska_knjiga.po_statusu(sve, "unisteno")), [stara])
        self.assertEqual(arhivska_knjiga.rubrike(UpisArhivskeKnjige.objects.get(pk=stara.pk))[9],
                         "br. 7 od 04.05.2026. (uništenje)")
        self.assertEqual(list(arhivska_knjiga.za_godinu(sve, 2025)), [nova])

    def test_izvoz_ima_11_rubrika_obrasca_ak(self):
        import io

        from openpyxl import load_workbook

        from arhiva.models import UpisArhivskeKnjige
        from arhiva.services import arhivska_knjiga

        self.papir()
        self.elektronski()
        ws = load_workbook(io.BytesIO(arhivska_knjiga.izvoz_xlsx(UpisArhivskeKnjige.objects.all()))).active
        redovi = list(ws.iter_rows(values_only=True))
        self.assertEqual(redovi[0], arhivska_knjiga.RUBRIKE)
        self.assertEqual(len(redovi[0]), 11)
        self.assertEqual(redovi[1], tuple(range(1, 12)))
        self.assertEqual(len(redovi), 4)
        self.assertEqual(redovi[3][7], "PDF, XML, 350,5 MB, 4120 dok.")

    def test_pdf_prepis(self):
        from pypdf import PdfReader

        from arhiva.models import UpisArhivskeKnjige
        from arhiva.services import arhivska_knjiga

        self.papir(sadrzaj="Улазне фактуре")  # ćirilica
        sadrzaj = arhivska_knjiga.prepis_pdf(UpisArhivskeKnjige.objects.all(), godina=2025)
        self.assertTrue(sadrzaj.startswith(b"%PDF"))
        import io
        tekst = PdfReader(io.BytesIO(sadrzaj)).pages[0].extract_text()
        self.assertIn("PREPIS ARHIVSKE KNJIGE ZA 2025. GODINU", tekst)
        self.assertIn("Улазне фактуре", tekst)
        self.assertIn("Prostorije i police/uređaji", tekst)


class EkraniArhivskeKnjigeTests(ArhivskaKnjigaMixin, TestCase):
    KODOVI = ("arhiva:arhivska_knjiga", "arhiva:arhivska_knjiga_upis", "arhiva:arhivska_knjiga_izmena",
              "arhiva:arhivska_knjiga_podesavanja", "arhiva:lokacije", "arhiva:lokacija_nova", "arhiva:lokacija_izmena")

    def setUp(self):
        self.ko.roles.add(uloga("arhiva-arhivista", *self.KODOVI))
        self.client.force_login(self.ko)

    def test_upis_kroz_ekran_i_pregled(self):
        from arhiva.models import UpisArhivskeKnjige

        forma = self.client.get(reverse("arhiva:arhivska_knjiga_upis"))
        self.assertContains(forma, "Upis dobija redni broj <strong>1</strong>")
        self.assertContains(forma, "ak-kategorije")
        podaci = {"datum_upisa": "2026-03-01", "godina_od": "2025", "sadrzaj": "Ulazne fakture",
                  "kategorija": str(self.fakture.pk), "nosac": "papir", "kolicina": "12", "jedinica": "registrator",
                  "lokacija": str(self.polica.pk)}
        odgovor = self.client.post(reverse("arhiva:arhivska_knjiga_upis"), podaci, follow=True)
        self.assertContains(odgovor, "Upisano pod rednim brojem 1")
        self.assertContains(odgovor, "12 registratora")
        self.assertEqual(UpisArhivskeKnjige.objects.get().rok_cuvanja, "10 godina")
        greska = self.client.post(reverse("arhiva:arhivska_knjiga_upis"), {**podaci, "nosac": "elektronski"})
        self.assertEqual(greska.status_code, 400)
        self.assertContains(greska, "unesite format", status_code=400)
        self.assertContains(greska, "izaberite uređaj", status_code=400)

    def test_izmena_upisuje_zapisnik(self):
        upis = self.papir(godina_od=2014)
        forma = self.client.get(reverse("arhiva:arhivska_knjiga_izmena", args=[upis.pk]))
        self.assertContains(forma, 'value="Ulazne fakture"', count=0)  # sadržaj je u textarea
        self.assertContains(forma, "Ulazne fakture")
        podaci = {"datum_upisa": "2026-03-01", "godina_od": "2014", "sadrzaj": "Ulazne fakture", "nosac": "papir",
                  "kolicina": "12", "jedinica": "registrator", "lokacija": str(self.polica.pk),
                  "rok_cuvanja": "10 godina", "rok_godina": "10", "zapisnik_vrsta": "unistenje",
                  "zapisnik_broj": "7", "zapisnik_datum": "2026-05-04"}
        odgovor = self.client.post(reverse("arhiva:arhivska_knjiga_izmena", args=[upis.pk]), podaci, follow=True)
        self.assertContains(odgovor, "Sačuvane su izmene upisa 1")
        self.assertContains(self.client.get(reverse("arhiva:arhivska_knjiga"), {"status": "unisteno"}),
                            "br. 7 od 04.05.2026. (uništenje)")

    def test_izvozi_i_stampa(self):
        self.papir()
        url = reverse("arhiva:arhivska_knjiga")
        pregled = self.client.get(url)
        for tekst in ("Broj saglasnosti na listu kategorija", "izvoz=xlsx\" download", "izvoz=pdf\" target=\"_blank\"",
                      "izvoz=stampa\" target=\"_blank\""):
            self.assertContains(pregled, tekst)
        xlsx = self.client.get(url, {"izvoz": "xlsx", "godina": "2025"})
        self.assertIn('filename="arhivska_knjiga_2025.xlsx"', xlsx["Content-Disposition"])
        pdf_ = self.client.get(url, {"izvoz": "pdf", "godina": "2025"})
        self.assertEqual(pdf_["Content-Type"], "application/pdf")
        self.assertContains(self.client.get(url, {"izvoz": "stampa"}), "ARHIVSKA KNJIGA")

    def test_podesavanja_i_lokacije(self):
        from arhiva.models import Lokacija, Stvaralac

        odgovor = self.client.post(reverse("arhiva:arhivska_knjiga_podesavanja"), {
            "naziv": "Institut IMS", "sediste": "Beograd", "poslednji_raniji_broj": "57",
            "nadlezni_arhiv": "Državni arhiv Srbije"}, follow=True)
        self.assertContains(odgovor, "Sledeći redni broj: <strong>58</strong>")
        self.assertEqual(Stvaralac.podaci().sediste, "Beograd")
        self.client.post(reverse("arhiva:lokacija_nova"), {"vrsta": "polica", "naziv": "Polica 4",
                                                            "roditelj": str(self.regal.pk), "aktivna": "on"})
        self.assertEqual(Lokacija.objects.get(naziv="Polica 4").puni_naziv, "Arhiva, prizemlje › Regal 2 › Polica 4")
        # lokacija ne može biti u sopstvenom potomku
        greska = self.client.post(reverse("arhiva:lokacija_izmena", args=[self.arhiva.pk]),
                                  {"vrsta": "prostorija", "naziv": "Arhiva", "roditelj": str(self.polica.pk)})
        self.assertEqual(greska.status_code, 400)
        spisak = self.client.get(reverse("arhiva:lokacije"))
        self.assertContains(spisak, "Lokalni server IMS")

    def test_bez_dozvole(self):
        drugi = get_user_model().objects.create_user("drugi", password="x")
        self.client.force_login(drugi)
        self.assertEqual(self.client.get(reverse("arhiva:arhivska_knjiga")).status_code, 403)


# ---------------------------------------------------------------- potpisivanje i slanje (K4)

def pravi_pdf():
    import io

    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_blank_page(200, 200)
    izlaz = io.BytesIO()
    w.write(izlaz)
    return izlaz.getvalue()


def potpisi_pdf(original, ime="Petar Petrović", dopisi_posle=b""):
    """PDF sa potpisom kakav dodaju programi za potpis: inkrementalno, /ByteRange pokriva ceo fajl osim /Contents.
    Sadržaj potpisa je lažan — aplikacija ga kriptografski ne proverava."""
    import io
    import re

    from pypdf import PdfWriter
    from pypdf.generic import ArrayObject, ByteStringObject, DictionaryObject, NameObject, NumberObject, TextStringObject

    w = PdfWriter(io.BytesIO(original), incremental=True)
    v = DictionaryObject({
        NameObject("/Type"): NameObject("/Sig"), NameObject("/Filter"): NameObject("/Adobe.PPKLite"),
        NameObject("/SubFilter"): NameObject("/ETSI.CAdES.detached"), NameObject("/Name"): TextStringObject(ime),
        NameObject("/M"): TextStringObject("D:20261208120000+01'00'"),
        NameObject("/ByteRange"): ArrayObject([NumberObject(1111111111)] * 4),
        NameObject("/Contents"): ByteStringObject(b"\x30\x82" + b"\x01" * 62)})
    polje = DictionaryObject({NameObject("/FT"): NameObject("/Sig"), NameObject("/T"): TextStringObject("Potpis1"),
                              NameObject("/V"): w._add_object(v), NameObject("/Type"): NameObject("/Annot"),
                              NameObject("/Subtype"): NameObject("/Widget"),
                              NameObject("/Rect"): ArrayObject([NumberObject(0)] * 4)})
    w._root_object[NameObject("/AcroForm")] = DictionaryObject({
        NameObject("/Fields"): ArrayObject([w._add_object(polje)]), NameObject("/SigFlags"): NumberObject(3)})
    izlaz = io.BytesIO()
    w.write(izlaz)
    data = izlaz.getvalue()
    sadrzaj = re.search(rb"/Contents\s*<([0-9a-fA-F]+)>", data)
    a, c = sadrzaj.start(1) - 1, sadrzaj.end(1) + 1
    mesto = re.search(rb"\[ 1111111111 1111111111 1111111111 1111111111 \]", data)
    opseg = (b"[ %d %d %d %d ]" % (0, a, c, len(data) - c)).ljust(len(mesto.group(0)))
    return data[:mesto.start()] + opseg + data[mesto.end():] + dopisi_posle


class ProveraPotpisaTests(TestCase):
    def test_potpis_izmena_i_isti_dokument(self):
        from arhiva.services.potpis import proveri_pdf

        original = pravi_pdf()
        provera = proveri_pdf(potpisi_pdf(original), original)
        self.assertEqual((provera.status, provera.isti_dokument), ("pronadjen", True))
        self.assertEqual(provera.poslednji.ime, "Petar Petrović")
        self.assertEqual(provera.poslednji.vreme.isoformat(), "2026-12-08T12:00:00+01:00")
        self.assertIn("nisu provereni", provera.opis())
        self.assertEqual(proveri_pdf(potpisi_pdf(original, dopisi_posle=b"\n%izmena\n"), original).status, "izmenjen")
        drugi = pravi_pdf().replace(b"200", b"300")
        self.assertFalse(proveri_pdf(potpisi_pdf(drugi), original).isti_dokument)
        self.assertEqual(proveri_pdf(original, original).potpisi, [])
        with self.assertRaises(ValidationError):
            proveri_pdf(b"nije pdf")


class PotpisISlanjeTests(RegistarMixin, SkladisteMixin, TestCase):
    KODOVI = ("arhiva:delovodnik", "arhiva:predmet_detail", "arhiva:potpis_zatrazi", "arhiva:potpis_povuci",
              "arhiva:otprema", "arhiva:pisarnica")

    def setUp(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        super().setUp()
        self.korisnik.roles.add(uloga("arhiva-arhivista", *self.KODOVI))
        self.direktor = get_user_model().objects.create_user("direktor", password="x", first_name="Petar",
                                                             last_name="Petrović", email="direktor@example.com")
        self.knjiga = delovodnik.nova_knjiga(godina=2026, probna=True, ko=self.korisnik)
        self.original = pravi_pdf()
        self.predmet = self.zavedi(knjiga=self.knjiga, slanje_firma="Grad Čačak", korespondent="",
                                   glavni_fajl=SimpleUploadedFile("dopis.pdf", self.original))
        self.dopis = self.predmet.prilozi.get()
        self.client.force_login(self.korisnik)

    def potpisan(self, sadrzaj=None):
        from django.core.files.uploadedfile import SimpleUploadedFile

        return SimpleUploadedFile("dopis-potpisan.pdf", sadrzaj or potpisi_pdf(self.original))

    def zatrazi(self):
        return self.client.post(reverse("arhiva:potpis_zatrazi", args=[self.predmet.pk]),
                                {"prilog": str(self.dopis.pk), "potpisnik": str(self.direktor.pk), "poruka": "Hitno"},
                                follow=True)

    def test_ceo_tok_potpisa_kroz_ekrane(self):
        from arhiva.models import ZahtevZaPotpis

        detalj = self.client.get(reverse("arhiva:predmet_detail", args=[self.predmet.pk]))
        self.assertContains(detalj, "Pošalji na potpis")
        self.assertContains(self.zatrazi(), "je poslat na potpis: Petar Petrović")
        self.assertContains(self.zatrazi(), "već čeka potpis")
        zahtev = ZahtevZaPotpis.objects.get()
        # drugi korisnik (bez dozvola) ne vidi tuđi zahtev ni fajl
        drugi = get_user_model().objects.create_user("drugi", password="x")
        self.client.force_login(drugi)
        self.assertEqual(self.client.get(reverse("arhiva:potpis_fajl", args=[zahtev.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("arhiva:potpis_vrati", args=[zahtev.pk]),
                                          {"fajl": self.potpisan()}).status_code, 404)
        # potpisnik nema nijednu ulogu u Arhivi, a vidi svoje zahteve
        self.client.force_login(self.direktor)
        spisak = self.client.get(reverse("arhiva:za_potpisivanje"))
        self.assertContains(spisak, "dopis.pdf")
        self.assertContains(spisak, 'download><i class="mdi mdi-download"></i> dopis.pdf')
        self.assertContains(spisak, '<span class="badge bg-warning text-dark">1</span>')
        fajl = self.client.get(reverse("arhiva:potpis_fajl", args=[zahtev.pk]))
        self.assertEqual(b"".join(fajl.streaming_content), self.original)
        bez_potpisa = self.client.post(reverse("arhiva:potpis_vrati", args=[zahtev.pk]),
                                       {"fajl": self.potpisan(self.original)}, follow=True)
        self.assertContains(bez_potpisa, "U fajlu nema elektronskog potpisa")
        vracen = self.client.post(reverse("arhiva:potpis_vrati", args=[zahtev.pk]), {"fajl": self.potpisan()},
                                  follow=True)
        self.assertContains(vracen, "Potpisani dokument je sačuvan uz upis 43-1")
        zahtev.refresh_from_db()
        self.assertEqual((zahtev.status, zahtev.provera, zahtev.potpisani_prilog.naziv),
                         ("potpisan", "pronadjen", "dopis-potpisan.pdf"))
        self.assertIn("isti dokument", zahtev.provera_opis)
        self.assertEqual(self.predmet.prilozi.count(), 2)  # original ostaje
        self.assertTrue(self.predmet.istorija.filter(radnja="potpis", opis__startswith="Potpisan").exists())
        # arhivar vidi potpisan dokument u detalju i u pregledu knjige
        self.client.force_login(self.korisnik)
        self.assertContains(self.client.get(reverse("arhiva:predmet_detail", args=[self.predmet.pk])),
                            "dopis-potpisan.pdf")
        pregled = self.client.get(reverse("arhiva:knjiga", args=[self.knjiga.pk]), {"potpis": "potpisan"})
        self.assertContains(pregled, 'title="Potpisan"')
        self.assertNotContains(self.client.get(reverse("arhiva:knjiga", args=[self.knjiga.pk]), {"potpis": "ceka"}),
                               "arhiva-broj\" href")

    def test_odbij_i_povuci(self):
        from arhiva.models import ZahtevZaPotpis
        from arhiva.services import potpis

        self.zatrazi()
        zahtev = ZahtevZaPotpis.objects.get()
        with self.assertRaises(ValidationError):
            potpis.odbij(zahtev, ko=self.direktor, razlog=" ")
        with self.assertRaises(ValidationError):
            potpis.odbij(zahtev, ko=self.korisnik, razlog="nije moj")  # nije potpisnik
        potpis.odbij(zahtev, ko=self.direktor, razlog="Pogrešan iznos")
        with self.assertRaises(ValidationError):
            potpis.povuci(zahtev, ko=self.korisnik)  # više ne čeka
        self.zatrazi()
        novi = ZahtevZaPotpis.objects.get(status="ceka")
        self.client.post(reverse("arhiva:potpis_povuci", args=[novi.pk]))
        novi.refresh_from_db()
        self.assertEqual(novi.status, "povucen")
        with self.assertRaises(ValidationError):
            potpis.vrati_potpisan(novi, self.potpisan(), ko=self.direktor)  # povučen se ne vraća

    def test_samo_pdf_na_potpis(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from arhiva.services import potpis, prilozi

        word = prilozi.dodaj(self.predmet, SimpleUploadedFile("dopis.docx", b"PK"), ko=self.korisnik)
        with self.assertRaises(ValidationError):
            potpis.zatrazi(self.predmet, prilog=word, potpisnik=self.direktor, ko=self.korisnik)

    def otprema(self, **polja):
        podaci = {"nacin": "eposta_van", "primalac": "Grad Čačak", "adresa": "pisarnica@cacak.example",
                  "datum": "2026-12-08", "prilozi": [str(self.dopis.pk)], "naslov": "Dopis", "tekst": "U prilogu."}
        podaci.update(polja)
        return self.client.post(reverse("arhiva:otprema", args=[self.predmet.pk]), podaci, follow=True)

    def test_slanje_van_aplikacije_se_belezi(self):
        from arhiva.models import Otprema
        from ugovori.models import Partner

        forma = self.client.get(reverse("arhiva:otprema", args=[self.predmet.pk]))
        self.assertContains(forma, "još nije uključeno")
        self.assertContains(forma, 'value="Grad Čačak"')
        iz_aplikacije = self.otprema(nacin="eposta")
        self.assertEqual(iz_aplikacije.status_code, 400)
        self.assertContains(iz_aplikacije, "izaberite „E-pošta van aplikacije”", status_code=400)
        self.assertContains(self.otprema(adresa="nije-adresa"), "Neispravna e-adresa", status_code=400)
        odgovor = self.otprema()
        self.assertContains(odgovor, "E-pošta van aplikacije: Grad Čačak — zabeleženo")
        o = Otprema.objects.get()
        self.assertEqual((o.ishod, list(o.prilozi.all()), o.poslao), ("poslato", [self.dopis], self.korisnik))
        self.assertFalse(Partner.objects.exists())  # Arhiva ne upisuje u šifarnik partnera
        Partner.objects.create(name="Grad Čačak", email="pisarnica@cacak.example")
        self.assertContains(self.client.get(reverse("arhiva:otprema", args=[self.predmet.pk])),
                            'value="pisarnica@cacak.example"')  # e-adresa iz šifarnika partnera
        self.assertContains(self.otprema(nacin="posta", adresa="Čačak, Župana Stracimira 2"), "Pošta: Grad Čačak")
        self.assertContains(self.client.get(reverse("arhiva:knjiga", args=[self.knjiga.pk]), {"poslato": "da"}),
                            'title="Poslato"')

    @override_settings(ARHIVA_SLANJE_EPOSTOM=True, ARHIVA_EMAIL_POSILJALAC="arhiva@ims.example")
    def test_slanje_epostom_iz_aplikacije(self):
        from django.core import mail

        from arhiva.models import Otprema

        odgovor = self.otprema(nacin="eposta", adresa="a@cacak.example; b@cacak.example")
        self.assertContains(odgovor, "E-pošta iz aplikacije: Grad Čačak — zabeleženo")
        self.assertEqual(len(mail.outbox), 1)
        poruka = mail.outbox[0]
        self.assertEqual((poruka.from_email, poruka.to, poruka.subject), ("arhiva@ims.example",
                                                                           ["a@cacak.example", "b@cacak.example"],
                                                                           "Dopis"))
        self.assertEqual(poruka.attachments[0][0], "dopis.pdf")
        self.assertEqual(self.otprema(nacin="eposta", prilozi=[]).status_code, 400)  # bez fajla
        with override_settings(EMAIL_BACKEND="arhiva.tests.PokvarenaPosta"):
            self.assertContains(self.otprema(nacin="eposta"), "Slanje nije uspelo: SMTP ne radi")
        self.assertEqual(Otprema.objects.filter(ishod="greska").count(), 1)
        self.assertTrue(self.predmet.istorija.filter(radnja="otprema", opis__startswith="NIJE POSLATO").exists())

    @override_settings(ARHIVA_SLANJE_EPOSTOM=True)
    def test_obavestenje_potpisniku(self):
        from django.core import mail

        with self.captureOnCommitCallbacks(execute=True):
            self.zatrazi()
        self.assertEqual(mail.outbox[0].to, ["direktor@example.com"])
        self.assertIn("Za potpisivanje", mail.outbox[0].body)


class PokvarenaPosta:
    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, poruke):
        raise ConnectionError("SMTP ne radi")
