"""Arhiva — kancelarijsko i arhivsko poslovanje (plan: dokumentacija/docs/moduli/03-11-arhiva-plan.md).

Faza 1: šifarnik kategorija (Lista kategorija sa rokovima čuvanja), evidencione knjige,
delovodnik (predmet i akti sa podbrojem). Delovodni broj daje samo `services.delovodnik`;
brojevi se nikad ne brišu i ne koriste ponovo — pogrešan upis se stornira.
"""
import os
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.db.models import Q


# ---------------------------------------------------------------- šifarnik kategorija

class VerzijaListe(models.Model):
    """Jedna doneta Lista kategorija. Nova verzija ne briše staru: predmet zadržava rok iz verzije
    koja je važila pri završetku."""

    naziv = models.CharField(max_length=200, verbose_name="Naziv")
    datum_donosenja = models.DateField(null=True, blank=True, verbose_name="Datum donošenja")
    broj_saglasnosti = models.CharField(max_length=100, blank=True, default="", verbose_name="Broj saglasnosti arhiva")
    datum_saglasnosti = models.DateField(null=True, blank=True, verbose_name="Datum saglasnosti")
    vazi_od = models.DateField(null=True, blank=True, verbose_name="Važi od")
    aktivna = models.BooleanField(default=False, verbose_name="Aktivna")
    izvor = models.CharField(max_length=255, blank=True, default="", verbose_name="Uvezeno iz fajla")
    uvezao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="+")
    uvezeno_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_verzija_liste"
        ordering = ["-datum_donosenja", "-pk"]
        verbose_name = "Verzija Liste kategorija"
        verbose_name_plural = "Verzije Liste kategorija"
        constraints = [models.UniqueConstraint(fields=["aktivna"], condition=Q(aktivna=True),
                                               name="arhiva_jedna_aktivna_lista")]

    def __str__(self):
        return self.naziv


class GrupaKategorija(models.Model):
    """Grupa u Listi (npr. „Pravni i opšti poslovi"). Klasifikaciona oznaka stoji na grupi, a ista
    oznaka se ponavlja u više grupa (20, 82)."""

    verzija = models.ForeignKey(VerzijaListe, on_delete=models.CASCADE, related_name="grupe")
    redosled = models.PositiveSmallIntegerField()
    klasifikaciona_oznaka = models.CharField(max_length=30, verbose_name="Klasifikaciona oznaka")
    naziv = models.CharField(max_length=500, verbose_name="Naziv grupe")

    class Meta:
        db_table = "arhiva_grupa_kategorija"
        ordering = ["verzija", "redosled"]
        verbose_name = "Grupa kategorija"
        verbose_name_plural = "Grupe kategorija"

    def __str__(self):
        return f"{self.klasifikaciona_oznaka} · {self.naziv}"


class Kategorija(models.Model):
    class PocetakRoka(models.TextChoices):
        ZAVRSETAK_PREDMETA = "zavrsetak_predmeta", "Od završetka predmeta"
        ISTEK_UGOVORA = "istek_ugovora", "Od isteka ugovora"
        PRESTANAK_VAZENJA = "prestanak_vazenja", "Od prestanka važenja"
        OKONCANJE_POSTUPKA = "okoncanje_postupka", "Po okončanju postupka"
        PRESTANAK_ZAKUPA = "prestanak_zakupa", "Od prestanka zakupa"
        PRESTANAK_RADNOG_ODNOSA = "prestanak_radnog_odnosa", "Od prestanka radnog odnosa"
        RUCNO = "rucno", "Određuje se pojedinačno"

    verzija = models.ForeignKey(VerzijaListe, on_delete=models.CASCADE, related_name="kategorije")
    grupa = models.ForeignKey(GrupaKategorija, on_delete=models.PROTECT, related_name="kategorije")
    redni_broj = models.PositiveSmallIntegerField(verbose_name="Redni broj")
    naziv = models.TextField(verbose_name="Kategorija dokumentarnog materijala")
    rok_tekst = models.CharField(max_length=200, verbose_name="Rok čuvanja (kako piše u Listi)")
    rok_godina = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Rok (godina)")
    trajno = models.BooleanField(default=False, verbose_name="Trajno")
    operativno = models.BooleanField(default=False, verbose_name="Trajno operativno")
    pocetak_roka = models.CharField(max_length=30, choices=PocetakRoka.choices,
                                    default=PocetakRoka.ZAVRSETAK_PREDMETA, verbose_name="Rok teče")
    napomena_roka = models.CharField(max_length=300, blank=True, default="", verbose_name="Napomena uz rok")
    duplikat_od = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="duplikati", verbose_name="Duplikat stavke")
    aktivna = models.BooleanField(default=True, verbose_name="Nudi se pri izboru")

    class Meta:
        db_table = "arhiva_kategorija"
        ordering = ["verzija", "redni_broj"]
        constraints = [models.UniqueConstraint(fields=["verzija", "redni_broj"], name="arhiva_kategorija_rb")]
        verbose_name = "Kategorija"
        verbose_name_plural = "Kategorije"

    def __str__(self):
        return f"{self.redni_broj}. {self.naziv[:80]} ({self.rok_tekst})"

    @property
    def klasifikaciona_oznaka(self):
        return self.grupa.klasifikaciona_oznaka


