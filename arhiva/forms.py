from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from arhiva import oj
from arhiva.models import (Kategorija, Korespondent, Lokacija, Otprema, Predmet, Smer, Stvaralac, UpisArhivskeKnjige,
                           ZahtevZaPotpis)

DATUM = {"type": "date", "class": "form-control"}


def izbor_kategorija():
    kategorije = (Kategorija.objects.filter(verzija__aktivna=True, aktivna=True).select_related("grupa")
                  .order_by("redni_broj"))
    return [("", "— kategorija se može izabrati i pri završetku predmeta —")] + [
        (str(k.pk), f"{k.redni_broj}. {k.naziv[:90]} · {k.rok_tekst}") for k in kategorije]


class VisestrukiFajlovi(forms.ClearableFileInput):
    allow_multiple_selected = True


class VisestrukiFajloviField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", VisestrukiFajlovi(attrs={"class": "form-control"}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if isinstance(data, (list, tuple)):
            return [super(VisestrukiFajloviField, self).clean(d, initial) for d in data if d]
        return [super().clean(data, initial)] if data else []


def _proveri_fajl(forma, polje, fajl):
    from arhiva.services import prilozi

    try:
        prilozi.proveri(fajl)
    except ValidationError as exc:
        forma.add_error(polje, exc.messages)


FIRMA = {"class": "form-control", "autocomplete": "off", "data-adresar": "1"}


def knjige_za_upis():
    from arhiva.models import EvidencionaKnjiga

    return (EvidencionaKnjiga.objects.filter(vrsta=EvidencionaKnjiga.Vrsta.DELOVODNIK, istorijska=False,
                                             status=EvidencionaKnjiga.Status.OTVORENA)
            .order_by("-godina", "probna", "oznaka"))


class PisarnicaForm(forms.Form):
    """Zavedi dokument u knjigu dokumenata (kao u Kancelarku). Broj daje servis; forma samo prikuplja podatke."""

    knjiga = forms.ChoiceField(label="Knjiga dokumenata", widget=forms.Select(attrs={"class": "form-select"}))
    naslov = forms.CharField(max_length=500, label="Predmet",
                             widget=forms.TextInput(attrs={"class": "form-control", "autofocus": True, "autocomplete": "off",
                                                           "placeholder": "Kratak sadržaj dokumenta"}))
    datum_zavodjenja = forms.DateField(label="Datum zavođenja u knjigu dokumenata",
                                       widget=forms.DateInput(attrs=DATUM, format="%Y-%m-%d"))
    glavna_oj = forms.ChoiceField(label="Organizaciona jedinica", widget=forms.Select(attrs={"class": "form-select select2-method"}))
    prijem_firma = forms.CharField(max_length=255, required=False, label="Prijem dokumenta/Firma",
                                   widget=forms.TextInput(attrs={**FIRMA, "placeholder": "Od koga je dokument primljen"}))
    slanje_firma = forms.CharField(max_length=255, required=False, label="Slanje dokumenta/Firma",
                                   widget=forms.TextInput(attrs={**FIRMA, "placeholder": "Kome se dokument šalje"}))
    kategorija = forms.ChoiceField(required=False, label="Klasifikaciona oznaka (kategorija)",
                                   widget=forms.Select(attrs={"class": "form-select select2-method"}))
    napomena = forms.CharField(required=False, label="Napomena",
                               widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}))
    glavni_fajl = forms.FileField(required=False, label="Glavni fajl",
                                  widget=forms.ClearableFileInput(attrs={"class": "form-control"}))
    prilozi = VisestrukiFajloviField(required=False, label="Prilozi")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.knjige = {str(k.pk): k for k in knjige_za_upis()}
        self.fields["knjiga"].choices = [(pk, f"{k}{' (probna)' if k.probna else ''}") for pk, k in self.knjige.items()]
        self.fields["glavna_oj"].choices = [("", "— izaberite centar ili OJ —")] + oj.izbor()
        self.fields["kategorija"].choices = izbor_kategorija()
        self.initial.setdefault("datum_zavodjenja", timezone.localdate())

    def clean(self):
        from organizacija.models import OrgNode

        data = super().clean()
        if data.get("glavna_oj"):
            data["glavna_oj"] = OrgNode.objects.get(pk=data["glavna_oj"])
        data["kategorija"] = Kategorija.objects.filter(pk=data["kategorija"]).first() if data.get("kategorija") else None
        knjiga = self.knjige.get(data.get("knjiga") or "")
        if knjiga is None:
            self.add_error("knjiga", "Izaberite otvorenu knjigu dokumenata.")
        elif data.get("datum_zavodjenja") and data["datum_zavodjenja"].year != knjiga.godina:
            self.add_error("datum_zavodjenja", f"Datum mora biti u {knjiga.godina}. godini ({knjiga}).")
        data["knjiga"] = knjiga
        if data.get("glavni_fajl"):
            _proveri_fajl(self, "glavni_fajl", data["glavni_fajl"])
        for fajl in data.get("prilozi") or []:
            _proveri_fajl(self, "prilozi", fajl)
        return data


