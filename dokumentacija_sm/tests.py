"""Dokumentacija SM, faza 1 (plan 3.13a): pristup, objava, povlačenje, fajlovi van MEDIA_ROOT, izvoz, uvoz."""
import datetime
import io
import re
import json
import shutil
import tempfile
from pathlib import Path

import openpyxl
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import PermissionCode, Role, RolePermission
from dokumentacija_sm import dozvole, services
from dokumentacija_sm.models import Dokument, Izdanje

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
DAN = datetime.date(2026, 12, 4)


def uloga(slug, kodovi):
    role = Role.objects.create(name=slug, slug=slug)
    for kod in kodovi:
        RolePermission.objects.create(role=role, permission=PermissionCode.objects.get_or_create(code=kod)[0])
    return role


def pdf(naziv="dok.pdf", sadrzaj=PDF):
    return SimpleUploadedFile(naziv, sadrzaj, content_type="application/pdf")


class SkladisteMixin:
    def setUp(self):
        super().setUp()
        self.skladiste = tempfile.mkdtemp(prefix="dsm-test-")
        self.addCleanup(shutil.rmtree, self.skladiste, ignore_errors=True)
        podesavanja = override_settings(DOKUMENTACIJA_SM_STORAGE_ROOT=self.skladiste)
        podesavanja.enable()
        self.addCleanup(podesavanja.disable)

    def izdanje(self, dokument, oznaka, *, sadrzaj=PDF, izvorni=None):
        i = Izdanje(dokument=dokument, oznaka=oznaka)
        services.sacuvaj_fajl(i, "pdf", io.BytesIO(sadrzaj), naziv=f"{dokument.oznaka} {oznaka}.pdf")
        if izvorni:
            services.sacuvaj_fajl(i, "izvorni_fajl", io.BytesIO(b"PK\x03\x04word"), naziv=izvorni)
        i.save()
        return i


class KorisniciMixin(SkladisteMixin):
    def setUp(self):
        super().setUp()
        User = get_user_model()
        self.zaposleni = User.objects.create_user("radnik", password="x")
        self.zaposleni.roles.add(uloga("zaposleni", dozvole.CITANJE))
        self.urednik = User.objects.create_user("marija", password="x")
        self.urednik.roles.add(uloga(dozvole.UREDNIK_SLUG, dozvole.kodovi_modula()))
        self.bez_uloge = User.objects.create_user("spoljni", password="x")
        self.ip15 = Dokument.objects.create(oznaka="IP 15", naziv="Nabavka", vrsta=Dokument.Vrsta.PROCEDURA)
        self.iz050 = Dokument.objects.create(oznaka="IZ 050", naziv="Zahtev za nabavku", vrsta=Dokument.Vrsta.OBRAZAC,
                                             proistice_iz=self.ip15)
        self.ip15_i8 = self.izdanje(self.ip15, "i8", izvorni="IP 15.docx")
        services.objavi(self.ip15_i8, datum_odobrenja=DAN, odobrio="GD", korisnik=self.urednik)
        self.iz050_i4 = self.izdanje(self.iz050, "i4", izvorni="IZ 050.xlsx")
        services.objavi(self.iz050_i4, datum_odobrenja=DAN, odobrio="GD", korisnik=self.urednik)
        self.ip15_i8.refresh_from_db()