# ---------------------------------------------------------------- evidencione knjige i delovodnik

class EvidencionaKnjiga(models.Model):
    """Knjiga za kalendarsku godinu. Posle zaključenja se ne upisuje (službena zabeleška)."""

    class Vrsta(models.TextChoices):
        DELOVODNIK = "delovodnik", "Delovodnik"
        DOSTAVNA = "dostavna", "Dostavna knjiga"
        OTPREMNA = "otpremna", "Otpremna knjiga (P-3)"

    class Status(models.TextChoices):
        OTVORENA = "otvorena", "Otvorena"
        ZAKLJUCENA = "zakljucena", "Zaključena"

    vrsta = models.CharField(max_length=20, choices=Vrsta.choices, default=Vrsta.DELOVODNIK)
    godina = models.PositiveSmallIntegerField()
    oznaka = models.CharField(max_length=40, blank=True, default="",
                              help_text="Za dostavne knjige po OJ; delovodnik je jedan za ceo Institut.")
    naziv = models.CharField(max_length=200, blank=True, default="")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OTVORENA)
    istorijska = models.BooleanField(default=False, help_text="Uvezena iz ranijeg programa, samo za čitanje.")
    probna = models.BooleanField(default=False, verbose_name="Probna knjiga",
                                 help_text="Za probni rad: upisi nemaju pravnu snagu i ne ulaze u delovodnik Instituta.")
    uvezeno_iz = models.CharField(max_length=255, blank=True, default="", verbose_name="Uvezeno iz fajla",
                                  help_text="Poslednji uvoz iz Kancelarka (naziv fajla).")
    uvezeno_at = models.DateTimeField(null=True, blank=True, verbose_name="Poslednji uvoz")
    zakljucena_at = models.DateTimeField(null=True, blank=True)
    zakljucio = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="+")
    broj_akata_pri_zakljucenju = models.PositiveIntegerField(null=True, blank=True)
    zabeleska = models.TextField(blank=True, default="", verbose_name="Službena zabeleška")

    class Meta:
        db_table = "arhiva_evidenciona_knjiga"
        ordering = ["-godina", "vrsta", "oznaka"]
        constraints = [models.UniqueConstraint(fields=["vrsta", "godina", "oznaka"], name="arhiva_knjiga_godina")]
        verbose_name = "Evidenciona knjiga"
        verbose_name_plural = "Evidencione knjige"

    def __str__(self):
        return self.naziv or f"{self.get_vrsta_display()} {self.godina}"

    @property
    def zakljucena(self):
        return self.status == self.Status.ZAKLJUCENA


    @property
    def otvorena_za_upis(self):
        return not self.zakljucena and not self.istorijska


class BrojacKnjige(models.Model):
    """Poslednji dodeljeni osnovni broj u knjizi. Red se zaključava pri zavođenju (UPDLOCK na SQL Serveru)."""

    knjiga = models.OneToOneField(EvidencionaKnjiga, on_delete=models.CASCADE, related_name="brojac")
    poslednji_broj = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "arhiva_brojac_knjige"
        verbose_name = "Brojač knjige"
        verbose_name_plural = "Brojači knjiga"

    def __str__(self):
        return f"{self.knjiga}: {self.poslednji_broj}"


