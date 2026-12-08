from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from arhiva import oj
from arhiva.models import Kategorija, Korespondent, Predmet, Smer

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
    po_strani = forms.TypedChoiceField(required=False, coerce=int, empty_value=None,
                                       choices=[(n, n) for n in (10, 25, 50, 100)])

    def __init__(self, *args, oj_izbor=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.oj_izbor = list(oj_izbor)
