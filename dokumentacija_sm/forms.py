import os

from django import forms
from django.conf import settings
from django.utils import timezone

from dokumentacija_sm.models import Dokument, Izdanje

IZVORNI_TIPOVI = {".doc", ".docx", ".xls", ".xlsx"}


def _datum(**kwargs):
    return forms.DateField(widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
                           **kwargs)


def _proveri_velicinu(fajl):
    najvise = settings.DOKUMENTACIJA_SM_MAX_FAJL
    if fajl.size > najvise:
        raise forms.ValidationError(f"Fajl je veći od {najvise // (1024 * 1024)} MB.")


class FilterForm(forms.Form):
    """Filteri spiska po obrascu ostatka aplikacije: menjaju se bez dugmeta (`data-auto-filter`).

    Polje za tekst mora imati `data-visible-filter` — `base.html` inače sakriva svako `q` u GET formi.
    """
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "type": "search", "class": "form-control", "placeholder": "Oznaka ili naziv",
        "data-auto-filter": "", "data-visible-filter": ""}))
    vrsta = forms.ChoiceField(required=False, choices=[("", "Sve vrste")] + list(Dokument.Vrsta.choices),
                              widget=forms.Select(attrs={"class": "form-control", "data-auto-filter": ""}))
    povuceni = forms.BooleanField(required=False, label="I povučeni",
                                  widget=forms.CheckboxInput(attrs={"class": "form-check-input", "data-auto-filter": ""}))


class DokumentForm(forms.ModelForm):
    class Meta:
        model = Dokument
        fields = ["oznaka", "naziv", "vrsta", "proistice_iz", "vlasnik", "redosled", "napomena"]
        widgets = {
            "oznaka": forms.TextInput(attrs={"class": "form-control", "placeholder": "npr. IP 15"}),
            "naziv": forms.TextInput(attrs={"class": "form-control"}),
            "vrsta": forms.Select(attrs={"class": "form-select"}),
            "proistice_iz": forms.Select(attrs={"class": "form-select"}),
            "vlasnik": forms.TextInput(attrs={"class": "form-control", "placeholder": "npr. Služba za SM IMS"}),
            "redosled": forms.NumberInput(attrs={"class": "form-control"}),
            "napomena": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Dokument.objects.exclude(oznaka="").order_by("oznaka")
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        self.fields["proistice_iz"].queryset = qs
        self.fields["proistice_iz"].empty_label = "—"

    def clean_oznaka(self):
        return " ".join((self.cleaned_data.get("oznaka") or "").split())


class IzdanjeForm(forms.Form):
    oznaka = forms.CharField(label="Oznaka izdanja", max_length=40,
                             widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "npr. i9"}))
    opis_izmene = forms.CharField(label="Opis izmene", required=False,
                                  widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}))
    pdf = forms.FileField(label="PDF", widget=forms.ClearableFileInput(attrs={"class": "form-control",
                                                                               "accept": ".pdf"}))
    izvorni = forms.FileField(label="Izvorni fajl (Word/Excel)", required=False,
                              widget=forms.ClearableFileInput(attrs={"class": "form-control",
                                                                     "accept": ".doc,.docx,.xls,.xlsx"}))

    def __init__(self, *args, dokument, **kwargs):
        self.dokument = dokument
        super().__init__(*args, **kwargs)

    def clean_oznaka(self):
        oznaka = " ".join(self.cleaned_data["oznaka"].split())
        if Izdanje.objects.filter(dokument=self.dokument, oznaka__iexact=oznaka).exists():
            raise forms.ValidationError("Dokument već ima izdanje sa ovom oznakom.")
        return oznaka

    def clean_pdf(self):
        fajl = self.cleaned_data["pdf"]
        if os.path.splitext(fajl.name)[1].lower() != ".pdf":
            raise forms.ValidationError("Izaberite PDF fajl.")
        _proveri_velicinu(fajl)
        fajl.seek(0)
        if fajl.read(5) != b"%PDF-":
            raise forms.ValidationError("Fajl nije ispravan PDF.")
        fajl.seek(0)
        return fajl

    def clean_izvorni(self):
        fajl = self.cleaned_data.get("izvorni")
        if fajl:
            if os.path.splitext(fajl.name)[1].lower() not in IZVORNI_TIPOVI:
                raise forms.ValidationError("Izvorni fajl je Word (.doc, .docx) ili Excel (.xls, .xlsx).")
            _proveri_velicinu(fajl)
        return fajl


class ObjavaForm(forms.Form):
    datum_odobrenja = _datum(label="Datum odobrenja")
    odobrio = forms.CharField(label="Odobrio", max_length=150, required=False,
                              widget=forms.TextInput(attrs={"class": "form-control",
                                                            "placeholder": "ime i funkcija, kao na dokumentu"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["datum_odobrenja"].initial = timezone.localdate()


class PovlacenjeForm(forms.Form):
    datum = _datum(label="Datum povlačenja")
    razlog = forms.CharField(label="Razlog", widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["datum"].initial = timezone.localdate()