class Smer(models.TextChoices):
    ULAZNI = "ulazni", "Ulazni"
    IZLAZNI = "izlazni", "Izlazni"
    INTERNI = "interni", "Interni"


class Predmet(models.Model):
    """Upis u knjigu dokumenata (delovodnik).

    Kao u Kancelarku, upis ima dva polja firme: „Prijem dokumenta/Firma” (od koga je akt primljen) i „Slanje
    dokumenta/Firma” (kome se šalje); smer se izvodi iz njih. Upisi uvezeni iz Kancelarka (`izvor`) čuvaju OJ kako
    je upisana (`oj_tekst`), a vezu na registar (`glavna_oj`) samo kada se šifra prepozna."""

    class Izvor(models.TextChoices):
        APLIKACIJA = "aplikacija", "IMS ERP"
        KANCELARKO = "kancelarko", "Kancelarko"

    class Status(models.TextChoices):
        ZAVEDEN = "zaveden", "Zaveden"
        RAZVEDEN = "razveden", "Razveden"
        U_RADU = "u_radu", "U radu"
        ZAVRSEN = "zavrsen", "Završen"
        STORNIRAN = "storniran", "Storniran"

    knjiga = models.ForeignKey(EvidencionaKnjiga, on_delete=models.PROTECT, related_name="predmeti")
    osnovni_broj = models.PositiveIntegerField(verbose_name="Osnovni broj")
    delovodni_broj = models.CharField(max_length=40, verbose_name="Delovodni broj")
    datum_zavodjenja = models.DateField(verbose_name="Datum zavođenja")
    naslov = models.CharField(max_length=500, verbose_name="Predmet")
    smer = models.CharField(max_length=10, choices=Smer.choices, default=Smer.ULAZNI, verbose_name="Smer")
    korespondent = models.CharField(max_length=255, blank=True, default="",
                                    verbose_name="Pošiljalac / primalac", help_text="Ime i prezime ili naziv")
    mesto = models.CharField(max_length=100, blank=True, default="", verbose_name="Mesto")
    broj_akta_posiljaoca = models.CharField(max_length=100, blank=True, default="", verbose_name="Broj akta pošiljaoca")
    datum_akta_posiljaoca = models.DateField(null=True, blank=True, verbose_name="Datum akta pošiljaoca")
    prijem_firma = models.CharField(max_length=255, blank=True, default="", verbose_name="Prijem dokumenta/Firma")
    slanje_firma = models.CharField(max_length=255, blank=True, default="", verbose_name="Slanje dokumenta/Firma")
    glavna_oj = models.ForeignKey("organizacija.OrgNode", on_delete=models.PROTECT, related_name="arhiva_predmeti",
                                  null=True, blank=True, verbose_name="Organizaciona jedinica")
    oj_tekst = models.CharField(max_length=40, blank=True, default="", verbose_name="Organizaciona jedinica (upisano)",
                                help_text="Oznaka OJ kako je upisana; kod uvoza iz Kancelarka i kada nema veze sa registrom.")
    oznaka_centra = models.CharField(max_length=40, blank=True, default="", verbose_name="Oznaka centra (u broju)",
                                     help_text="Snimak u trenutku zavođenja; ulazi u delovodni broj.")
    izvor = models.CharField(max_length=12, choices=Izvor.choices, default=Izvor.APLIKACIJA, verbose_name="Izvor")
    pretraga = models.CharField(max_length=1200, blank=True, default="", editable=False,
                                help_text="Broj, predmet, firme i OJ latinicom, malim slovima, bez kvačica (pretraga.normalizuj).")
    dodatne_oj = models.ManyToManyField("organizacija.OrgNode", blank=True, related_name="arhiva_predmeti_dodatno",
                                        verbose_name="Dodatne OJ")
    referent = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="arhiva_predmeti", verbose_name="Zaduženi referent")
    kategorija = models.ForeignKey(Kategorija, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="predmeti", verbose_name="Kategorija")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ZAVEDEN, db_index=True)
    napomena = models.TextField(blank=True, default="", verbose_name="Napomena")
    razlog_storna = models.TextField(blank=True, default="", verbose_name="Razlog storna")
    stornirao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="+")
    stornirano_at = models.DateTimeField(null=True, blank=True)
    zaveo = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    zavedeno_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_predmet"
        ordering = ["-knjiga__godina", "-osnovni_broj"]
        constraints = [
            models.UniqueConstraint(fields=["knjiga", "osnovni_broj"], name="arhiva_predmet_osnovni_broj"),
            models.UniqueConstraint(fields=["knjiga", "delovodni_broj"], name="arhiva_predmet_delovodni_broj"),
        ]
        indexes = [models.Index(fields=["datum_zavodjenja"])]
        verbose_name = "Predmet"
        verbose_name_plural = "Predmeti"

    def __str__(self):
        return f"{self.delovodni_broj} · {self.naslov[:60]}"

    def save(self, *args, **kwargs):
        from arhiva.pretraga import tekst_pretrage

        self.pretraga = tekst_pretrage(self)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"pretraga"}
        super().save(*args, **kwargs)

    @property
    def storniran(self):
        return self.status == self.Status.STORNIRAN

    @property
    def prazan(self):
        """Prazan red iz Kancelarka (broj bez ijednog podatka) — uvozi se da niz ostane ceo."""
        return self.izvor == self.Izvor.KANCELARKO and not self.naslov


