"""Ispravke kucanja na uvezenoj Listi kategorija (slova, razmaci, zarezi, zagrade, „5 godine”).

    manage.py ispravi_listu_kategorija --proba        # samo prikaže šta bi se promenilo
    manage.py ispravi_listu_kategorija                # aktivna verzija
    manage.py ispravi_listu_kategorija --verzija 3

Redni brojevi, rokovi i duplikati se ne menjaju — Lista ostaje onakva kakvu je odobrio Državni arhiv.
"""
from django.core.management.base import BaseCommand, CommandError

from arhiva.models import VerzijaListe
from arhiva.services import lista


class Command(BaseCommand):
    help = "Ispravlja slovne greške u nazivima i pravopis roka na uvezenoj Listi kategorija."

    def add_arguments(self, parser):
        parser.add_argument("--verzija", type=int, help="ID verzije (podrazumevano: aktivna)")
        parser.add_argument("--proba", action="store_true", help="Samo prikaži izmene, ne upisuj")

    def handle(self, *args, verzija=None, proba=False, **options):
        v = (VerzijaListe.objects.filter(pk=verzija) if verzija else VerzijaListe.objects.filter(aktivna=True)).first()
        if v is None:
            raise CommandError("Nema takve verzije Liste (ili nijedna nije aktivna).")
        izmene = lista.ispravi_verziju(v, sacuvaj=not proba)
        for sta, staro, novo in izmene:
            self.stdout.write(f"{sta}: „{staro}” → „{novo}”")
        glagol = "Bilo bi ispravljeno" if proba else "Ispravljeno"
        self.stdout.write(self.style.SUCCESS(f"{glagol}: {len(izmene)} izmena u „{v.naziv}”."))
