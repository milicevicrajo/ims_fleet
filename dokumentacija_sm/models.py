"""Dokumentacija SM: dokumenti sistema menadžmenta i njihova izdanja (plan 3.13a, faza 1).

Pravila (proverava ih `services`, a dva najvažnija i baza):
- dokument ima najviše jedno važeće izdanje (filtrirani jedinstveni indeks);
- objavljeno izdanje se ne briše i ne menja — greška se ispravlja novim izdanjem;
- fajlovi su van MEDIA_ROOT i otvaraju se samo kroz `dokumentacija_sm:fajl`.
"""
import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.db.models import Q
from django.utils.text import slugify


class SkladisteSM(FileSystemStorage):
    """Skladište van MEDIA_ROOT (u produkciji je DEBUG=True, pa se /media/ servira bez prijave).

    Putanja se čita iz podešavanja pri svakom pristupu, pa je testovi menjaju sa `override_settings`.
    Javne adrese nema — fajl se otvara samo kroz view koji proverava dozvolu.
    """

    @property
    def base_location(self):
        return str(settings.DOKUMENTACIJA_SM_STORAGE_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError("Fajlovi Dokumentacije SM nemaju javnu adresu; otvaraju se kroz dokumentacija_sm:fajl.")


_SKLADISTE = SkladisteSM()


def skladiste():
    return _SKLADISTE


def _putanja(instance, filename):
    oznaka = slugify(instance.oznaka) or "izdanje"
    return f"dokumenti/{instance.dokument_id}/{oznaka}-{uuid.uuid4().hex[:8]}/{os.path.basename(filename)}"


class Dokument(models.Model):
    class Vrsta(models.TextChoices):
        POLITIKA = "politika", "Politike"
        POSLOVNIK = "poslovnik", "Poslovnici"
        PROCEDURA = "procedura", "Procedure"
        UPUTSTVO = "uputstvo", "Uputstva"
        BZR = "bzr", "Skraćena uputstva za BZR"
        OBRAZAC = "obrazac", "Obrasci"
        ADMINISTRATIVNI = "administrativni", "Administrativni obrasci"

    # Samo za obrasce zaposleni preuzimaju i izvorni fajl (Word/Excel), da bi ga popunili (odluka D-5).
    VRSTE_SA_IZVORNIM = {Vrsta.OBRAZAC, Vrsta.ADMINISTRATIVNI}

    STATUS_VAZECI = "vazeci"
    STATUS_POVUCEN = "povucen"
    STATUS_CHOICES = [(STATUS_VAZECI, "Važeći"), (STATUS_POVUCEN, "Povučen")]

    oznaka = models.CharField("Oznaka", max_length=40, blank=True, help_text="npr. IP 15, IZ 050; politike mogu biti bez oznake")
    naziv = models.CharField("Naziv", max_length=255)
    vrsta = models.CharField("Vrsta", max_length=20, choices=Vrsta.choices)
    proistice_iz = models.ForeignKey("self", verbose_name="Proističe iz", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="proisticu")
    vlasnik = models.CharField("Vlasnik dokumenta", max_length=150, blank=True)
    status = models.CharField("Status", max_length=10, choices=STATUS_CHOICES, default=STATUS_VAZECI, db_index=True)
    povucen_datum = models.DateField("Povučen", null=True, blank=True)
    povucen_razlog = models.TextField("Razlog povlačenja", blank=True)
    redosled = models.PositiveIntegerField("Redosled", default=0)
    napomena = models.TextField("Napomena", blank=True)
    kreirao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    kreirano = models.DateTimeField(auto_now_add=True)
    izmenio = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    izmenjeno = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["vrsta", "redosled", "oznaka", "naziv"]
        verbose_name = "dokument SM"
        verbose_name_plural = "dokumenti SM"
        constraints = [
            # `oznaka > ''`, a ne NOT(oznaka = ''): SQL Server ne prihvata NOT u filtriranom indeksu.
            models.UniqueConstraint(fields=["oznaka"], condition=Q(oznaka__gt=""), name="dsm_dokument_oznaka_jedinstvena"),
        ]

    def __str__(self):
        return f"{self.oznaka} {self.naziv}".strip()

    @property
    def povucen(self):
        return self.status == self.STATUS_POVUCEN

    @property
    def ima_izvorni_za_sve(self):
        return self.vrsta in self.VRSTE_SA_IZVORNIM


class Izdanje(models.Model):
    NACRT = "nacrt"
    VAZECE = "vazece"
    POVUCENO = "povuceno"
    STATUS_CHOICES = [(NACRT, "Nacrt"), (VAZECE, "Važeće"), (POVUCENO, "Povučeno")]

    dokument = models.ForeignKey(Dokument, on_delete=models.PROTECT, related_name="izdanja")
    oznaka = models.CharField("Oznaka izdanja", max_length=40, help_text="npr. i9 ili i4/r4; za politike datum")
    status = models.CharField("Status", max_length=10, choices=STATUS_CHOICES, default=NACRT, db_index=True)
    datum_odobrenja = models.DateField("Datum odobrenja", null=True, blank=True)
    odobrio = models.CharField("Odobrio", max_length=150, blank=True)
    opis_izmene = models.TextField("Opis izmene", blank=True)
    pdf = models.FileField("PDF", storage=skladiste, upload_to=_putanja, max_length=500, blank=True)
    pdf_naziv = models.CharField(max_length=255, blank=True)
    izvorni_fajl = models.FileField("Izvorni fajl (Word/Excel)", storage=skladiste, upload_to=_putanja,
                                    max_length=500, blank=True)
    izvorni_naziv = models.CharField(max_length=255, blank=True)
    sha256_pdf = models.CharField(max_length=64, blank=True, db_index=True)
    sha256_izvorni = models.CharField(max_length=64, blank=True)
    postavio = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+")
    postavljeno = models.DateTimeField(auto_now_add=True)
    objavio = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    objavljeno = models.DateTimeField(null=True, blank=True)
    povuceno = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-datum_odobrenja", "-postavljeno", "-pk"]
        verbose_name = "izdanje dokumenta SM"
        verbose_name_plural = "izdanja dokumenata SM"
        constraints = [
            models.UniqueConstraint(fields=["dokument", "oznaka"], name="dsm_izdanje_oznaka_jedinstvena"),
            models.UniqueConstraint(fields=["dokument"], condition=Q(status="vazece"), name="dsm_jedno_vazece_izdanje"),
        ]

    def __str__(self):
        return f"{self.dokument} – {self.oznaka}"

    @property
    def je_nacrt(self):
        return self.status == self.NACRT

    @property
    def je_vazece(self):
        return self.status == self.VAZECE