class Akt(models.Model):
    """Akt u predmetu. Podbroj 1 je osnovni akt (isti broj kao predmet); odgovori i dopisi su 2, 3, …"""

    predmet = models.ForeignKey(Predmet, on_delete=models.PROTECT, related_name="akti")
    podbroj = models.PositiveSmallIntegerField(verbose_name="Podbroj")
    delovodni_broj = models.CharField(max_length=50, verbose_name="Delovodni broj akta")
    datum = models.DateField(verbose_name="Datum")
    opis = models.CharField(max_length=500, verbose_name="Opis")
    smer = models.CharField(max_length=10, choices=Smer.choices, default=Smer.ULAZNI, verbose_name="Smer")
    zaveo = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    zavedeno_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_akt"
        ordering = ["predmet", "podbroj"]
        constraints = [models.UniqueConstraint(fields=["predmet", "podbroj"], name="arhiva_akt_podbroj")]
        verbose_name = "Akt"
        verbose_name_plural = "Akti"

    def __str__(self):
        return f"{self.delovodni_broj} · {self.opis[:60]}"


# ---------------------------------------------------------------- adresar

class Korespondent(models.Model):
    """Adresar (kao u Kancelarku): firme i lica za „Prijem dokumenta/Firma” i „Slanje dokumenta/Firma”.

    Upis u delovodnik čuva naziv kao tekst; adresar služi za izbor pri zavođenju i, kasnije, za slanje (e-adresa).
    Početno punjenje je iz uvezenog delovodnika — isti naziv napisan na više načina ostaje kako jeste."""

    naziv = models.CharField(max_length=255, unique=True, verbose_name="Naziv")
    mesto = models.CharField(max_length=100, blank=True, default="", verbose_name="Mesto")
    adresa = models.CharField(max_length=255, blank=True, default="", verbose_name="Adresa")
    e_adresa = models.EmailField(max_length=254, blank=True, default="", verbose_name="E-adresa")
    pib = models.CharField(max_length=20, blank=True, default="", verbose_name="PIB")
    napomena = models.CharField(max_length=500, blank=True, default="", verbose_name="Napomena")
    aktivan = models.BooleanField(default=True, verbose_name="Nudi se pri zavođenju")
    pretraga = models.CharField(max_length=600, blank=True, default="", editable=False)
    kreirao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    kreirano_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_korespondent"
        ordering = ["naziv"]
        verbose_name = "Korespondent"
        verbose_name_plural = "Adresar"

    def __str__(self):
        return self.naziv

    def save(self, *args, **kwargs):
        from arhiva.pretraga import normalizuj

        self.naziv = " ".join((self.naziv or "").split())
        self.pretraga = normalizuj(f"{self.naziv} {self.mesto} {self.pib} {self.e_adresa}")[:600]
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"pretraga", "naziv"}
        super().save(*args, **kwargs)


