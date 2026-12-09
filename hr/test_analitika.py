"""Kadrovi: komentar na prolaze i analitika zaposlenih (od 05.10.2026.)."""
import datetime
import re
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from openpyxl import load_workbook

from core.models import PermissionCode, Role
from .models import Employee, KomentarProlaza, WorkTimeSheet
from .services.analitika import analitika, stepen_spreme
from .services.attendance import ClockEvent


def zaposleni(code, *, pol="M", rodjen=datetime.date(1980, 6, 1), zaposlen=datetime.date(2010, 1, 1),
              zanimanje="", skola="", oj="41", status="Na neodredjeno vreme", aktivan=True):
    return Employee.objects.create(
        employee_code=code, first_name="Ime", last_name=f"Prezime{code}", position="Radnik", department_code=int(oj),
        org_unit_code=oj, gender=pol, date_of_birth=rodjen, date_of_joining=zaposlen, job_title=zanimanje,
        education=skola, status_name=status, is_active=aktivan)


def korisnik(ime, *kodovi, employee=None):
    user = get_user_model().objects.create_user(ime, password="x", employee=employee)
    if kodovi:
        uloga = Role.objects.create(name=f"Uloga {ime}", slug=f"uloga-{ime}")
        uloga.permissions.add(*[PermissionCode.objects.get_or_create(code=k)[0] for k in kodovi])
        user.roles.add(uloga)
    return user


@override_settings(ALLOWED_HOSTS=["testserver"])
class KomentarProlazaTests(TestCase):
    def setUp(self):
        self.employee = zaposleni(501)
        self.user = korisnik("prolazi", employee=self.employee)
        self.client.force_login(self.user)
        dogadjaji = [  # 04.05. ulaz i izlaz (u redu), 05.05. samo ulaz (problem); 06.05. bez prolaza
            ClockEvent(1, 501, "P", "I", "", 1, datetime.datetime(2026, 5, 4, 8, 0), 1),
            ClockEvent(1, 501, "P", "I", "", 2, datetime.datetime(2026, 5, 4, 16, 0), 2),
            ClockEvent(1, 501, "P", "I", "", 3, datetime.datetime(2026, 5, 5, 8, 0), 1),
        ]
        patch("hr.views.get_clock_events", return_value=dogadjaji).start()
        self.addCleanup(patch.stopall)

    def strana(self):
        return self.client.get(reverse("hr:work_time_sheet"), {"month": 5, "year": 2026})

    def posalji(self, dan, tekst):
        return self.client.post(reverse("hr:work_time_sheet"),
                                {"action": "komentar_prolaza", "month": 5, "year": 2026, "dan": dan, "tekst": tekst})

    def test_komentar_se_nudi_samo_za_problem_i_radni_dan_bez_prolaza(self):
        redovi = {r["day"]: r for r in self.strana().context["clock_attendance_rows"]}
        self.assertFalse(redovi[4]["moze_komentar"])   # u redu
        self.assertTrue(redovi[5]["moze_komentar"])    # problem
        self.assertTrue(redovi[6]["moze_komentar"])    # sreda bez prolaza
        self.assertFalse(redovi[2]["moze_komentar"])   # subota
        self.assertFalse(redovi[1]["moze_komentar"])   # 1. maj, praznik

    def test_upis_izmena_brisanje_i_prilog(self):
        odgovor = self.posalji(5, "  Zaboravio   karticu na izlazu ")
        self.assertRedirects(odgovor, reverse("hr:work_time_sheet") + "?month=5&year=2026#evidencija-prolaza",
                             fetch_redirect_response=False)
        komentar = KomentarProlaza.objects.get(employee=self.employee, datum=datetime.date(2026, 5, 5))
        self.assertEqual((komentar.tekst, komentar.created_by), ("Zaboravio karticu na izlazu", self.user))
        self.assertContains(self.strana(), "Zaboravio karticu na izlazu")
        self.posalji(5, "Teren u Obrenovcu")
        komentar.refresh_from_db()
        self.assertEqual(komentar.tekst, "Teren u Obrenovcu")
        sheet = WorkTimeSheet.objects.get(employee=self.employee, year=2026, month=5)
        prilog = self.client.get(reverse("hr:work_time_sheet_attendance_print", args=[sheet.pk]))
        self.assertContains(prilog, "Teren u Obrenovcu")
        self.posalji(5, "   ")
        self.assertFalse(KomentarProlaza.objects.exists())

    def test_odobrena_lista_je_zakljucana_i_neispravan_dan(self):
        self.strana()
        WorkTimeSheet.objects.filter(employee=self.employee).update(status=WorkTimeSheet.Status.APPROVED)
        self.posalji(5, "Kasno")
        self.assertFalse(KomentarProlaza.objects.exists())
        WorkTimeSheet.objects.filter(employee=self.employee).update(status=WorkTimeSheet.Status.DRAFT)
        self.posalji(32, "Nema tog dana")
        self.assertFalse(KomentarProlaza.objects.exists())

    def test_tudja_lista_samo_uz_dozvolu(self):
        drugi = korisnik("drugi")
        self.client.force_login(drugi)
        adresa = reverse("hr:employee_work_time_sheet", args=[self.employee.pk])
        odgovor = self.client.post(adresa, {"action": "komentar_prolaza", "month": 5, "year": 2026, "dan": 5, "tekst": "x"})
        self.assertEqual(odgovor.status_code, 403)
        self.assertFalse(KomentarProlaza.objects.exists())