class ObjavaTests(KorisniciMixin, TestCase):
    def test_objava_povlaci_prethodno_izdanje(self):
        i9 = self.izdanje(self.ip15, "i9", sadrzaj=PDF + b"%i9")
        services.objavi(i9, datum_odobrenja=DAN, odobrio="GD", korisnik=self.urednik)
        self.ip15_i8.refresh_from_db()
        i9.refresh_from_db()
        self.assertEqual(self.ip15_i8.status, Izdanje.POVUCENO)
        self.assertIsNotNone(self.ip15_i8.povuceno)
        self.assertEqual(i9.status, Izdanje.VAZECE)
        self.assertEqual(i9.objavio, self.urednik)
        self.assertEqual(self.ip15.izdanja.filter(status=Izdanje.VAZECE).count(), 1)

    def test_objavljuje_se_samo_nacrt(self):
        with self.assertRaises(ValidationError):
            services.objavi(self.ip15_i8, datum_odobrenja=DAN, odobrio="", korisnik=self.urednik)

    def test_baza_ne_dozvoljava_dva_vazeca_izdanja(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Izdanje.objects.create(dokument=self.ip15, oznaka="i10", status=Izdanje.VAZECE)

    def test_objavljeno_izdanje_se_ne_brise(self):
        with self.assertRaises(ValidationError):
            services.obrisi_nacrt(self.ip15_i8, korisnik=self.urednik)
        self.assertTrue(Izdanje.objects.filter(pk=self.ip15_i8.pk).exists())

    def test_brisanje_nacrta_brise_i_fajl(self):
        nacrt = self.izdanje(self.ip15, "i9")
        putanja = Path(nacrt.pdf.path)
        self.assertTrue(putanja.exists())
        with self.captureOnCommitCallbacks(execute=True):
            services.obrisi_nacrt(nacrt, korisnik=self.urednik)
        self.assertFalse(Izdanje.objects.filter(pk=nacrt.pk).exists())
        self.assertFalse(putanja.exists())

    def test_povlacenje_dokumenta(self):
        services.povuci(self.ip15, razlog="Spojeno sa IP 17", korisnik=self.urednik)
        self.ip15.refresh_from_db()
        self.ip15_i8.refresh_from_db()
        self.assertEqual(self.ip15.status, Dokument.STATUS_POVUCEN)
        self.assertEqual(self.ip15_i8.status, Izdanje.POVUCENO)
        self.assertNotIn(self.ip15, services.dokumenti())
        with self.assertRaises(ValidationError):
            services.povuci(self.ip15, razlog="opet", korisnik=self.urednik)

    def test_objava_vraca_povucen_dokument(self):
        services.povuci(self.ip15, razlog="greška", korisnik=self.urednik)
        services.objavi(self.izdanje(self.ip15, "i9"), datum_odobrenja=DAN, odobrio="", korisnik=self.urednik)
        self.ip15.refresh_from_db()
        self.assertEqual(self.ip15.status, Dokument.STATUS_VAZECI)

    def test_fajlovi_su_van_media_root(self):
        self.assertTrue(Path(self.ip15_i8.pdf.path).is_relative_to(Path(self.skladiste)))
        self.assertFalse(Path(self.ip15_i8.pdf.path).is_relative_to(Path(settings.MEDIA_ROOT)))
        with self.assertRaises(ValueError):
            self.ip15_i8.pdf.url


class PristupTests(KorisniciMixin, TestCase):
    def fajl(self, izdanje, vrsta="pdf"):
        return self.client.get(reverse("dokumentacija_sm:fajl", args=[izdanje.pk, vrsta]))

    def test_zaposleni_vidi_spisak_i_vazeci_pdf(self):
        self.client.force_login(self.zaposleni)
        r = self.client.get(reverse("dokumentacija_sm:spisak"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "IP 15")
        self.assertNotContains(r, "Novi dokument")
        r = self.fajl(self.ip15_i8)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertEqual(b"".join(r.streaming_content), PDF)
        self.assertEqual(self.client.get(reverse("dokumentacija_sm:dokument", args=[self.ip15.pk])).status_code, 200)

    def test_zaposleni_ne_vidi_nacrt_povuceno_ni_word_procedure(self):
        nacrt = self.izdanje(self.ip15, "i9")
        self.client.force_login(self.zaposleni)
        self.assertEqual(self.fajl(nacrt).status_code, 404)
        self.assertEqual(self.fajl(self.ip15_i8, "izvorni").status_code, 404)
        r = self.client.get(reverse("dokumentacija_sm:dokument", args=[self.ip15.pk]))
        self.assertNotContains(r, "Nacrti")
        services.objavi(nacrt, datum_odobrenja=DAN, odobrio="", korisnik=self.urednik)
        self.assertEqual(self.fajl(self.ip15_i8).status_code, 404)  # sada povučeno

    def test_fajl_koji_nedostaje_u_skladistu_daje_poruku_u_okviru(self):
        # Na serveru bez prekopiranog skladišta: 404 sa porukom koju okvir sme da prikaže (ne ERR_BLOCKED_BY_RESPONSE).
        self.ip15_i8.pdf.storage.delete(self.ip15_i8.pdf.name)
        self.client.force_login(self.zaposleni)
        with self.assertLogs("dokumentacija_sm.views", level="ERROR"):
            r = self.fajl(self.ip15_i8)
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r["X-Frame-Options"], "SAMEORIGIN")
        self.assertContains(r, "nije pronađen u skladištu", status_code=404)
        self.assertEqual(self.fajl(self.ip15_i8, "nesto")["X-Frame-Options"], "SAMEORIGIN")

    def test_zaposleni_preuzima_obrazac(self):
        self.client.force_login(self.zaposleni)
        r = self.fajl(self.iz050_i4, "izvorni")
        self.assertEqual(r.status_code, 200)
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertIn("IZ 050.xlsx", r["Content-Disposition"])

    def test_zaposleni_ne_otvara_povucen_dokument(self):
        services.povuci(self.ip15, razlog="x", korisnik=self.urednik)
        self.client.force_login(self.zaposleni)
        self.assertEqual(self.client.get(reverse("dokumentacija_sm:dokument", args=[self.ip15.pk])).status_code, 404)

    def test_zaposleni_nema_radnje_urednika(self):
        self.client.force_login(self.zaposleni)
        for ime, args in (("dokument_novi", []), ("izdanje_novo", [self.ip15.pk]), ("povuci", [self.ip15.pk]),
                          ("izvoz", [])):
            self.assertEqual(self.client.get(reverse(f"dokumentacija_sm:{ime}", args=args)).status_code, 403, ime)
        r = self.client.post(reverse("dokumentacija_sm:izdanje_objavi", args=[self.ip15_i8.pk]), {"datum_odobrenja": "2026-12-05"})
        self.assertEqual(r.status_code, 403)

    def test_korisnik_bez_uloge_ne_vidi_nista(self):
        self.client.force_login(self.bez_uloge)
        self.assertEqual(self.client.get(reverse("dokumentacija_sm:spisak")).status_code, 403)
        self.assertEqual(self.fajl(self.ip15_i8).status_code, 403)

    def test_urednik_vidi_stara_izdanja_i_word(self):
        nacrt = self.izdanje(self.ip15, "i9")
        services.objavi(nacrt, datum_odobrenja=DAN, odobrio="", korisnik=self.urednik)
        self.client.force_login(self.urednik)
        self.assertEqual(self.fajl(self.ip15_i8).status_code, 200)
        self.assertEqual(self.fajl(self.ip15_i8, "izvorni").status_code, 200)

    def test_pdf_se_moze_prikazati_u_okviru_stranice(self):
        self.client.force_login(self.zaposleni)
        self.assertEqual(self.fajl(self.ip15_i8)["X-Frame-Options"], "SAMEORIGIN")


class PreuzimanjeBezLoaderaTests(KorisniciMixin, TestCase):
    """`base.html` pali loader na klik na link; preuzimanje ne menja stranicu, pa bi loader ostao upaljen.

    Svaki link ka fajlu ili izvozu mora imati `download` (preuzimanje) ili `target="_blank"` (PDF u novoj kartici).
    """

    def linkovi_bez_zastite(self, url):
        html = self.client.get(url).content.decode()
        return [a for a in re.findall(r"<a\s[^>]*>", html)
                if re.search(r'href="[^"]*/dokumentacija-sm/(izdanje/\d+/fajl/|izvoz/\?lista=(vazeci|izdanja)")', a)
                and " download" not in a and 'target="_blank"' not in a]

    def test_linkovi_za_preuzimanje_ne_pale_loader(self):
        nacrt = self.izdanje(self.ip15, "i9", izvorni="IP 15 i9.docx")
        self.client.force_login(self.urednik)
        for url in (reverse("dokumentacija_sm:spisak"), reverse("dokumentacija_sm:dokument", args=[self.ip15.pk]),
                    reverse("dokumentacija_sm:dokument", args=[self.iz050.pk])):
            with self.subTest(url=url):
                self.assertEqual(self.linkovi_bez_zastite(url), [])
        self.assertTrue(nacrt.izvorni_fajl)


class BocnaNavigacijaTests(KorisniciMixin, TestCase):
    def test_detalj_ima_drvo_po_vrstama_sa_otvorenom_vrstom_i_oznacenim_dokumentom(self):
        bez_vazeceg = Dokument.objects.create(oznaka="IZ 099", naziv="Bez izdanja", vrsta=Dokument.Vrsta.OBRAZAC)
        self.client.force_login(self.zaposleni)
        r = self.client.get(reverse("dokumentacija_sm:dokument", args=[self.iz050.pk]))
        html = r.content.decode()
        nav = html[html.index('<aside class="dsm-nav'):]
        nav = nav[:nav.index("</aside>")]
        self.assertIn('<details class="dsm-nav-grupa" open>', nav)
        self.assertEqual(nav.count(" open>"), 1)  # otvorena samo vrsta otvorenog dokumenta
        self.assertIn('class="aktivan" aria-current="page">IZ 050<', nav)
        self.assertIn(">IP 15<", nav)
        self.assertNotIn(bez_vazeceg.oznaka, nav)  # zaposleni ne vidi dokument bez važećeg izdanja


class UrednikTests(KorisniciMixin, TestCase):
    def test_tok_novi_dokument_nacrt_objava(self):
        self.client.force_login(self.urednik)
        r = self.client.post(reverse("dokumentacija_sm:dokument_novi"),
                             {"oznaka": " IU  05 ", "naziv": "Upravljanje voznim parkom", "vrsta": "uputstvo",
                              "redosled": 0})
        dokument = Dokument.objects.get(oznaka="IU 05")
        self.assertRedirects(r, reverse("dokumentacija_sm:izdanje_novo", args=[dokument.pk]))
        r = self.client.post(reverse("dokumentacija_sm:izdanje_novo", args=[dokument.pk]),
                             {"oznaka": "i3", "opis_izmene": "Novi šablon", "pdf": pdf("IU 05.pdf")})
        self.assertRedirects(r, reverse("dokumentacija_sm:dokument", args=[dokument.pk]))
        izdanje = dokument.izdanja.get()
        self.assertEqual(izdanje.status, Izdanje.NACRT)
        self.assertEqual(izdanje.pdf_naziv, "IU 05.pdf")
        self.assertEqual(len(izdanje.sha256_pdf), 64)
        r = self.client.post(reverse("dokumentacija_sm:izdanje_objavi", args=[izdanje.pk]),
                             {"datum_odobrenja": "2026-12-05", "odobrio": "Generalni direktor"})
        izdanje.refresh_from_db()
        self.assertEqual(izdanje.status, Izdanje.VAZECE)
        self.assertEqual(izdanje.datum_odobrenja, datetime.date(2026, 12, 5))
        self.client.force_login(self.zaposleni)
        r = self.client.get(reverse("dokumentacija_sm:novo"))
        self.assertContains(r, "Upravljanje voznim parkom")

    def test_odbija_fajl_koji_nije_pdf_i_dupliranu_oznaku(self):
        self.client.force_login(self.urednik)
        url = reverse("dokumentacija_sm:izdanje_novo", args=[self.ip15.pk])
        r = self.client.post(url, {"oznaka": "i9", "pdf": pdf("x.pdf", b"nije pdf")})
        self.assertContains(r, "nije ispravan PDF")
        r = self.client.post(url, {"oznaka": "i8", "pdf": pdf()})
        self.assertContains(r, "već ima izdanje")
        r = self.client.post(url, {"oznaka": "i9", "pdf": pdf(), "izvorni": SimpleUploadedFile("x.exe", b"MZ")})
        self.assertContains(r, "Word")
        self.assertFalse(self.ip15.izdanja.filter(oznaka="i9").exists())

    def test_upozorenje_za_isti_pdf(self):
        self.client.force_login(self.urednik)
        r = self.client.post(reverse("dokumentacija_sm:izdanje_novo", args=[self.ip15.pk]),
                             {"oznaka": "i9", "pdf": pdf()}, follow=True)
        self.assertContains(r, "Isti PDF već postoji u izdanju i8")

    def test_dupla_oznaka_dokumenta_nije_dozvoljena(self):
        self.client.force_login(self.urednik)
        r = self.client.post(reverse("dokumentacija_sm:dokument_novi"),
                             {"oznaka": "IP 15", "naziv": "Drugi", "vrsta": "procedura", "redosled": 0})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Dokument.objects.filter(oznaka="IP 15").count(), 1)
        for naziv in ("Politika IMS", "Politika nepristrasnosti"):
            self.client.post(reverse("dokumentacija_sm:dokument_novi"),
                             {"oznaka": "", "naziv": naziv, "vrsta": "politika", "redosled": 0})
        self.assertEqual(Dokument.objects.filter(oznaka="").count(), 2)

    def test_izvoz_iz004_i_iz006(self):
        services.objavi(self.izdanje(self.ip15, "i9", sadrzaj=PDF + b"9"), datum_odobrenja=DAN, odobrio="",
                        korisnik=self.urednik)
        self.izdanje(self.ip15, "i10", sadrzaj=PDF + b"10")  # nacrt ne ulazi u izvoz
        self.client.force_login(self.urednik)
        r = self.client.get(reverse("dokumentacija_sm:izvoz"), {"lista": "vazeci"})
        redovi = [tuple(c for c in red if c is not None) for red in
                  openpyxl.load_workbook(io.BytesIO(r.content)).active.iter_rows(values_only=True)]
        self.assertIn(("Procedure", "IP 15", "Nabavka", "i9", "04.12.2026."), redovi)
        r = self.client.get(reverse("dokumentacija_sm:izvoz"), {"lista": "izdanja"})
        tekst = str(list(openpyxl.load_workbook(io.BytesIO(r.content)).active.iter_rows(values_only=True)))
        self.assertIn("i8", tekst)
        self.assertIn("Povučeno", tekst)
        self.assertNotIn("i10", tekst)
        r = self.client.get(reverse("dokumentacija_sm:izvoz"), {"lista": "vazeci", "format": "stampa"})
        self.assertContains(r, "Lista važećih dokumenata (IZ 004)")