# ---------------------------------------------------------------- fajlovi upisa

class SkladisteArhive(FileSystemStorage):
    """Skladište van MEDIA_ROOT (u produkciji je DEBUG=True, pa se /media/ servira bez prijave).

    Putanja se čita iz podešavanja pri svakom pristupu (testovi je menjaju sa `override_settings`). Javne adrese
    nema — fajl se otvara samo kroz `arhiva:prilog`, koji proverava dozvolu i obuhvat."""

    @property
    def base_location(self):
        return str(settings.ARHIVA_STORAGE_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError("Fajlovi Arhive nemaju javnu adresu; otvaraju se kroz arhiva:prilog.")


_SKLADISTE = SkladisteArhive()


def skladiste():
    return _SKLADISTE


def _putanja_priloga(instance, filename):
    knjiga = instance.predmet.knjiga
    return (f"{knjiga.godina}/{knjiga.pk}/{instance.predmet.osnovni_broj}/"
            f"{uuid.uuid4().hex[:8]}-{os.path.basename(filename)}")


class Prilog(models.Model):
    """Fajl upisa: glavni fajl (dokument koji se zavodi) ili prilog. Ne briše se (O-11)."""

    predmet = models.ForeignKey(Predmet, on_delete=models.PROTECT, related_name="prilozi")
    akt = models.ForeignKey(Akt, null=True, blank=True, on_delete=models.PROTECT, related_name="prilozi",
                            help_text="Akt (podbroj) uz koji je fajl priložen; prazno = osnovni upis.")
    glavni = models.BooleanField(default=False, verbose_name="Glavni fajl")
    naziv = models.CharField(max_length=255, verbose_name="Naziv fajla")
    fajl = models.FileField(storage=skladiste, upload_to=_putanja_priloga, max_length=500)
    velicina = models.PositiveBigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, db_index=True)
    dodao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    dodato_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_prilog"
        ordering = ["predmet", "-glavni", "dodato_at", "pk"]
        verbose_name = "Prilog"
        verbose_name_plural = "Prilozi"

    def __str__(self):
        return self.naziv


# ---------------------------------------------------------------- istorija upisa

class IstorijaUpisa(models.Model):
    """Ko je, kada i šta uradio sa upisom (zavođenje, izmena, podbroj, prilog, storno, potpis, slanje)."""

    class Radnja(models.TextChoices):
        ZAVEDEN = "zaveden", "Zaveden"
        IZMENA = "izmena", "Izmena"
        PODBROJ = "podbroj", "Podbroj"
        PRILOG = "prilog", "Prilog"
        STORNO = "storno", "Storno"
        POTPIS = "potpis", "Potpis"
        OTPREMA = "otprema", "Slanje"

    predmet = models.ForeignKey(Predmet, on_delete=models.CASCADE, related_name="istorija")
    radnja = models.CharField(max_length=12, choices=Radnja.choices)
    opis = models.TextField(blank=True, default="")
    ko = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                           related_name="+")
    kada = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_istorija_upisa"
        ordering = ["predmet", "kada", "pk"]
        verbose_name = "Istorija upisa"
        verbose_name_plural = "Istorija upisa"

    def __str__(self):
        return f"{self.get_radnja_display()} · {self.opis[:60]}"


# ---------------------------------------------------------------- arhivska knjiga (faza 6a, K3)