class StepenSpremeTests(TestCase):
    def test_razvrstavanje_po_zanimanju_pa_skoli(self):
        for zanimanje, skola, stepen in (
                ("doktor tehn.nauka - gradj.", "", "VIII"), ("dipl.inz.gradjevinarstva", "", "VII"),
                ("strukovni master inz.gradj.", "", "VII"), ("STRUKOVNI MASTER INŽ. GRAÐ.", "", "VII"),
                ("strukovni inženjer mašinstva", "", "VI"), ("inzenjer gradjevinarstva", "", "VI"),
                ("metaloglodac-specijalista", "", "V"), ("gradjevinski tehnicar", "", "IV"),
                ("ugostiteljski tehnièar", "", "IV"), ("mat.gimn.matem.ili prir.smera", "", "IV"),
                ("vozac", "", "III"), ("lice bez zanim. i str.spreme", "", "I–II"),
                ("", "GRADJEVINSKI FAKULTET", "VII"), ("", "VISA MASINSKA SKOLA", "VI"),
                ("", "", "Nije razvrstano")):
            with self.subTest(zanimanje=zanimanje, skola=skola):
                self.assertEqual(stepen_spreme(zanimanje, skola)[0], stepen)


class AnalitikaTests(TestCase):
    def setUp(self):
        dan = datetime.date(2026, 10, 5)
        self.dan = dan
        zaposleni(1, pol="Z", rodjen=datetime.date(1996, 1, 1), zanimanje="dipl.inz.gradjevinarstva")      # 30
        zaposleni(2, pol="M", rodjen=datetime.date(1981, 12, 1), zanimanje="gradjevinski tehnicar")         # 44
        zaposleni(3, pol="M", rodjen=datetime.date(1960, 1, 1), zanimanje="doktor hem.nauka",               # 66
                  zaposlen=datetime.date(1990, 1, 1), oj="82", status="Na odredjeno vreme")
        zaposleni(4, pol="F", rodjen=datetime.date(1900, 1, 1), zanimanje="vozac")                         # bez starosti
        zaposleni(5, pol="M", rodjen=datetime.date(1970, 1, 1), aktivan=False)                             # neaktivan

    def test_pokazatelji(self):
        a = analitika(Employee.objects.filter(is_active=True), self.dan)
        s = a["sazetak"]
        self.assertEqual((a["ukupno"], s["zene"], s["muski"], s["bez_starosti"]), (4, 2, 2, 1))
        self.assertEqual((s["prosek"], s["medijana"], s["najmladji"], s["najstariji"]), (Decimal("46.7"), Decimal("44"), 30, 66))
        self.assertEqual((s["prosek_zene"], s["prosek_muski"], s["pred_penzijom"]), (Decimal("30.0"), Decimal("55.0"), 1))
        rasponi = {r["naziv"]: (r["ukupno"], r["zene"], r["muski"]) for r in a["starosni"]}
        self.assertEqual((rasponi["30–39"], rasponi["40–49"], rasponi["65 i više"]), ((1, 1, 0), (1, 0, 1), (1, 0, 1)))
        self.assertEqual({r["oznaka"]: r["ukupno"] for r in a["stepeni"]}, {"VIII": 1, "VII": 1, "IV": 1, "III": 1})
        self.assertEqual(s["visoka"], 2)
        self.assertEqual({r["naziv"]: r["ukupno"] for r in a["odnos"]}, {"Na neodredjeno vreme": 3, "Na odredjeno vreme": 1})
        ukrstanje = {r["oznaka"]: r["rasponi"] for r in a["ukrstanje"]}
        self.assertEqual(sum(ukrstanje["III"]), 0)  # vozač bez ispravnog datuma rođenja

    def test_ekran_pdf_excel_i_dozvola(self):
        bez = korisnik("bez-analitike")
        self.client.force_login(bez)
        self.assertEqual(self.client.get(reverse("hr:analitika")).status_code, 403)
        self.client.force_login(korisnik("kadrovska", "hr:analitika"))
        odgovor = self.client.get(reverse("hr:analitika"))
        self.assertEqual(odgovor.status_code, 200)
        for tekst in ("Starosna piramida", "Histogram starosti", "Starost po stručnoj spremi", "Staž u Institutu"):
            self.assertContains(odgovor, tekst)
        pdf = self.client.get(reverse("hr:analitika"), {"izvoz": "pdf", "oj": "82"})
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        strane = len(re.findall(rb"/Type /Page[^s]", pdf.content))
        self.assertGreaterEqual(strane, 2)  # zaglavlje i grafikoni na svakoj strani, koliko sadržaja treba
        excel = self.client.get(reverse("hr:analitika"), {"izvoz": "xlsx"})
        knjiga = load_workbook(BytesIO(excel.content))
        self.assertEqual(knjiga.sheetnames, ["Sažetak", "Starost", "Stručna sprema", "Starost po spremi",
                                             "Staž u Institutu", "Organizacione jedinice", "Radni odnos",
                                             "Prijem za stalno", "Razvrstavanje"])
        self.assertEqual(knjiga["Sažetak"]["B6"].value, 4)


