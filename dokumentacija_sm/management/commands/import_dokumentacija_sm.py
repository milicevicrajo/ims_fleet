"""Početni unos Dokumentacije SM iz paketa: `manifest.json` + `pdf/` (+ `izvorni/`).

Oblik paketa je isti kao paket za QMS LIMS 17025 (komanda `seed_dokumentacija_sm` u LIMS-u):
{"dokumenti": [{"kljuc", "sifra", "naziv", "vrsta", "proistice_iz", "izdanja": [
    {"oznaka", "status": current|withdrawn|draft, "datum": "GGGG-MM-DD", "opis", "pdf", "izvorni"}]}]}

Pravila:
- ponovljiva: postojeći dokument (po oznaci, a bez oznake po nazivu i vrsti) i izdanje (po oznaci) se ne dupliraju;
- dokument koji već ima drugo važeće izdanje ne dobija novo važeće — to se objavljuje ručno (prijavljuje se);
- uvezena izdanja nemaju datum objave, pa se ne prikazuju u „Šta je novo”;
- `--dry-run` ništa ne upisuje, ni u bazu ni u skladište.
"""
import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from dokumentacija_sm import services
from dokumentacija_sm.models import Dokument, Izdanje

VRSTE = {"QM-POL": Dokument.Vrsta.POLITIKA, "QM-MAN": Dokument.Vrsta.POSLOVNIK, "PR": Dokument.Vrsta.PROCEDURA,
         "WI": Dokument.Vrsta.UPUTSTVO, "FR": Dokument.Vrsta.OBRAZAC}
STATUSI = {"current": Izdanje.VAZECE, "withdrawn": Izdanje.POVUCENO, "draft": Izdanje.NACRT}


def vrsta_iz(stavka):
    for kljuc in ("vrsta_sm", "vrsta"):
        v = stavka.get(kljuc)
        if v in Dokument.Vrsta.values:
            return v
    v = VRSTE.get(stavka.get("vrsta"))
    if v == Dokument.Vrsta.UPUTSTVO and (stavka.get("sifra") or "").startswith("BZR"):
        return Dokument.Vrsta.BZR
    return v