class Lokacija(models.Model):
    """Gde se čuva materijal (rubrika 9 arhivske knjige): prostorija → regal → polica → pozicija, a za elektronski
    materijal uređaj (lokalni server, rezervni disk, spoljni sistem kao SEF)."""

    class Vrsta(models.TextChoices):
        PROSTORIJA = "prostorija", "Prostorija"
        REGAL = "regal", "Regal / ormar"
        POLICA = "polica", "Polica"
        POZICIJA = "pozicija", "Pozicija"
        UREDJAJ = "uredjaj", "Uređaj (elektronski materijal)"

    roditelj = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="deca",
                                 verbose_name="Nalazi se u")
    vrsta = models.CharField(max_length=12, choices=Vrsta.choices, default=Vrsta.PROSTORIJA, verbose_name="Vrsta")
    naziv = models.CharField(max_length=200, verbose_name="Naziv")
    opis = models.CharField(max_length=500, blank=True, default="", verbose_name="Opis (adresa, sprat, kapacitet)")
    aktivna = models.BooleanField(default=True, verbose_name="Nudi se pri upisu")
    kreirao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    kreirano_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_lokacija"
        ordering = ["naziv"]
        verbose_name = "Lokacija"
        verbose_name_plural = "Lokacije"

    def __str__(self):
        return self.puni_naziv

    @property
    def elektronska(self):
        return self.vrsta == self.Vrsta.UREDJAJ

    @property
    def puni_naziv(self):
        """„Arhiva, prizemlje › Regal 2 › Polica 3” (najviše deset nivoa, da petlja ne zaglavi)."""
        delovi, cvor = [], self
        for _ in range(10):
            if cvor is None:
                break
            delovi.append(cvor.naziv)
            cvor = cvor.roditelj
        return " › ".join(reversed(delovi))


class Stvaralac(models.Model):
    """Podaci o stvaraocu i imaocu dokumentarnog materijala (zaglavlje prepisa arhivske knjige). Jedan red."""

    naziv = models.CharField(max_length=255, default="Institut IMS", verbose_name="Naziv")
    sediste = models.CharField(max_length=255, blank=True, default="", verbose_name="Sedište i adresa")
    maticni_broj = models.CharField(max_length=20, blank=True, default="", verbose_name="Matični broj")
    pib = models.CharField(max_length=20, blank=True, default="", verbose_name="PIB")
    jbkjs = models.CharField(max_length=20, blank=True, default="", verbose_name="JBKJS")
    ovlasceno_lice = models.CharField(max_length=200, blank=True, default="",
                                      verbose_name="Ovlašćeno lice (potpisuje prepis)")
    odgovorno_lice = models.CharField(max_length=200, blank=True, default="",
                                      verbose_name="Lice odgovorno za arhivsku knjigu")
    nadlezni_arhiv = models.CharField(max_length=200, blank=True, default="Državni arhiv Srbije",
                                      verbose_name="Nadležni arhiv")
    poslednji_raniji_broj = models.PositiveIntegerField(
        default=0, verbose_name="Poslednji redni broj u ranijoj arhivskoj knjizi",
        help_text="Redni broj se nastavlja iz godine u godinu: prvi upis u aplikaciji dobija sledeći broj.")
    izmenio = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    izmenjeno_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "arhiva_stvaralac"
        verbose_name = "Stvaralac"
        verbose_name_plural = "Stvaralac"

    def __str__(self):
        return self.naziv

    @classmethod
    def podaci(cls):
        return cls.objects.order_by("pk").first() or cls.objects.create()


class BrojacArhivskeKnjige(models.Model):
    """Poslednji redni broj arhivske knjige — jedna knjiga za sve godine. Red se zaključava pri upisu."""

    poslednji_broj = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "arhiva_brojac_arhivske_knjige"
        verbose_name = "Brojač arhivske knjige"
        verbose_name_plural = "Brojač arhivske knjige"

    def __str__(self):
        return str(self.poslednji_broj)