class AnalitikaDozvoleTests(TestCase):
    """Od 06.10.2026.: Pravna služba vidi analitiku cele firme; osoba sa dva broja broji se jednom."""

    def setUp(self):
        zaposleni(1, pol="Z", rodjen=datetime.date(1996, 1, 1))
        zaposleni(2, pol="M", rodjen=datetime.date(1981, 12, 1))

    def ukupno(self, user):
        self.client.force_login(user)
        return self.client.get(reverse("hr:analitika")).context["a"]["ukupno"]

    @override_settings(PRAVA_PO_REGISTRU={"kadrovi": True})
    def test_cela_firma_samo_uz_analitika_view_all(self):
        self.assertEqual(self.ukupno(korisnik("bez-obuhvata", "hr:analitika")), 0)  # registar: bez dodele ništa
        self.assertEqual(self.ukupno(korisnik("pravnik", "hr:analitika", "hr:analitika_view_all")), 2)

    def test_osoba_sa_dva_aktivna_broja_je_jedan_zapis(self):
        from hr.services.osobe import povezi_osobu

        prvi = Employee.objects.get(employee_code=1)
        drugi = Employee.objects.get(employee_code=2)
        for e in (prvi, drugi):
            e.personal_number = "0101990710022"
            e.save(update_fields=["personal_number"])
            povezi_osobu(e)
        self.assertEqual(self.ukupno(korisnik("kadrovska", "hr:analitika")), 1)

    def test_sinhronizacija_daje_analitiku_kadrovima_i_pravnoj_sluzbi(self):
        from core.permissions import sync_permission_codes

        sync_permission_codes()
        kadrovi, pravna = Role.objects.get(slug="kadrovi"), Role.objects.get(slug="pravna")
        self.assertTrue(kadrovi.permissions.filter(code="hr:analitika").exists())
        self.assertFalse(kadrovi.permissions.filter(code="hr:analitika_view_all").exists())  # Kadrovi po obuhvatu
        self.assertEqual(set(pravna.permissions.filter(code__startswith="hr:").values_list("code", flat=True)),
                         {"hr:analitika", "hr:analitika_view_all", "hr:rodna_ravnopravnost", "hr:rodna_organi"})
        self.assertTrue(kadrovi.permissions.filter(code="hr:rodna_ravnopravnost").exists())