class DozvoleTests(TestCase):
    def test_sync_daje_citanje_zaposlenima_i_sve_uredniku(self):
        from core.permissions import sync_permission_codes

        sync_permission_codes()
        zaposleni = Role.objects.get(slug="zaposleni")
        urednik = Role.objects.get(slug=dozvole.UREDNIK_SLUG)
        kod_zaposlenog = set(zaposleni.permissions.values_list("code", flat=True))
        self.assertTrue(set(dozvole.CITANJE) <= kod_zaposlenog)
        self.assertNotIn("dokumentacija_sm:izdanje_objavi", kod_zaposlenog)
        self.assertNotIn(dozvole.SVE, kod_zaposlenog)
        self.assertEqual(set(urednik.permissions.values_list("code", flat=True)), set(dozvole.kodovi_modula()))
        self.assertTrue(Role.objects.get(slug="uprava").permissions.filter(code=dozvole.SVE).exists())

    def test_citanje_ima_svaka_aktivna_uloga_a_menja_samo_urednik(self):
        from core.permissions import sync_permission_codes

        sekretarijat = Role.objects.create(name="Samo sekretarijat", slug="samo-sekretarijat")
        neaktivna = Role.objects.create(name="Ugašena", slug="ugasena", is_active=False)
        sync_permission_codes()
        kodovi = set(sekretarijat.permissions.values_list("code", flat=True))
        self.assertTrue(set(dozvole.CITANJE) <= kodovi)
        self.assertFalse({"dokumentacija_sm:izdanje_objavi", "dokumentacija_sm:dokument_novi", dozvole.SVE} & kodovi)
        self.assertFalse(neaktivna.permissions.filter(code__startswith="dokumentacija_sm:").exists())
        korisnik = get_user_model().objects.create_user("sekretarica", password="x")
        korisnik.roles.add(sekretarijat)
        self.client.force_login(korisnik)
        self.assertEqual(self.client.get(reverse("dokumentacija_sm:spisak")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dokumentacija_sm:dokument_novi")).status_code, 403)


class UvozTests(SkladisteMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.paket = Path(tempfile.mkdtemp(prefix="dsm-paket-"))
        self.addCleanup(shutil.rmtree, self.paket, ignore_errors=True)
        (self.paket / "pdf").mkdir()
        (self.paket / "izvorni").mkdir()
        for ime in ("IP 15 i8.pdf", "IZ 050 i4.pdf", "Politika.pdf", "IP 22 i5.pdf"):
            (self.paket / "pdf" / ime).write_bytes(PDF + ime.encode())
        (self.paket / "izvorni" / "IZ 050 i4.xlsx").write_bytes(b"PK")
        manifest = {"dokumenti": [
            {"kljuc": "IP 15", "sifra": "IP 15", "naziv": "Nabavka", "vrsta": "PR", "proistice_iz": None,
             "izdanja": [{"oznaka": "i7", "status": "withdrawn", "datum": "2020-01-10", "opis": "staro"},
                         {"oznaka": "i8", "status": "current", "datum": "2023-11-15", "opis": "", "pdf": "pdf/IP 15 i8.pdf"}]},
            {"kljuc": "IZ 050", "sifra": "IZ 050", "naziv": "Zahtev za nabavku", "vrsta": "FR", "proistice_iz": "IP 15",
             "izdanja": [{"oznaka": "i4", "status": "current", "datum": "2023-11-15", "pdf": "pdf/IZ 050 i4.pdf",
                          "izvorni": "izvorni/IZ 050 i4.xlsx"}]},
            {"kljuc": "POL:IMS", "sifra": None, "naziv": "Politika IMS", "vrsta": "QM-POL", "proistice_iz": "IPO 01",
             "izdanja": [{"oznaka": "16.01.2026.", "status": "current", "datum": "2026-01-16", "pdf": "pdf/Politika.pdf"}]},
            {"kljuc": "IP 22", "sifra": "IP 22", "naziv": "Međulaboratorijska poređenja", "vrsta": "PR",
             "izdanja": [{"oznaka": "i5", "status": "withdrawn", "datum": "2026-12-04", "pdf": "pdf/IP 22 i5.pdf"}]},
            {"kljuc": "BZR 01", "sifra": "BZR 01", "naziv": "Opšte uputstvo", "vrsta": "WI", "izdanja": []},
            {"kljuc": "ATS-PA-01", "sifra": "ATS-PA-01", "naziv": "Pravila akreditacije", "vrsta": "EXT-ACC", "izdanja": []},
        ]}
        (self.paket / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    def uvezi(self, *args):
        out = io.StringIO()
        call_command("import_dokumentacija_sm", str(self.paket), *args, stdout=out)
        return out.getvalue()

    def test_proba_nista_ne_upisuje(self):
        izlaz = self.uvezi("--dry-run")
        self.assertIn("Proba", izlaz)
        self.assertEqual(Dokument.objects.count(), 0)
        self.assertFalse(any(Path(self.skladiste).rglob("*.pdf")))

    def test_uvoz_i_ponavljanje(self):
        izlaz = self.uvezi()
        self.assertIn("EXT-ACC nije dokumentacija SM", izlaz)
        ip15 = Dokument.objects.get(oznaka="IP 15")
        self.assertEqual(ip15.vrsta, Dokument.Vrsta.PROCEDURA)
        self.assertEqual(ip15.izdanja.get(status=Izdanje.VAZECE).oznaka, "i8")
        self.assertEqual(ip15.izdanja.get(oznaka="i7").status, Izdanje.POVUCENO)
        iz050 = Dokument.objects.get(oznaka="IZ 050")
        self.assertEqual(iz050.proistice_iz, ip15)
        self.assertEqual(iz050.izdanja.get().izvorni_naziv, "IZ 050 i4.xlsx")
        self.assertEqual(Dokument.objects.get(oznaka="BZR 01").vrsta, Dokument.Vrsta.BZR)
        self.assertEqual(Dokument.objects.get(oznaka="", vrsta=Dokument.Vrsta.POLITIKA).naziv, "Politika IMS")
        self.assertEqual(Dokument.objects.get(oznaka="IP 22").status, Dokument.STATUS_POVUCEN)
        self.assertIsNone(ip15.izdanja.get(oznaka="i8").objavljeno)  # ne ulazi u „Šta je novo”
        broj = (Dokument.objects.count(), Izdanje.objects.count())
        self.uvezi()
        self.assertEqual((Dokument.objects.count(), Izdanje.objects.count()), broj)

    def test_ne_menja_rucno_objavljeno_vazece_izdanje(self):
        self.uvezi()
        ip15 = Dokument.objects.get(oznaka="IP 15")
        manifest = json.loads((self.paket / "manifest.json").read_text(encoding="utf-8"))
        manifest["dokumenti"][0]["izdanja"][1]["oznaka"] = "i8a"
        (self.paket / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        izlaz = self.uvezi()
        self.assertIn("već važi i8", izlaz)
        self.assertEqual(ip15.izdanja.get(status=Izdanje.VAZECE).oznaka, "i8")
