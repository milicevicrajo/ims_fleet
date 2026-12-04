"""Kadrovi → Popuni za drugog radnu listu (od 02.12.2026.): uloga sa dodelom na čvor registra."""
import datetime

from django.contrib.auth import get_user_model
from django.urls import reverse

from hr.access import visible_employees, zaposleni_za_popunjavanje
from hr.models import WorkTimeSheet
from hr.test_registar import NA_REGISTRU, radnik
from organizacija.models import DodelaUloge
from organizacija.services.importer import run_import
from organizacija.test_prava import centar, jedinica, uloga_sa_dozvolom
from organizacija.tests import ImportTestCase


def dodeli(korisnik, uloga, **obuhvat):
    korisnik.roles.add(uloga)
    DodelaUloge.objects.create(korisnik=korisnik, uloga=uloga, vazi_od=datetime.date(2026, 1, 1),
                               status=DodelaUloge.STATUS_AKTIVNA, **obuhvat)


@NA_REGISTRU
class PopuniZaDrugogTests(ImportTestCase):
    def setUp(self):
        from core.permissions import sync_popunjavanje_radnih_lista_role

        super().setUp()
        run_import(company=1)
        self.u431, self.u41 = radnik(1, "431"), radnik(3, "41")
        self.ja = radnik(9, "431")
        self.korisnik = get_user_model().objects.create_user("sekretarica", password="x", employee=self.ja)
        self.uloga = sync_popunjavanje_radnih_lista_role()
        dodeli(self.korisnik, self.uloga, cvor_id=jedinica("431"))
        self.client.force_login(self.korisnik)

    def svez(self):
        return get_user_model().objects.get(pk=self.korisnik.pk)

    def lista_url(self, zaposleni):
        return reverse("hr:popuni_za_drugog_lista", args=[zaposleni.pk])

    def podaci(self, lista, action="save"):
        data = {"month": "5", "year": "2026", "action": action, "meal_days": "0", "meal_organizational_unit": "",
                "field_allowance_days": "", "lines-TOTAL_FORMS": "12", "lines-INITIAL_FORMS": "12",
                "lines-MIN_NUM_FORMS": "12", "lines-MAX_NUM_FORMS": "12"}
        for index, red in enumerate(lista.lines.order_by("line_number")):
            p = f"lines-{index}"
            data.update({f"{p}-id": str(red.pk), f"{p}-line_number": str(red.line_number), f"{p}-organizational_unit": "",
                         f"{p}-work_category": "", f"{p}-work_conditions": ""})
            data.update({f"{p}-day_{dan}": "" for dan in range(1, 32)})
        return data

    def test_spisak_sadrzi_samo_zaposlene_iz_dodele(self):
        strana = self.client.get(reverse("hr:popuni_za_drugog"), {"month": 5, "year": 2026})
        self.assertEqual(strana.status_code, 200)
        # sebe nema na spisku — svoju listu popunjava kroz Moju radnu listu
        self.assertEqual([r["zaposleni"] for r in strana.context["redovi"]], [self.u431])
        self.assertContains(strana, self.lista_url(self.u431) + "?month=5&amp;year=2026")
        self.assertContains(strana, "Popuni za drugog radnu listu")  # stavka u bočnom meniju

    def test_popunjava_i_stampa_listu_zaposlenog_iz_obuhvata(self):
        url = self.lista_url(self.u431)
        strana = self.client.get(url, {"month": 5, "year": 2026})
        self.assertEqual(strana.status_code, 200)
        self.assertContains(strana, "Spisak za popunjavanje")
        lista = WorkTimeSheet.objects.get(employee=self.u431, year=2026, month=5)
        odgovor = self.client.post(url, self.podaci(lista))
        self.assertRedirects(odgovor, f"{url}?month=5&year=2026", fetch_redirect_response=False)
        lista.refresh_from_db()
        self.assertEqual((lista.meal_days, lista.updated_by), (0, self.korisnik))
        for ruta in ("hr:work_time_sheet_print", "hr:work_time_sheet_attendance_print"):
            self.assertEqual(self.client.get(reverse(ruta, args=[lista.pk])).status_code, 200, ruta)

    def test_van_obuhvata_i_odobravanje_nisu_dozvoljeni(self):
        self.assertEqual(self.client.get(self.lista_url(self.u41)).status_code, 404)
        self.assertFalse(WorkTimeSheet.objects.filter(employee=self.u41).exists())
        tudja = WorkTimeSheet.objects.create(employee=self.u41, year=2026, month=5)
        self.assertEqual(self.client.get(reverse("hr:work_time_sheet_print", args=[tudja.pk])).status_code, 403)
        moja = WorkTimeSheet.objects.create(employee=self.u431, year=2026, month=5, status=WorkTimeSheet.Status.SUBMITTED)
        self.assertEqual(self.client.post(reverse("hr:work_time_sheet_odobri", args=[moja.pk])).status_code, 403)
        # stara ruta za tuđu listu traži ulogu Radne liste
        self.assertEqual(self.client.get(reverse("hr:employee_work_time_sheet", args=[self.u431.pk])).status_code, 403)

    def test_obuhvat_popunjavanja_i_kadrova_se_ne_mesaju(self):
        kadrovi = uloga_sa_dozvolom("kadrovi-41", "employee_list", "hr:kadrovi_manage")
        dodeli(self.korisnik, kadrovi, cvor_id=centar("41"))
        korisnik = self.svez()
        self.assertEqual(set(visible_employees(korisnik)), {self.u41})
        self.assertEqual(set(zaposleni_za_popunjavanje(korisnik)), {self.u431, self.ja})

    def test_bez_dodele_nema_nikog_a_bez_uloge_nema_ekrana(self):
        DodelaUloge.objects.filter(korisnik=self.korisnik).delete()
        strana = self.client.get(reverse("hr:popuni_za_drugog"))
        self.assertEqual(strana.context["redovi"], [])
        self.assertContains(strana, "Nema zaposlenih za popunjavanje")
        self.korisnik.roles.clear()
        self.assertEqual(self.client.get(reverse("hr:popuni_za_drugog")).status_code, 403)
        self.assertEqual(self.client.get(self.lista_url(self.u431)).status_code, 403)