class IzmenaForm(forms.Form):
    """Izmena upisa (samo arhivar). Broj, datum i OJ se ne menjaju."""

    naslov = forms.CharField(max_length=500, label="Predmet", widget=forms.TextInput(attrs={"class": "form-control"}))
    prijem_firma = forms.CharField(max_length=255, required=False, label="Prijem dokumenta/Firma",
                                   widget=forms.TextInput(attrs=FIRMA))
    slanje_firma = forms.CharField(max_length=255, required=False, label="Slanje dokumenta/Firma",
                                   widget=forms.TextInput(attrs=FIRMA))
    kategorija = forms.ChoiceField(required=False, label="Klasifikaciona oznaka (kategorija)",
                                   widget=forms.Select(attrs={"class": "form-select select2-method"}))
    napomena = forms.CharField(required=False, label="Napomena",
                               widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}))

    def __init__(self, *args, predmet=None, **kwargs):
        podaci = args[0] if args else kwargs.get("data")
        if predmet is not None and podaci is None:
            kwargs.setdefault("initial", {
                "naslov": predmet.naslov, "prijem_firma": predmet.prijem_firma, "slanje_firma": predmet.slanje_firma,
                "kategorija": str(predmet.kategorija_id or ""), "napomena": predmet.napomena})
        super().__init__(*args, **kwargs)
        izbor = izbor_kategorija()
        if predmet is not None and predmet.kategorija_id and str(predmet.kategorija_id) not in dict(izbor):
            k = predmet.kategorija
            izbor.append((str(k.pk), f"{k.redni_broj}. {k.naziv[:90]} · {k.rok_tekst}"))
        self.fields["kategorija"].choices = izbor

    def clean_kategorija(self):
        pk = self.cleaned_data.get("kategorija")
        return Kategorija.objects.filter(pk=pk).first() if pk else None


class PrilogForm(forms.Form):
    fajlovi = VisestrukiFajloviField(label="Fajlovi")
    glavni = forms.BooleanField(required=False, label="Prvi fajl je glavni fajl upisa")

    def clean(self):
        data = super().clean()
        if not data.get("fajlovi"):
            self.add_error("fajlovi", "Izaberite fajl.")
        for fajl in data.get("fajlovi") or []:
            _proveri_fajl(self, "fajlovi", fajl)
        return data


class KorespondentForm(forms.ModelForm):
    class Meta:
        model = Korespondent
        fields = ["naziv", "mesto", "adresa", "e_adresa", "pib", "napomena", "aktivan"]
        widgets = {
            "naziv": forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
            "mesto": forms.TextInput(attrs={"class": "form-control"}),
            "adresa": forms.TextInput(attrs={"class": "form-control"}),
            "e_adresa": forms.EmailInput(attrs={"class": "form-control"}),
            "pib": forms.TextInput(attrs={"class": "form-control"}),
            "napomena": forms.TextInput(attrs={"class": "form-control"}),
        }