class PrijemZaStalnoTests(TestCase):
    """Od 09.12.2026.: prijem za stalno (ugovor na neodređeno) po godinama, ceo Institut uz analitika_view_all."""

    def setUp(self):
        from .models import UgovorZaposlenog

        self.dan = datetime.date(2026, 12, 9)
        a, b = zaposleni(1, pol="F"), zaposleni(2, pol="M")
        bivsi = zaposleni(3, pol="M", aktivan=False)

        def period(e, rb, od, neodredjeno, aktivan=True, code=None, kategorija="radni_odnos", ime=""):
            UgovorZaposlenog.objects.create(
                employee_code=code or e.employee_code, redni_broj=rb, employee=e, datum_od=od,
                na_neodredjeno=neodredjeno, radnik_aktivan=aktivan, kategorija=kategorija, ime_prezime=ime)

        period(a, 1, datetime.date(2022, 3, 1), False)          # određeno, pa
        period(a, 2, datetime.date(2024, 3, 1), True, ime="Ana Anić")  # za stalno 2024 — prevedena
        period(b, 1, datetime.date(2024, 9, 1), True, ime="Bora Borić")  # odmah na neodređeno 2024
        period(bivsi, 1, datetime.date(2019, 1, 1), True, aktivan=False)  # otišao, ali je primljen 2019
        period(None, 1, datetime.date(1900, 1, 1), True, code=99)         # datum nije upisan, nije u Floti
        period(b, 9, datetime.date(2025, 1, 1), True, kategorija="van_radnog_odnosa")  # ne broji se

    def test_obracun_po_godinama(self):
        from .models import UgovorZaposlenog
        from .services.analitika import prijemi_za_stalno

        periodi = UgovorZaposlenog.objects.filter(kategorija="radni_odnos").values_list(
            "employee_code", "datum_od", "na_neodredjeno", "radnik_aktivan", "employee__gender", "ime_prezime")
        p = prijemi_za_stalno(periodi, self.dan)
        godine = {r["godina"]: r for r in p["godine"]}
        self.assertEqual(list(godine), [2024, 2019])
        self.assertEqual({k: godine[2024][k] for k in ("ukupno", "prevedeno", "odmah", "zene", "muski", "radi")},
                         {"ukupno": 2, "prevedeno": 1, "odmah": 1, "zene": 1, "muski": 1, "radi": 2})
        self.assertEqual((godine[2019]["ukupno"], godine[2019]["radi"]), (1, 0))  # bivši radnik se broji
        self.assertEqual((p["nepoznat"]["ukupno"], p["ukupno"]), (1, 4))
        self.assertEqual((p["od_godine5"], p["poslednjih5"]), (2022, 2))
        self.assertEqual([r["godina"] for r in p["grafikon"]][-1], 2026)
        self.assertEqual(len(p["grafikon"]), 15)
        # Spisak primljenih po godini, po datumu prijema; bez imena u bazi — šifra radnika.
        self.assertEqual([(o["ime"], o["datum"], o["prevedeno"], o["radi"]) for o in godine[2024]["osobe"]],
                         [("Ana Anić", datetime.date(2024, 3, 1), True, True),
                          ("Bora Borić", datetime.date(2024, 9, 1), False, True)])
        self.assertEqual([(o["ime"], o["datum"]) for o in p["nepoznat"]["osobe"]], [("šifra 99", None)])
        # Bez imena (stari poziv sa pet polja) spisak i dalje radi.
        bez_imena = prijemi_za_stalno([t[:5] for t in periodi], self.dan)
        self.assertEqual(bez_imena["godine"][0]["osobe"][0]["ime"], "šifra 1")

    @override_settings(ALLOWED_HOSTS=["testserver"], PRAVA_PO_REGISTRU={"kadrovi": True})
    def test_ceo_institut_samo_uz_analitika_view_all(self):
        self.client.force_login(korisnik("bez-obuhvata", "hr:analitika"))
        p = self.client.get(reverse("hr:analitika")).context["a"]["prijemi"]
        self.assertEqual((p["obuhvat"], p["ukupno"]), ("vaš obuhvat", 0))
        self.client.force_login(korisnik("pravnik", "hr:analitika", "hr:analitika_view_all"))
        odgovor = self.client.get(reverse("hr:analitika"))
        p = odgovor.context["a"]["prijemi"]
        self.assertEqual((p["obuhvat"], p["ukupno"]), ("ceo Institut", 4))
        self.assertContains(odgovor, "Prijem za stalno po godinama")
        self.assertContains(odgovor, "Spisak primljenih po godinama")
        self.assertContains(odgovor, "<td>Ana Anić</td><td>01.03.2024.</td><td>prevedeno sa određenog</td>", html=False)
        self.assertContains(odgovor, "2024. <span")
        pdf = self.client.get(reverse("hr:analitika"), {"izvoz": "pdf"})
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        knjiga = load_workbook(BytesIO(self.client.get(reverse("hr:analitika"), {"izvoz": "xlsx"}).content))
        list_ = knjiga["Prijem za stalno"]
        vrednosti = [[c.value for c in red] for red in list_.iter_rows() if red[0].value in (2019, 2024)]
        self.assertEqual(vrednosti, [[2019, 1, 0, 1, 0, 1, 0], [2024, 2, 1, 1, 1, 1, 2]])