class Command(BaseCommand):
    help = "Uvozi dokumente i izdanja Dokumentacije SM iz paketa (manifest.json + pdf/)."

    def add_arguments(self, parser):
        parser.add_argument("fascikla", help="Fascikla paketa sa manifest.json")
        parser.add_argument("--dry-run", action="store_true", help="Samo prikaz; ništa se ne upisuje.")
        parser.add_argument("--korisnik", help="Korisničko ime koje se upisuje kao „postavio”.")

    def handle(self, *args, fascikla, dry_run, korisnik=None, **opts):
        koren = Path(fascikla)
        manifest = koren / "manifest.json"
        if not manifest.exists():
            raise CommandError(f"Nema {manifest}.")
        podaci = json.loads(manifest.read_text(encoding="utf-8"))
        stavke = podaci["dokumenti"] if isinstance(podaci, dict) else podaci
        user = None
        if korisnik:
            user = get_user_model().objects.filter(username=korisnik).first()
            if not user:
                raise CommandError(f"Nema korisnika {korisnik}.")
        self.koren, self.dry_run, self.user = koren, dry_run, user
        self.brojac = dict(dokumenti_novi=0, dokumenti_postojeci=0, izdanja_nova=0, izdanja_postojeca=0,
                           preskoceno=0, fajlova=0)
        self.problemi = []
        with transaction.atomic():
            po_kljucu = {}
            for s in stavke:
                d = self._dokument(s)
                if d is not None:
                    po_kljucu[s.get("kljuc") or s.get("sifra") or s["naziv"]] = d
                    if s.get("sifra"):
                        po_kljucu.setdefault(s["sifra"], d)
            for s in stavke:
                d = po_kljucu.get(s.get("kljuc") or s.get("sifra") or s["naziv"])
                roditelj = po_kljucu.get(s.get("proistice_iz") or "")
                if d is not None and roditelj is not None and d.proistice_iz_id is None and roditelj.pk != d.pk:
                    d.proistice_iz = roditelj
                    d.save(update_fields=["proistice_iz"])
            if dry_run:
                transaction.set_rollback(True)
        for k, v in self.brojac.items():
            self.stdout.write(f"{k}: {v}")
        for p in self.problemi:
            self.stdout.write(self.style.WARNING(p))
        self.stdout.write(self.style.SUCCESS("Proba — ništa nije upisano." if dry_run else "Uvoz je završen."))

    def _dokument(self, s):
        vrsta = vrsta_iz(s)
        if not vrsta:
            self.brojac["preskoceno"] += 1
            self.problemi.append(f"{s.get('sifra') or s['naziv']}: vrsta {s.get('vrsta')} nije dokumentacija SM — preskočeno.")
            return None
        oznaka = (s.get("sifra") or "").strip()
        qs = Dokument.objects.filter(oznaka=oznaka) if oznaka else Dokument.objects.filter(
            oznaka="", naziv__iexact=s["naziv"], vrsta=vrsta)
        dokument = qs.first()
        if dokument:
            self.brojac["dokumenti_postojeci"] += 1
        else:
            dokument = Dokument.objects.create(oznaka=oznaka, naziv=s["naziv"].strip(), vrsta=vrsta,
                                               kreirao=self.user, izmenio=self.user)
            self.brojac["dokumenti_novi"] += 1
        izdanja = s.get("izdanja") or []
        tekuca = [i for i in izdanja if i.get("status") == "current"]
        if len(tekuca) > 1:
            self.problemi.append(f"{dokument}: više tekućih izdanja u paketu — uvezena su kao povučena osim poslednjeg.")
        for i in izdanja:
            self._izdanje(dokument, i, tekuca[-1] if tekuca else None)
        if not dokument.izdanja.filter(status__in=[Izdanje.VAZECE, Izdanje.NACRT]).exists() \
                and dokument.status == Dokument.STATUS_VAZECI and izdanja:
            poslednje = max((i.get("datum") or "" for i in izdanja), default="")
            dokument.status = Dokument.STATUS_POVUCEN
            dokument.povucen_datum = poslednje or None
            dokument.povucen_razlog = "Povučen pre uvoza (prema paketu)."
            dokument.save()
        return dokument

    def _izdanje(self, dokument, i, tekuce):
        oznaka = str(i["oznaka"]).strip()
        if dokument.izdanja.filter(oznaka=oznaka).exists():
            self.brojac["izdanja_postojeca"] += 1
            return
        status = STATUSI.get(i.get("status"), Izdanje.POVUCENO)
        if status == Izdanje.VAZECE and i is not tekuce:
            status = Izdanje.POVUCENO
        if status == Izdanje.VAZECE:
            postojece = dokument.izdanja.filter(status=Izdanje.VAZECE).first()
            if postojece:
                self.problemi.append(f"{dokument}: već važi {postojece.oznaka}; izdanje {oznaka} iz paketa nije "
                                     "uvezeno — objavite ga ručno ako treba.")
                self.brojac["preskoceno"] += 1
                return
        izdanje = Izdanje(dokument=dokument, oznaka=oznaka, status=status, datum_odobrenja=i.get("datum") or None,
                          opis_izmene=(i.get("opis") or "").strip(), postavio=self.user)
        for kljuc, polje in (("pdf", "pdf"), ("izvorni", "izvorni_fajl")):
            if not i.get(kljuc):
                continue
            putanja = self.koren / i[kljuc]
            if not putanja.exists():
                self.problemi.append(f"{dokument} {oznaka}: nema fajla {i[kljuc]}.")
                continue
            self.brojac["fajlova"] += 1
            if not self.dry_run:
                with putanja.open("rb") as f:
                    services.sacuvaj_fajl(izdanje, polje, f, naziv=putanja.name)
        if status == Izdanje.VAZECE and not izdanje.pdf and not self.dry_run:
            self.problemi.append(f"{dokument} {oznaka}: važeće izdanje bez PDF-a.")
        izdanje.save()
        self.brojac["izdanja_nova"] += 1
