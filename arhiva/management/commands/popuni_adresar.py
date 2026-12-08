"""Početno punjenje Adresara iz delovodnika: svi nazivi iz „Prijem dokumenta/Firma” i „Slanje dokumenta/Firma”.

    manage.py popuni_adresar --dry-run
    manage.py popuni_adresar

Naziv koji već postoji se preskače; broj OJ u „Prijemu” nije firma. Isti naziv napisan na više načina ostaje kako
jeste — spaja ga arhivar. Može se pokretati više puta (posle svakog uvoza iz Kancelarka).
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from arhiva.models import Korespondent
from arhiva.services import adresar


class Command(BaseCommand):
    help = "Puni Adresar nazivima firmi iz delovodnika."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Samo prikaži koliko bi se dodalo")

    def handle(self, *args, **opts):
        pre = Korespondent.objects.count()
        with transaction.atomic():
            novih = adresar.popuni_iz_delovodnika()
            if opts["dry_run"]:
                transaction.set_rollback(True)
        posle = pre if opts["dry_run"] else Korespondent.objects.count()
        self.stdout.write(f"Adresar: bilo {pre}, novih naziva {novih}, sada {posle}."
                          + (" Probno — ništa nije upisano." if opts["dry_run"] else ""))