class NovaKnjigaForm(forms.Form):
    godina = forms.IntegerField(label="Godina", min_value=2000, max_value=2100,
                                widget=forms.NumberInput(attrs={"class": "form-control"}))
    probna = forms.BooleanField(required=False, label="Probna knjiga (za probni rad, upisi nemaju pravnu snagu)")
    naziv = forms.CharField(required=False, max_length=200, label="Naziv knjige",
                            widget=forms.TextInput(attrs={"class": "form-control",
                                                          "placeholder": "npr. Delovodnik 2027 ili Probna knjiga 2026"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault("godina", timezone.localdate().year)


class AktForm(forms.Form):
    datum = forms.DateField(label="Datum", widget=forms.DateInput(attrs=DATUM, format="%Y-%m-%d"))
    fajl = forms.FileField(required=False, label="Fajl (nije obavezan)",
                           widget=forms.ClearableFileInput(attrs={"class": "form-control"}))
    opis = forms.CharField(max_length=500, label="Opis akta",
                           widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "npr. Odgovor na dopis"}))
    smer = forms.ChoiceField(choices=Smer.choices, initial=Smer.IZLAZNI, label="Smer",
                             widget=forms.Select(attrs={"class": "form-select"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault("datum", timezone.localdate())


class StornoForm(forms.Form):
    razlog = forms.CharField(label="Razlog storna", widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}))


class FilterKnjigeForm(forms.Form):
    """Filteri pregleda knjige dokumenata (GET, `data-auto-filter`)."""

    VRSTE = [("", "Sve"), (Smer.ULAZNI, "Prijem"), (Smer.IZLAZNI, "Slanje"), (Smer.INTERNI, "Interni / bez firme")]

    q = forms.CharField(required=False)
    od = forms.DateField(required=False)
    do = forms.DateField(required=False)
    oj = forms.CharField(required=False)
    vrsta = forms.ChoiceField(required=False, choices=VRSTE)
    fajl = forms.ChoiceField(required=False, choices=[("", "Svi"), ("da", "Sa fajlom"), ("ne", "Bez fajla")])
    potpis = forms.ChoiceField(required=False, choices=[("", "Svi"), ("ceka", "Čeka potpis"), ("potpisan", "Potpisan")])
    poslato = forms.ChoiceField(required=False, choices=[("", "Svi"), ("da", "Poslato"), ("ne", "Nije poslato")])
    po_strani = forms.TypedChoiceField(required=False, coerce=int, empty_value=None,
                                       choices=[(n, n) for n in (10, 25, 50, 100)])

    def __init__(self, *args, oj_izbor=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.oj_izbor = list(oj_izbor)


# ---------------------------------------------------------------- arhivska knjiga (K3)

def _stil(polje):
    vidzet = polje.widget
    if isinstance(vidzet, forms.CheckboxInput):
        vidzet.attrs.setdefault("class", "form-check-input")
    elif isinstance(vidzet, forms.Select):
        vidzet.attrs.setdefault("class", "form-select")
    else:
        vidzet.attrs.setdefault("class", "form-control")
    return polje


class IzborLokacije(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.puni_naziv}{' (uređaj)' if obj.elektronska else ''}"


class IzborKategorije(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.redni_broj}. {obj.naziv[:90]} · {obj.rok_tekst}"


class UpisArhivskeKnjigeForm(forms.Form):
    """Rubrike arhivske knjige. Pravila (papir / el. materijal, zapisnik) i broj su u `services.arhivska_knjiga`."""

    redni_broj = forms.IntegerField(required=False, min_value=1, label="Redni broj ranijeg upisa",
                                    help_text="Samo za prepis upisa iz ranije knjige. Novi upis dobija broj sam.")

    NEOBAVEZNA = ("rok_cuvanja", "kolicina", "jedinica", "format", "kapacitet_mb", "lokacija")

    def __init__(self, *args, upis=None, **kwargs):
        from arhiva.services import arhivska_knjiga as ak

        podaci = args[0] if args else kwargs.get("data")
        if upis is not None and podaci is None:
            kwargs["initial"] = {k: getattr(upis, k) for k in ak.POLJA}
        super().__init__(*args, **kwargs)
        self.upis = upis
        polja = forms.fields_for_model(UpisArhivskeKnjige, fields=ak.POLJA, widgets={
            "datum_upisa": forms.DateInput(attrs=DATUM, format="%Y-%m-%d"),
            "zapisnik_datum": forms.DateInput(attrs=DATUM, format="%Y-%m-%d"),
            "sadrzaj": forms.Textarea(attrs={"rows": 2, "placeholder": "Vrsta materijala, npr. Ulazne fakture"}),
            "primedba": forms.Textarea(attrs={"rows": 2}),
            "nosac": forms.RadioSelect,
        })
        trenutna_kategorija = upis.kategorija_id if upis is not None else None
        trenutna_lokacija = upis.lokacija_id if upis is not None else None
        kategorije = (Kategorija.objects.filter(Q(verzija__aktivna=True, aktivna=True) | Q(pk=trenutna_kategorija))
                      .select_related("grupa", "verzija").order_by("redni_broj"))
        lokacije = Lokacija.objects.filter(Q(aktivna=True) | Q(pk=trenutna_lokacija))
        polja["kategorija"] = IzborKategorije(queryset=kategorije, required=False,
                                              label="Kategorija iz Liste", empty_label="— bez kategorije —")
        polja["lokacija"] = IzborLokacije(queryset=lokacije.select_related("roditelj__roditelj__roditelj"),
                                          required=False, label="Prostorija i polica / uređaj",
                                          empty_label="— izaberite —")
        for ime in self.NEOBAVEZNA:
            polja[ime].required = False
        polja["nosac"].widget.attrs = {}
        for ime, polje in polja.items():
            if ime != "nosac":
                _stil(polje)
        self.fields.update(polja)
        _stil(self.fields["redni_broj"])
        if upis is not None:
            del self.fields["redni_broj"]
        else:
            self.initial.setdefault("datum_upisa", timezone.localdate())
            self.initial.setdefault("godina_od", timezone.localdate().year - 1)
            self.initial.setdefault("nosac", UpisArhivskeKnjige.Nosac.PAPIR)
        self.lokacije = sorted(self.fields["lokacija"].queryset, key=lambda lok: lok.puni_naziv.lower())
        self.fields["lokacija"].choices = [("", "— izaberite —")] + [
            (lok.pk, self.fields["lokacija"].label_from_instance(lok)) for lok in self.lokacije]


class FilterArhivskeKnjigeForm(forms.Form):
    q = forms.CharField(required=False)
    godina = forms.IntegerField(required=False, min_value=1900, max_value=2100)
    status = forms.ChoiceField(required=False)
    nosac = forms.ChoiceField(required=False)
    po_strani = forms.TypedChoiceField(required=False, coerce=int, empty_value=None,
                                       choices=[(n, n) for n in (10, 25, 50, 100)])

    def __init__(self, *args, **kwargs):
        from arhiva.services.arhivska_knjiga import STATUSI

        super().__init__(*args, **kwargs)
        self.fields["status"].choices = STATUSI
        self.fields["nosac"].choices = [("", "Papir i elektronski")] + list(UpisArhivskeKnjige.Nosac.choices)


class LokacijaForm(forms.ModelForm):
    class Meta:
        model = Lokacija
        fields = ["vrsta", "naziv", "roditelj", "opis", "aktivna"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        moguci = Lokacija.objects.select_related("roditelj__roditelj__roditelj")
        if self.instance.pk:
            moguci = moguci.exclude(pk__in=self._potomci(self.instance))
        self.fields["roditelj"] = IzborLokacije(queryset=moguci, required=False, label="Nalazi se u",
                                                empty_label="— vrh (zgrada, prostorija, sistem) —")
        self.fields["roditelj"].choices = [("", "— vrh (zgrada, prostorija, sistem) —")] + [
            (lok.pk, self.fields["roditelj"].label_from_instance(lok))
            for lok in sorted(moguci, key=lambda lok: lok.puni_naziv.lower())]
        for polje in self.fields.values():
            _stil(polje)

    @staticmethod
    def _potomci(lokacija):
        ids, red = {lokacija.pk}, [lokacija.pk]
        while red:
            deca = list(Lokacija.objects.filter(roditelj_id__in=red).values_list("pk", flat=True))
            red = [d for d in deca if d not in ids]
            ids.update(red)
        return ids


class StvaralacForm(forms.ModelForm):
    class Meta:
        model = Stvaralac
        fields = ["naziv", "sediste", "maticni_broj", "pib", "jbkjs", "ovlasceno_lice", "odgovorno_lice",
                  "nadlezni_arhiv", "poslednji_raniji_broj"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for polje in self.fields.values():
            _stil(polje)


# ---------------------------------------------------------------- potpisivanje i slanje (K4)

class IzborKorisnika(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        ime = (obj.get_full_name() or "").strip()
        return f"{ime} ({obj.get_username()})" if ime else obj.get_username()


class ZahtevZaPotpisForm(forms.Form):
    prilog = forms.ChoiceField(label="Fajl za potpis (PDF)", widget=forms.Select(attrs={"class": "form-select"}))
    potpisnik = IzborKorisnika(queryset=None, label="Potpisnik", empty_label="— izaberite potpisnika —",
                               widget=forms.Select(attrs={"class": "form-select select2-method"}))
    poruka = forms.CharField(required=False, max_length=500, label="Poruka potpisniku",
                             widget=forms.TextInput(attrs={"class": "form-control"}))

    def __init__(self, *args, predmet, **kwargs):
        from django.contrib.auth import get_user_model

        from arhiva.services.potpis import pdf_fajlovi

        super().__init__(*args, **kwargs)
        self.pdf = {str(p.pk): p for p in pdf_fajlovi(predmet)}
        self.fields["prilog"].choices = [(pk, p.naziv) for pk, p in self.pdf.items()]
        if self.pdf:
            self.initial.setdefault("prilog", next((pk for pk, p in self.pdf.items() if p.glavni), next(iter(self.pdf))))
        self.fields["potpisnik"].queryset = (get_user_model().objects.filter(is_active=True)
                                             .order_by("last_name", "first_name", "username"))

    def clean_prilog(self):
        return self.pdf[self.cleaned_data["prilog"]]


class VratiPotpisanForm(forms.Form):
    fajl = forms.FileField(label="Potpisani PDF", widget=forms.ClearableFileInput(attrs={"class": "form-control",
                                                                                       "accept": ".pdf"}))


class OdbijPotpisForm(forms.Form):
    razlog = forms.CharField(label="Razlog", widget=forms.TextInput(attrs={"class": "form-control",
                                                                         "placeholder": "Zašto dokument nije potpisan"}))


class OtpremaForm(forms.Form):
    nacin = forms.ChoiceField(choices=Otprema.Nacin.choices, label="Način slanja", widget=forms.RadioSelect)
    primalac = forms.CharField(max_length=255, label="Primalac", widget=forms.TextInput(attrs=FIRMA))
    adresa = forms.CharField(required=False, max_length=500, label="Adresa",
                             widget=forms.TextInput(attrs={"class": "form-control",
                                                           "placeholder": "e-adresa (više njih odvojiti zarezom) ili poštanska adresa"}))
    datum = forms.DateField(label="Datum slanja", widget=forms.DateInput(attrs=DATUM, format="%Y-%m-%d"))
    prilozi = forms.ModelMultipleChoiceField(queryset=None, required=False, label="Fajlovi koji se šalju",
                                             widget=forms.CheckboxSelectMultiple)
    naslov = forms.CharField(required=False, max_length=300, label="Naslov poruke",
                             widget=forms.TextInput(attrs={"class": "form-control"}))
    tekst = forms.CharField(required=False, label="Tekst poruke",
                            widget=forms.Textarea(attrs={"class": "form-control", "rows": 6}))

    def __init__(self, *args, predmet, **kwargs):
        from django.conf import settings

        from arhiva.services import otprema

        super().__init__(*args, **kwargs)
        self.fields["prilozi"].queryset = predmet.prilozi.order_by("pk")
        self.fields["prilozi"].label_from_instance = lambda p: p.naziv
        primalac = predmet.slanje_firma or predmet.prijem_firma
        naslov, tekst = otprema.predlog_poruke(predmet)
        potpisan = (ZahtevZaPotpis.objects.filter(predmet=predmet, status=ZahtevZaPotpis.Status.POTPISAN)
                    .order_by("-zavrseno_at").values_list("potpisani_prilog_id", flat=True).first())
        glavni = predmet.prilozi.filter(glavni=True).values_list("pk", flat=True).first()
        for kljuc, vrednost in {
            "nacin": Otprema.Nacin.EPOSTA if settings.ARHIVA_SLANJE_EPOSTOM else Otprema.Nacin.EPOSTA_VAN,
            "primalac": primalac if not primalac.isdigit() else "",
            "adresa": otprema.predlog_adrese(primalac),
            "datum": timezone.localdate(), "naslov": naslov, "tekst": tekst,
            "prilozi": [pk for pk in (potpisan or glavni,) if pk],
        }.items():
            self.initial.setdefault(kljuc, vrednost)
