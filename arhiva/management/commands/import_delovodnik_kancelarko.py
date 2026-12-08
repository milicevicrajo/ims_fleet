"""Uvoz delovodnika (knjige dokumenata) iz programa Kancelarko.

    manage.py import_delovodnik_kancelarko "delovodnik_info 2025.xlsx" --zakljuci --dry-run
    manage.py import_delovodnik_kancelarko "delovodnik_info 2026.xlsx" --provera

Ulaz je izvoz knjige iz Kancelarka (Knjige dokumenata → Izvoz u Excel). Knjiga se određuje po godini iz datuma.
Ponovni uvoz iste godine dopunjuje i menja upise po broju, ništa ne briše. Uvezena knjiga je samo za čitanje.
`--zakljuci` zaključuje knjigu posle uvoza (prethodna godina). `--provera` posle uvoza poredi izvoz iz aplikacije sa
ulaznim fajlom.
"""
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from arhiva.models import EvidencionaKnjiga
from arhiva.services import kancelarko


class Command(BaseCommand):
    help = "Uvozi delovodnik iz izvoza Kancelarka (delovodnik_info.xlsx)."

    def add_arguments(self, parser):
        parser.add_argument("putanje", nargs="+")
        parser.add_argument("--dry-run", action="store_true", help="Samo proveri i prikaži izveštaj, bez upisa")
        parser.add_argument("--zakljuci", action="store_true", help="Posle uvoza zaključi knjigu (prethodna godina)")
        parser.add_argument("--korisnik", help="Korisničko ime koje se upisuje kao onaj ko je zaključio knjigu")
        parser.add_argument("--provera", action="store_true",
                            help="Posle uvoza uporedi izvoz iz aplikacije sa ulaznim fajlom")

    def handle(self, *args, **opts):
        ko = None
        if opts["korisnik"]:
            ko = get_user_model().objects.filter(username=opts["korisnik"]).first()
            if ko is None:
                raise CommandError(f"Korisnik {opts['korisnik']} ne postoji.")
        for putanja in map(Path, opts["putanje"]):
            if not putanja.exists():
                raise CommandError(f"Fajl ne postoji: {putanja}")
            try:
                izvestaj = kancelarko.uvezi(putanja, ko=ko, zakljuci=opts["zakljuci"], dry_run=opts["dry_run"])
            except ValidationError as exc:
                raise CommandError(f"{putanja.name}: {' '.join(exc.messages)}")
            for linija in izvestaj.linije():
                self.stdout.write(linija)
            if opts["provera"] and not opts["dry_run"]:
                knjiga = EvidencionaKnjiga.objects.get(vrsta=EvidencionaKnjiga.Vrsta.DELOVODNIK,
                                                       godina=izvestaj.godina, oznaka="")
                razlike = kancelarko.uporedi(putanja, knjiga.predmeti.order_by("osnovni_broj"))
                if razlike:
                    self.stdout.write(self.style.ERROR("Izvoz iz aplikacije se razlikuje od izvoza iz Kancelarka:"))
                    for r in razlike:
                        self.stdout.write(f"  {r}")
                else:
                    self.stdout.write(self.style.SUCCESS("Provera: izvoz iz aplikacije je isti kao izvoz iz Kancelarka."))
            self.stdout.write("")