class UpisArhivskeKnjige(models.Model):
    """Jedan red arhivske knjige (obrazac AK, 11 rubrika). Upisuje se kategorija materijala, ne pojedinačni dokument;
    ista kategorija može imati dva reda — papirni i elektronski. Redni broj daje `services.arhivska_knjiga`."""

    class Nosac(models.TextChoices):
        PAPIR = "papir", "Papir"
        ELEKTRONSKI = "elektronski", "Elektronski"

    class Jedinica(models.TextChoices):
        REGISTRATOR = "registrator", "registrator"
        FASCIKLA = "fascikla", "fascikla"
        KUTIJA = "kutija", "kutija"
        KNJIGA = "knjiga", "knjiga"
        SVEZANJ = "svezanj", "svežanj"

    class Zapisnik(models.TextChoices):
        UNISTENJE = "unistenje", "Uništenje (izlučivanje)"
        PREDAJA = "predaja", "Predaja arhivu"

    redni_broj = models.PositiveIntegerField(unique=True, verbose_name="Redni broj")
    datum_upisa = models.DateField(verbose_name="Datum upisa")
    godina_od = models.PositiveSmallIntegerField(verbose_name="Godina nastanka (od)")
    godina_do = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Godina nastanka (do)")
    sadrzaj = models.TextField(verbose_name="Sadržaj")
    kategorija = models.ForeignKey(Kategorija, null=True, blank=True, on_delete=models.PROTECT,
                                   related_name="upisi_arhivske_knjige", verbose_name="Kategorija iz Liste")
    klasifikaciona_oznaka = models.CharField(max_length=60, blank=True, default="", verbose_name="Klasifikaciona oznaka")
    rok_cuvanja = models.CharField(max_length=200, verbose_name="Rok čuvanja")
    rok_godina = models.PositiveSmallIntegerField(null=True, blank=True, verbose_name="Rok (godina)")
    trajno = models.BooleanField(default=False, verbose_name="Trajno")
    broj_saglasnosti = models.CharField(max_length=200, blank=True, default="",
                                        verbose_name="Broj saglasnosti na listu kategorija")
    nosac = models.CharField(max_length=12, choices=Nosac.choices, default=Nosac.PAPIR, verbose_name="Nosač")
    kolicina = models.PositiveIntegerField(null=True, blank=True, verbose_name="Broj jedinica")
    jedinica = models.CharField(max_length=12, choices=Jedinica.choices, blank=True, default="",
                                verbose_name="Jedinica")
    duzni_metri = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True,
                                      verbose_name="Dužni metri (dodatno)")
    format = models.CharField(max_length=60, blank=True, default="", verbose_name="Format (npr. PDF, XML)")
    kapacitet_mb = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True,
                                       verbose_name="Memorijski kapacitet (MB)")
    broj_fajlova = models.PositiveIntegerField(null=True, blank=True, verbose_name="Broj dokumenata (fajlova)")
    lokacija = models.ForeignKey(Lokacija, null=True, blank=True, on_delete=models.PROTECT, related_name="upisi",
                                 verbose_name="Prostorija i polica / uređaj")
    lokacija_opis = models.CharField(max_length=255, blank=True, default="",
                                     verbose_name="Lokacija — dopuna (npr. kutije 1–12, putanja)")
    zapisnik_vrsta = models.CharField(max_length=12, choices=Zapisnik.choices, blank=True, default="",
                                      verbose_name="Zapisnik o")
    zapisnik_broj = models.CharField(max_length=60, blank=True, default="", verbose_name="Broj zapisnika")
    zapisnik_datum = models.DateField(null=True, blank=True, verbose_name="Datum zapisnika")
    primedba = models.TextField(blank=True, default="", verbose_name="Primedba")
    pretraga = models.CharField(max_length=1200, blank=True, default="", editable=False)
    kreirao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    kreirano_at = models.DateTimeField(auto_now_add=True)
    izmenio = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    izmenjeno_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "arhiva_upis_arhivske_knjige"
        ordering = ["redni_broj"]
        indexes = [models.Index(fields=["godina_od", "godina_do"], name="arhiva_ak_godine")]
        verbose_name = "Upis arhivske knjige"
        verbose_name_plural = "Arhivska knjiga"

    def __str__(self):
        return f"{self.redni_broj}. {self.sadrzaj[:80]}"

    @property
    def elektronski(self):
        return self.nosac == self.Nosac.ELEKTRONSKI

    @property
    def poslednja_godina(self):
        return self.godina_do or self.godina_od

    def save(self, *args, **kwargs):
        from arhiva.pretraga import normalizuj

        self.pretraga = normalizuj(" ".join(str(v) for v in (
            self.redni_broj, self.sadrzaj, self.klasifikaciona_oznaka, self.rok_cuvanja, self.format,
            self.lokacija_opis, self.zapisnik_broj, self.primedba) if v))[:1200]
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = list(set(kwargs["update_fields"]) | {"pretraga"})
        super().save(*args, **kwargs)


# ---------------------------------------------------------------- potpisivanje i slanje (K4)

class ZahtevZaPotpis(models.Model):
    """PDF iz upisa poslat potpisniku. Potpisnik ga preuzme, potpiše kvalifikovanim potpisom van aplikacije i vrati;
    potpisani fajl postaje novi prilog upisa, a original ostaje (plan 1.00, K4; servis `services.potpis`)."""

    class Status(models.TextChoices):
        CEKA = "ceka", "Čeka potpis"
        POTPISAN = "potpisan", "Potpisan"
        ODBIJEN = "odbijen", "Vraćen bez potpisa"
        POVUCEN = "povucen", "Povučen"

    class Provera(models.TextChoices):
        PRONADJEN = "pronadjen", "Potpis pronađen, fajl nije menjan posle potpisa"
        IZMENJEN = "izmenjen", "Fajl je menjan posle poslednjeg potpisa"

    predmet = models.ForeignKey(Predmet, on_delete=models.PROTECT, related_name="zahtevi_za_potpis")
    prilog = models.ForeignKey(Prilog, on_delete=models.PROTECT, related_name="zahtevi_za_potpis",
                               verbose_name="Fajl za potpis")
    potpisnik = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                  related_name="arhiva_zahtevi_za_potpis", verbose_name="Potpisnik")
    poruka = models.CharField(max_length=500, blank=True, default="", verbose_name="Poruka potpisniku")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CEKA, db_index=True)
    zatrazio = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="+")
    zatrazeno_at = models.DateTimeField(auto_now_add=True)
    potpisani_prilog = models.ForeignKey(Prilog, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                         verbose_name="Potpisani fajl")
    provera = models.CharField(max_length=12, choices=Provera.choices, blank=True, default="",
                               verbose_name="Ishod provere potpisa")
    provera_opis = models.TextField(blank=True, default="", verbose_name="Provera potpisa (detalji)")
    odgovor = models.TextField(blank=True, default="", verbose_name="Razlog vraćanja / povlačenja")
    zavrseno_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "arhiva_zahtev_za_potpis"
        ordering = ["-zatrazeno_at", "-pk"]
        verbose_name = "Zahtev za potpis"
        verbose_name_plural = "Zahtevi za potpis"

    def __str__(self):
        return f"{self.predmet.delovodni_broj} · {self.prilog.naziv} → {self.potpisnik}"

    @property
    def ceka(self):
        return self.status == self.Status.CEKA


class Otprema(models.Model):
    """Slanje dokumenta iz upisa: e-poštom iz aplikacije, ili zabeleška o slanju e-poštom van aplikacije, poštom ili
    lično (servis `services.otprema`)."""

    class Nacin(models.TextChoices):
        EPOSTA = "eposta", "E-pošta iz aplikacije"
        EPOSTA_VAN = "eposta_van", "E-pošta van aplikacije"
        POSTA = "posta", "Pošta"
        LICNO = "licno", "Lična dostava"

    class Ishod(models.TextChoices):
        POSLATO = "poslato", "Poslato"
        GRESKA = "greska", "Nije poslato"

    predmet = models.ForeignKey(Predmet, on_delete=models.PROTECT, related_name="otpreme")
    nacin = models.CharField(max_length=12, choices=Nacin.choices, verbose_name="Način slanja")
    primalac = models.CharField(max_length=255, verbose_name="Primalac")
    adresa = models.CharField(max_length=500, blank=True, default="", verbose_name="Adresa (e-adresa ili poštanska)")
    datum = models.DateField(verbose_name="Datum slanja")
    naslov = models.CharField(max_length=300, blank=True, default="", verbose_name="Naslov poruke")
    tekst = models.TextField(blank=True, default="", verbose_name="Tekst poruke")
    prilozi = models.ManyToManyField(Prilog, blank=True, related_name="otpreme", verbose_name="Poslati fajlovi")
    ishod = models.CharField(max_length=10, choices=Ishod.choices, default=Ishod.POSLATO, db_index=True)
    greska = models.TextField(blank=True, default="", verbose_name="Greška pri slanju")
    poslao = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="+")
    poslato_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "arhiva_otprema"
        ordering = ["-poslato_at", "-pk"]
        verbose_name = "Slanje"
        verbose_name_plural = "Slanja"

    def __str__(self):
        return f"{self.predmet.delovodni_broj} → {self.primalac} ({self.get_nacin_display()})"
