"""Arhiva — ekrani po uzoru na Kancelarko: knjige dokumenata, pregled knjige (izvoz, štampa), zavedi dokument, detalj
upisa (izmena, podbroj, fajlovi, storno, istorija), adresar, arhivska knjiga (prepis), lokacije; šifarnik kategorija.

`views` samo prikazuje; broj i pravila su u `services.delovodnik`.
"""
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView

from arhiva import oj
from arhiva.access import predmeti
from arhiva.forms import (AktForm, FilterArhivskeKnjigeForm, FilterKnjigeForm, IzmenaForm, KorespondentForm,
                          LokacijaForm, NovaKnjigaForm, OdbijPotpisForm, OtpremaForm, PisarnicaForm, PrilogForm,
                          StornoForm, StvaralacForm, UpisArhivskeKnjigeForm, VratiPotpisanForm, ZahtevZaPotpisForm)
from arhiva.models import (Akt, BrojacArhivskeKnjige, EvidencionaKnjiga, GrupaKategorija, Kategorija, Korespondent,
                           Lokacija, Otprema, Predmet, Prilog, Stvaralac, UpisArhivskeKnjige, VerzijaListe,
                           ZahtevZaPotpis)
from arhiva.pretraga import reci_upita
from arhiva.services import adresar, arhivska_knjiga, delovodnik, kancelarko, otprema, potpis
from arhiva.services import prilozi as prilozi_servis
from core.mixins import RolePermissionRequiredMixin, role_permission_required, user_has_role_permission


class ArhivaContextMixin:
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["current_app"] = "arhiva"
        ctx["sidebar_template"] = "sidebar_arhiva.html"
        return ctx


def _vidljivi(user):
    return predmeti(Predmet.objects.select_related("knjiga", "kategorija", "glavna_oj", "zaveo"), user)


def _sa_oznakom_oj(predmeti_):
    """Svakom predmetu dodaje `oj_oznaka` („43 · Naziv”), jednim upitom za celu stranu."""
    predmeti_ = list(predmeti_)
    oznake = oj.oznake_cvorova({p.glavna_oj_id for p in predmeti_})
    for p in predmeti_:
        p.oj_oznaka = oznake.get(p.glavna_oj_id, "")
    return predmeti_


class KnjigeView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Knjige dokumenata (kao u Kancelarku): jedna knjiga delovodnika po godini.

    Stara adresa `?godina=2026` vodi pravo u knjigu te godine."""

    template_name = "arhiva/knjige.html"

    def get(self, request, *args, **kwargs):
        godina = request.GET.get("godina", "")
        if godina.isdigit():
            knjiga = EvidencionaKnjiga.objects.filter(vrsta=EvidencionaKnjiga.Vrsta.DELOVODNIK, godina=int(godina),
                                                      oznaka="").first()
            if knjiga:
                return redirect("arhiva:knjiga", pk=knjiga.pk)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        knjige = list(EvidencionaKnjiga.objects.filter(vrsta=EvidencionaKnjiga.Vrsta.DELOVODNIK)
                      .select_related("brojac").annotate(broj_upisa=Count("predmeti")).order_by("-godina", "oznaka"))
        for k in knjige:
            k.poslednji_broj = getattr(getattr(k, "brojac", None), "poslednji_broj", 0)
        ctx.update(title="Knjige dokumenata", knjige=knjige,
                   moze_upis=user_has_role_permission(self.request.user, "arhiva:pisarnica"),
                   moze_novu=user_has_role_permission(self.request.user, "arhiva:knjiga_nova"))
        return ctx


class KnjigaView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Pregled knjige dokumenata po uzoru na Kancelarko: kolone, filteri, 10/25/50/100 po strani, izvoz u Excel
    sa istim kolonama kao izvoz iz Kancelarka (`?izvoz=xlsx`)."""

    template_name = "arhiva/knjiga.html"
    required_permission_code = "arhiva:delovodnik"
    PO_STRANI = (10, 25, 50, 100)

    def dispatch(self, request, *args, **kwargs):
        self.knjiga = get_object_or_404(EvidencionaKnjiga.objects.select_related("brojac"), pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        self.forma = FilterKnjigeForm(request.GET or None, oj_izbor=self._oj_izbor())
        if request.GET.get("izvoz") == "xlsx":
            return self._izvoz()
        if request.GET.get("izvoz") == "stampa":
            return self._stampa()
        return super().get(request, *args, **kwargs)

    def _oj_izbor(self):
        return sorted(set(self.knjiga.predmeti.exclude(oj_tekst="").values_list("oj_tekst", flat=True)),
                      key=lambda s: (not s.isdigit(), s.zfill(8) if s.isdigit() else s))

    def _upisi(self):
        qs = _vidljivi(self.request.user).filter(knjiga=self.knjiga)
        if self.forma.is_valid():
            f = self.forma.cleaned_data
            if f.get("od"):
                qs = qs.filter(datum_zavodjenja__gte=f["od"])
            if f.get("do"):
                qs = qs.filter(datum_zavodjenja__lte=f["do"])
            if f.get("oj"):
                qs = qs.filter(oj_tekst=f["oj"])
            if f.get("vrsta"):
                qs = qs.filter(smer=f["vrsta"])
            if f.get("fajl") == "da":
                qs = qs.filter(pk__in=Prilog.objects.filter(predmet__knjiga=self.knjiga).values("predmet_id"))
            elif f.get("fajl") == "ne":
                qs = qs.exclude(pk__in=Prilog.objects.filter(predmet__knjiga=self.knjiga).values("predmet_id"))
            if f.get("potpis"):
                qs = qs.filter(pk__in=ZahtevZaPotpis.objects.filter(predmet__knjiga=self.knjiga, status=f["potpis"])
                               .values("predmet_id"))
            poslati = Otprema.objects.filter(predmet__knjiga=self.knjiga, ishod=Otprema.Ishod.POSLATO).values("predmet_id")
            if f.get("poslato") == "da":
                qs = qs.filter(pk__in=poslati)
            elif f.get("poslato") == "ne":
                qs = qs.exclude(pk__in=poslati)
            for rec in reci_upita(f.get("q")):
                qs = qs.filter(pretraga__icontains=rec)
        return qs

    NAJVISE_ZA_STAMPU = 3000

    def _stampa(self):
        qs = self._upisi().order_by("osnovni_broj")
        ukupno = qs.count()
        redovi = _sa_oznakom_oj(qs[:self.NAJVISE_ZA_STAMPU])
        return render(self.request, "arhiva/knjiga_stampa.html", {
            "knjiga": self.knjiga, "redovi": redovi, "ukupno": ukupno, "skraceno": ukupno > self.NAJVISE_ZA_STAMPU,
            "najvise": self.NAJVISE_ZA_STAMPU, "forma": self.forma, "sada": timezone.localtime()})

    def _izvoz(self):
        sadrzaj = kancelarko.izvoz_xlsx(self._upisi().order_by("osnovni_broj"))
        odgovor = HttpResponse(sadrzaj, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        odgovor["Content-Disposition"] = f'attachment; filename="delovodnik_info_{self.knjiga.godina}.xlsx"'
        return odgovor

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        knjiga = self.knjiga
        po_strani = self.forma.cleaned_data.get("po_strani") if self.forma.is_valid() else None
        po_strani = po_strani if po_strani in self.PO_STRANI else 25
        strana = Paginator(self._upisi().order_by("-osnovni_broj"), po_strani).get_page(self.request.GET.get("page"))
        _dodaj_brojeve(strana.object_list)
        parametri = self.request.GET.copy()
        parametri.pop("page", None)
        parametri.pop("izvoz", None)
        poslednji = getattr(getattr(knjiga, "brojac", None), "poslednji_broj", 0)
        ctx.update(title=str(knjiga), knjiga=knjiga, forma=self.forma, strana=strana, po_strani=self.PO_STRANI,
                   redovi=_sa_oznakom_oj(strana.object_list), parametri=parametri.urlencode(),
                   poslednji_broj=poslednji, sledeci_broj=poslednji + 1,
                   ukupno=knjiga.predmeti.count(),
                   samo_citanje=knjiga.istorijska or knjiga.zakljucena,
                   moze_upis=(user_has_role_permission(self.request.user, "arhiva:pisarnica")
                              and knjiga.otvorena_za_upis))
        return ctx


def _dodaj_brojeve(predmeti_):
    """Broj akata (podbrojeva) i fajlova po upisu, jednim upitom za celu stranu."""
    predmeti_ = list(predmeti_)
    ids = [p.pk for p in predmeti_]
    # order_by() briše podrazumevani redosled modela (preko upisa i godine knjige): SQL Server ne dozvoljava u ORDER BY
    # kolonu koje nema u GROUP BY (greška 8127), a SQLite u testovima to propušta.
    akti = dict(Akt.objects.filter(predmet_id__in=ids).order_by().values_list("predmet_id").annotate(n=Count("pk")))
    fajlovi = dict(Prilog.objects.filter(predmet_id__in=ids).order_by().values_list("predmet_id").annotate(n=Count("pk")))
    stanje = potpis.stanje_potpisa(ids)
    poslati = otprema.poslati_upisi(ids)
    for p in predmeti_:
        p.broj_akata, p.broj_fajlova = akti.get(p.pk, 0), fajlovi.get(p.pk, 0)
        p.ceka_potpis = ZahtevZaPotpis.Status.CEKA in stanje.get(p.pk, ())
        p.potpisan = ZahtevZaPotpis.Status.POTPISAN in stanje.get(p.pk, ())
        p.poslat = p.pk in poslati
    return predmeti_


class PisarnicaView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Zavedi dokument u knjigu dokumenata (kao u Kancelarku). Posle upisa forma ostaje otvorena sa istom knjigom i
    OJ, za sledeći dokument (oko 60 upisa dnevno)."""

    template_name = "arhiva/pisarnica.html"
    SESIJA = "arhiva_pisarnica_poslednje"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        pocetno = dict(self.request.session.get(self.SESIJA, {}))
        if (self.request.GET.get("knjiga") or "").isdigit():
            pocetno["knjiga"] = self.request.GET["knjiga"]
        forma = kwargs.get("forma") or PisarnicaForm(initial=pocetno)
        knjiga = forma.knjige.get(str(forma["knjiga"].value() or "")) or next(iter(forma.knjige.values()), None)
        danas = timezone.localdate()
        poslednji = []
        if knjiga:
            poslednji = _sa_oznakom_oj(_vidljivi(self.request.user).filter(knjiga=knjiga, datum_zavodjenja=danas)
                                       .order_by("-zavedeno_at")[:15])
        brojac = getattr(knjiga, "brojac", None) if knjiga else None
        ctx.update(title="Zavedi dokument", forma=forma, poslednji=poslednji, knjiga=knjiga,
                   sledeci_broj=(brojac.poslednji_broj if brojac else 0) + 1,
                   ima_oj=len(forma.fields["glavna_oj"].choices) > 1,
                   ima_listu=VerzijaListe.objects.filter(aktivna=True).exists(),
                   moze_novu=user_has_role_permission(self.request.user, "arhiva:knjiga_nova"))
        return ctx

    def post(self, request, *args, **kwargs):
        forma = PisarnicaForm(request.POST, request.FILES)
        if forma.is_valid():
            f = forma.cleaned_data
            try:
                predmet = delovodnik.zavedi(
                    knjiga=f["knjiga"], datum=f["datum_zavodjenja"], naslov=f["naslov"], glavna_oj=f["glavna_oj"],
                    zaveo=request.user, prijem_firma=f["prijem_firma"], slanje_firma=f["slanje_firma"],
                    kategorija=f["kategorija"], napomena=f["napomena"], glavni_fajl=f.get("glavni_fajl"),
                    prilozi=f.get("prilozi") or [])
            except ValidationError as exc:
                forma.add_error(None, "; ".join(exc.messages))
            else:
                request.session[self.SESIJA] = {"knjiga": str(f["knjiga"].pk), "glavna_oj": str(f["glavna_oj"].pk)}
                fajlova = len(getattr(predmet, "novi_prilozi", []))
                messages.success(request, f"Zavedeno pod brojem {predmet.delovodni_broj}: {predmet.naslov}"
                                 + (f" (fajlova: {fajlova})" if fajlova else ""))
                for poruka in prilozi_servis.isti_fajlovi(getattr(predmet, "novi_prilozi", [])):
                    messages.warning(request, poruka)
                return redirect(f"{reverse('arhiva:pisarnica')}?knjiga={f['knjiga'].pk}")
        return self.render_to_response(self.get_context_data(forma=forma), status=400)


class PredmetDetailView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    template_name = "arhiva/predmet_detail.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        predmet = get_object_or_404(_vidljivi(self.request.user), pk=self.kwargs["pk"])
        user = self.request.user
        otvorena = predmet.knjiga.otvorena_za_upis
        moze = {kod: user_has_role_permission(user, f"arhiva:{kod}")
                for kod in ("akt_add", "predmet_storniraj", "predmet_izmena", "prilog_dodaj", "potpis_zatrazi",
                            "potpis_povuci", "otprema")}
        aktivan = otvorena and not predmet.storniran
        ctx.update(title=f"Predmet {predmet.delovodni_broj}", predmet=predmet,
                   akti=predmet.akti.select_related("zaveo").prefetch_related("prilozi").order_by("podbroj"),
                   prilozi=predmet.prilozi.select_related("akt", "dodao"),
                   istorija=predmet.istorija.select_related("ko"),
                   oj=_sa_oznakom_oj([predmet])[0].oj_oznaka,
                   akt_forma=kwargs.get("akt_forma") or AktForm(), storno_forma=kwargs.get("storno_forma") or StornoForm(),
                   prilog_forma=PrilogForm(),
                   samo_citanje=not otvorena,
                   moze_akt=moze["akt_add"] and not predmet.storniran and otvorena,
                   moze_storno=moze["predmet_storniraj"] and not predmet.storniran and not predmet.knjiga.istorijska,
                   moze_izmenu=moze["predmet_izmena"] and not predmet.storniran and otvorena,
                   moze_prilog=moze["prilog_dodaj"] and not predmet.storniran and otvorena,
                   zahtevi=predmet.zahtevi_za_potpis.select_related("prilog", "potpisnik", "potpisani_prilog",
                                                                    "zatrazio"),
                   otpreme=predmet.otpreme.select_related("poslao").prefetch_related("prilozi"),
                   moze_potpis=moze["potpis_zatrazi"] and aktivan,
                   moze_povuci=moze["potpis_povuci"] and aktivan,
                   moze_otpremu=moze["otprema"] and aktivan)
        if ctx["moze_potpis"]:
            ctx["potpis_forma"] = kwargs.get("potpis_forma") or ZahtevZaPotpisForm(predmet=predmet)
        return ctx


def _predmet(request, pk):
    return get_object_or_404(_vidljivi(request.user), pk=pk)


@login_required
@require_POST
@role_permission_required()
def akt_add(request, pk):
    predmet = _predmet(request, pk)
    forma = AktForm(request.POST, request.FILES)
    if forma.is_valid():
        podaci = dict(forma.cleaned_data)
        fajl = podaci.pop("fajl", None)
        try:
            if fajl:
                prilozi_servis.proveri(fajl)
            akt = delovodnik.dodaj_podbroj(predmet, zaveo=request.user, fajl=fajl, **podaci)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            messages.success(request, f"Upisan akt {akt.delovodni_broj}.")
    else:
        messages.error(request, "Proverite datum i opis akta.")
    return redirect("arhiva:predmet_detail", pk=predmet.pk)


@login_required
@require_POST
@role_permission_required()
def predmet_storniraj(request, pk):
    predmet = _predmet(request, pk)
    forma = StornoForm(request.POST)
    if forma.is_valid():
        try:
            delovodnik.storniraj(predmet, razlog=forma.cleaned_data["razlog"], ko=request.user)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            messages.success(request, f"Predmet {predmet.delovodni_broj} je storniran. Broj se ne koristi ponovo.")
    else:
        messages.error(request, "Unesite razlog storna.")
    return redirect("arhiva:predmet_detail", pk=predmet.pk)


@login_required
@role_permission_required()
def predmet_izmena(request, pk):
    """Izmena upisa (samo arhivar, O-11): predmet, firme, kategorija, napomena. Svaka izmena ide u istoriju."""
    predmet = _predmet(request, pk)
    forma = IzmenaForm(request.POST or None, predmet=predmet)
    if request.method == "POST" and forma.is_valid():
        try:
            _, promene = delovodnik.izmeni(predmet, ko=request.user, **forma.cleaned_data)
        except ValidationError as exc:
            forma.add_error(None, "; ".join(exc.messages))
        else:
            messages.success(request, f"Upis {predmet.delovodni_broj} je izmenjen." if promene else "Nema izmena.")
            return redirect("arhiva:predmet_detail", pk=predmet.pk)
    return render(request, "arhiva/predmet_izmena.html", {
        "title": f"Izmena upisa {predmet.delovodni_broj}", "predmet": predmet, "forma": forma,
        "current_app": "arhiva", "sidebar_template": "sidebar_arhiva.html"}, status=400 if forma.errors else 200)


@login_required
@require_POST
@role_permission_required()
def prilog_dodaj(request, pk):
    predmet = _predmet(request, pk)
    forma = PrilogForm(request.POST, request.FILES)
    if not forma.is_valid():
        for greske in forma.errors.values():
            messages.error(request, " ".join(greske))
        return redirect("arhiva:predmet_detail", pk=predmet.pk)
    if not predmet.knjiga.otvorena_za_upis or predmet.storniran:
        messages.error(request, "U ovaj upis se ne dodaju fajlovi (knjiga je samo za čitanje ili je upis storniran).")
        return redirect("arhiva:predmet_detail", pk=predmet.pk)
    fajlovi = forma.cleaned_data["fajlovi"]
    try:
        with transaction.atomic():
            glavni = forma.cleaned_data["glavni"] and not predmet.prilozi.filter(glavni=True).exists()
            dodati = prilozi_servis.dodaj_sve(predmet, glavni_fajl=fajlovi[0] if glavni else None,
                                              prilozi=fajlovi[1:] if glavni else fajlovi, ko=request.user)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, f"Dodato fajlova: {len(dodati)}.")
        for poruka in prilozi_servis.isti_fajlovi(dodati):
            messages.warning(request, poruka)
    return redirect("arhiva:predmet_detail", pk=predmet.pk)


@login_required
@role_permission_required("arhiva:predmet_detail")
def prilog(request, pk):
    """Fajl upisa: PDF i slike se otvaraju u pregledaču, ostalo se preuzima. Obuhvat kao za upis (inače 404)."""
    p = get_object_or_404(Prilog.objects.select_related("predmet"), pk=pk,
                          predmet__in=_vidljivi(request.user).values("pk"))
    try:
        otvoren = p.fajl.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404("Fajl nije pronađen u skladištu.")
    u_pregledacu = p.naziv.lower().endswith((".pdf", ".png", ".jpg", ".jpeg")) and request.GET.get("preuzmi") != "1"
    return FileResponse(otvoren, filename=p.naziv, as_attachment=not u_pregledacu)


class NovaKnjigaView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Nova knjiga dokumenata (Kancelarko: Knjige dokumenata „+”): delovodnik za novu godinu ili probna knjiga."""

    template_name = "arhiva/knjiga_nova.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(title="Nova knjiga dokumenata", forma=kwargs.get("forma") or NovaKnjigaForm())
        return ctx

    def post(self, request, *args, **kwargs):
        forma = NovaKnjigaForm(request.POST)
        if forma.is_valid():
            f = forma.cleaned_data
            try:
                knjiga = delovodnik.nova_knjiga(godina=f["godina"], probna=f["probna"], naziv=f["naziv"], ko=request.user)
            except ValidationError as exc:
                forma.add_error(None, "; ".join(exc.messages))
            else:
                messages.success(request, f"Otvorena je knjiga „{knjiga}”.")
                return redirect("arhiva:knjiga", pk=knjiga.pk)
        return self.render_to_response(self.get_context_data(forma=forma), status=400)


class AdresarView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Adresar (kao u Kancelarku): firme i lica za prijem i slanje dokumenata."""

    template_name = "arhiva/adresar.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        qs = Korespondent.objects.all()
        for rec in reci_upita(g.get("q")):
            qs = qs.filter(pretraga__icontains=rec)
        if g.get("status") == "aktivni":
            qs = qs.filter(aktivan=True)
        elif g.get("status") == "neaktivni":
            qs = qs.filter(aktivan=False)
        if g.get("eadresa") == "da":
            qs = qs.exclude(e_adresa="")
        strana = Paginator(qs.order_by("naziv"), 50).get_page(g.get("page"))
        upisa = adresar.broj_upisa(k.naziv for k in strana.object_list)
        for k in strana.object_list:
            k.broj_upisa = upisa.get(k.naziv, 0)
        parametri = g.copy()
        parametri.pop("page", None)
        ctx.update(title="Adresar", strana=strana, parametri=parametri.urlencode(), ukupno=Korespondent.objects.count(),
                   filteri={"q": g.get("q", ""), "status": g.get("status", ""), "eadresa": g.get("eadresa", "")},
                   moze_izmenu=user_has_role_permission(self.request.user, "arhiva:adresar_izmena"),
                   moze_novi=user_has_role_permission(self.request.user, "arhiva:adresar_novi"))
        return ctx


def _korespondent_forma(request, korespondent=None):
    forma = KorespondentForm(request.POST or None, instance=korespondent)
    if request.method == "POST" and forma.is_valid():
        k = forma.save(commit=False)
        if korespondent is None:
            k.kreirao = request.user
        k.save()
        messages.success(request, f"Sačuvano: {k.naziv}.")
        return redirect(f"{reverse('arhiva:adresar')}?q={quote(k.naziv)}")
    naslov = f"Adresar: {korespondent.naziv}" if korespondent else "Adresar: nova firma"
    upisa = adresar.broj_upisa([korespondent.naziv]).get(korespondent.naziv, 0) if korespondent else 0
    return render(request, "arhiva/korespondent.html", {
        "title": naslov, "forma": forma, "korespondent": korespondent, "broj_upisa": upisa,
        "current_app": "arhiva", "sidebar_template": "sidebar_arhiva.html"}, status=400 if forma.errors else 200)


@login_required
@role_permission_required()
def adresar_novi(request):
    return _korespondent_forma(request)


@login_required
@role_permission_required()
def adresar_izmena(request, pk):
    return _korespondent_forma(request, get_object_or_404(Korespondent, pk=pk))


@login_required
def adresar_predlozi(request):
    """Nazivi iz adresara za polja „Prijem” i „Slanje” (JSON). Za one koji zavode ili menjaju upise."""
    if not any(user_has_role_permission(request.user, kod) for kod in ("arhiva:pisarnica", "arhiva:predmet_izmena")):
        raise PermissionDenied("Nemate potrebnu dozvolu za pristup.")
    return JsonResponse({"nazivi": adresar.predlozi(request.GET.get("q", ""))}, json_dumps_params={"ensure_ascii": False})


class KategorijeView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Šifarnik: Lista kategorija sa rokovima čuvanja (aktivna verzija ili izabrana)."""

    template_name = "arhiva/kategorije.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g = self.request.GET
        verzije = VerzijaListe.objects.all()
        verzija = verzije.filter(pk=g.get("verzija")).first() if (g.get("verzija") or "").isdigit() else None
        verzija = verzija or verzije.filter(aktivna=True).first() or verzije.first()
        qs = Kategorija.objects.filter(verzija=verzija).select_related("grupa", "duplikat_od") if verzija else Kategorija.objects.none()
        for rec in (g.get("q") or "").split():
            qs = qs.filter(naziv__icontains=rec)
        rok = g.get("rok", "")
        if rok == "trajno":
            qs = qs.filter(trajno=True, operativno=False)
        elif rok == "operativno":
            qs = qs.filter(operativno=True)
        elif rok == "godine":
            qs = qs.filter(trajno=False, rok_godina__isnull=False)
        elif rok == "uslov":
            qs = qs.exclude(pocetak_roka=Kategorija.PocetakRoka.ZAVRSETAK_PREDMETA)
        if (g.get("grupa") or "").isdigit():
            qs = qs.filter(grupa_id=g["grupa"])
        ctx.update(title="Lista kategorija", verzija=verzija, verzije=verzije, kategorije=qs.order_by("redni_broj"),
                   grupe=GrupaKategorija.objects.filter(verzija=verzija) if verzija else [],
                   filteri={"q": g.get("q", ""), "rok": rok, "grupa": g.get("grupa", "")})
        return ctx


# ---------------------------------------------------------------- arhivska knjiga (K3)

class ArhivskaKnjigaView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Arhivska knjiga (kao u Kancelarku): 11 rubrika obrasca AK, filteri po statusu, štampa, izvoz u Excel i PDF
    prepis (`?izvoz=xlsx|pdf|stampa`, uz primenjene filtere)."""

    template_name = "arhiva/arhivska_knjiga.html"
    PO_STRANI = (10, 25, 50, 100)

    def get(self, request, *args, **kwargs):
        self.forma = FilterArhivskeKnjigeForm(request.GET or None)
        izvoz = request.GET.get("izvoz")
        if izvoz == "xlsx":
            odgovor = HttpResponse(arhivska_knjiga.izvoz_xlsx(self._upisi()),
                                   content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            odgovor["Content-Disposition"] = f'attachment; filename="arhivska_knjiga{self._sufiks()}.xlsx"'
            return odgovor
        if izvoz == "pdf":
            try:
                sadrzaj = arhivska_knjiga.prepis_pdf(self._upisi(), godina=self._godina())
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages))
                return redirect(f"{reverse('arhiva:arhivska_knjiga')}?{self._parametri()}")
            odgovor = HttpResponse(sadrzaj, content_type="application/pdf")
            odgovor["Content-Disposition"] = f'inline; filename="prepis_arhivske_knjige{self._sufiks()}.pdf"'
            return odgovor
        if izvoz == "stampa":
            upisi = self._upisi()
            for u in upisi:
                u.rubrike = arhivska_knjiga.rubrike(u)
            return render(request, "arhiva/arhivska_knjiga_stampa.html", {
                "upisi": upisi, "rubrike": arhivska_knjiga.RUBRIKE, "godina": self._godina(),
                "stvaralac": Stvaralac.podaci(), "sada": timezone.localtime()})
        return super().get(request, *args, **kwargs)

    def _godina(self):
        return self.forma.cleaned_data.get("godina") if self.forma.is_valid() else None

    def _sufiks(self):
        return f"_{self._godina()}" if self._godina() else ""

    def _parametri(self):
        parametri = self.request.GET.copy()
        for kljuc in ("page", "izvoz"):
            parametri.pop(kljuc, None)
        return parametri.urlencode()

    def _upisi(self):
        qs = UpisArhivskeKnjige.objects.select_related("lokacija__roditelj__roditelj__roditelj", "kategorija")
        if self.forma.is_valid():
            f = self.forma.cleaned_data
            if f.get("godina"):
                qs = arhivska_knjiga.za_godinu(qs, f["godina"])
            if f.get("status"):
                qs = arhivska_knjiga.po_statusu(qs, f["status"])
            if f.get("nosac"):
                qs = qs.filter(nosac=f["nosac"])
            for rec in reci_upita(f.get("q")):
                qs = qs.filter(pretraga__icontains=rec)
        return qs.order_by("redni_broj")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        po_strani = self.forma.cleaned_data.get("po_strani") if self.forma.is_valid() else None
        po_strani = po_strani if po_strani in self.PO_STRANI else 25
        strana = Paginator(self._upisi().reverse(), po_strani).get_page(self.request.GET.get("page"))
        for u in strana.object_list:
            u.rubrike = arhivska_knjiga.rubrike(u)
        danas = timezone.localdate()
        ctx.update(title="Arhivska knjiga", forma=self.forma, strana=strana, po_strani=self.PO_STRANI,
                   rubrike=arhivska_knjiga.RUBRIKE, parametri=self._parametri(),
                   ukupno=UpisArhivskeKnjige.objects.count(), sledeci_broj=arhivska_knjiga.sledeci_broj(),
                   stvaralac=Stvaralac.podaci(), prepis_godina=danas.year - 1,
                   prepis_rok=danas.replace(month=4, day=30),
                   moze_upis=user_has_role_permission(self.request.user, "arhiva:arhivska_knjiga_upis"),
                   moze_izmenu=user_has_role_permission(self.request.user, "arhiva:arhivska_knjiga_izmena"),
                   moze_podesavanja=user_has_role_permission(self.request.user, "arhiva:arhivska_knjiga_podesavanja"))
        return ctx


def _kategorije_json(forma):
    """Rubrike 5–7 za svaku ponuđenu kategoriju (forma ih popunjava pri izboru kategorije)."""
    return {str(k.pk): arhivska_knjiga.predlog_iz_kategorije(k) for k in forma.fields["kategorija"].queryset}


def _upis_forma(request, upis=None):
    forma = UpisArhivskeKnjigeForm(request.POST or None, upis=upis)
    if request.method == "POST" and forma.is_valid():
        polja = {k: v for k, v in forma.cleaned_data.items() if k != "redni_broj"}
        try:
            if upis is None:
                sacuvan = arhivska_knjiga.upisi(ko=request.user, redni_broj=forma.cleaned_data.get("redni_broj"),
                                                **polja)
            else:
                sacuvan = arhivska_knjiga.izmeni(upis, ko=request.user, **polja)
        except ValidationError as exc:
            if hasattr(exc, "error_dict"):
                for polje, greske in exc.message_dict.items():
                    forma.add_error(polje if polje in forma.fields else None, greske)
            else:
                forma.add_error(None, exc.messages)
        else:
            messages.success(request, f"Upisano pod rednim brojem {sacuvan.redni_broj}." if upis is None
                             else f"Sačuvane su izmene upisa {sacuvan.redni_broj}.")
            if upis is None and "sledeci" in request.POST:
                return redirect("arhiva:arhivska_knjiga_upis")
            return redirect(f"{reverse('arhiva:arhivska_knjiga')}?q={sacuvan.redni_broj}")
    return render(request, "arhiva/arhivska_knjiga_upis.html", {
        "title": f"Arhivska knjiga: upis {upis.redni_broj}" if upis else "Arhivska knjiga: novi upis",
        "forma": forma, "upis": upis, "sledeci_broj": arhivska_knjiga.sledeci_broj() if upis is None else None,
        "stvaralac": Stvaralac.podaci(), "kategorije_json": _kategorije_json(forma),
        "ima_lokacija": Lokacija.objects.exists(),
        "current_app": "arhiva", "sidebar_template": "sidebar_arhiva.html"}, status=400 if forma.errors else 200)


@login_required
@role_permission_required()
def arhivska_knjiga_upis(request):
    return _upis_forma(request)


@login_required
@role_permission_required()
def arhivska_knjiga_izmena(request, pk):
    return _upis_forma(request, get_object_or_404(UpisArhivskeKnjige, pk=pk))


@login_required
@role_permission_required()
def arhivska_knjiga_podesavanja(request):
    """Podaci o stvaraocu (zaglavlje prepisa) i poslednji redni broj ranije arhivske knjige."""
    stvaralac = Stvaralac.podaci()
    forma = StvaralacForm(request.POST or None, instance=stvaralac)
    if request.method == "POST" and forma.is_valid():
        try:
            arhivska_knjiga.sacuvaj_stvaraoca(forma.save(commit=False), ko=request.user)
        except ValidationError as exc:
            for polje, greske in exc.message_dict.items():
                forma.add_error(polje if polje in forma.fields else None, greske)
        else:
            messages.success(request, "Sačuvani su podaci o stvaraocu.")
            return redirect("arhiva:arhivska_knjiga")
    return render(request, "arhiva/arhivska_knjiga_podesavanja.html", {
        "title": "Arhivska knjiga: podešavanja", "forma": forma, "stvaralac": stvaralac,
        "brojac": BrojacArhivskeKnjige.objects.filter(pk=1).first(),
        "current_app": "arhiva", "sidebar_template": "sidebar_arhiva.html"}, status=400 if forma.errors else 200)


class LokacijeView(ArhivaContextMixin, LoginRequiredMixin, RolePermissionRequiredMixin, TemplateView):
    """Lokacije (Kancelarko: Fizičke lokacije): prostorije, regali, police i uređaji za rubriku 9 arhivske knjige."""

    template_name = "arhiva/lokacije.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        lokacije = list(Lokacija.objects.select_related("roditelj__roditelj__roditelj"))
        upisa = dict(UpisArhivskeKnjige.objects.filter(lokacija__isnull=False).order_by()
                     .values_list("lokacija_id").annotate(n=Count("pk")))
        for lok in lokacije:
            lok.broj_upisa = upisa.get(lok.pk, 0)
            lok.dubina = lok.puni_naziv.count(" › ")
        ctx.update(title="Lokacije", lokacije=sorted(lokacije, key=lambda lok: lok.puni_naziv.lower()),
                   moze_izmenu=user_has_role_permission(self.request.user, "arhiva:lokacija_izmena"),
                   moze_novu=user_has_role_permission(self.request.user, "arhiva:lokacija_nova"))
        return ctx


def _lokacija_forma(request, lokacija=None):
    forma = LokacijaForm(request.POST or None, instance=lokacija,
                         initial={"roditelj": request.GET.get("u")} if lokacija is None else None)
    if request.method == "POST" and forma.is_valid():
        lok = forma.save(commit=False)
        if lokacija is None:
            lok.kreirao = request.user
        lok.save()
        messages.success(request, f"Sačuvano: {lok.puni_naziv}.")
        return redirect("arhiva:lokacije")
    return render(request, "arhiva/lokacija.html", {
        "title": f"Lokacija: {lokacija.puni_naziv}" if lokacija else "Nova lokacija", "forma": forma,
        "lokacija": lokacija, "current_app": "arhiva", "sidebar_template": "sidebar_arhiva.html"},
        status=400 if forma.errors else 200)


@login_required
@role_permission_required()
def lokacija_nova(request):
    return _lokacija_forma(request)


@login_required
@role_permission_required()
def lokacija_izmena(request, pk):
    return _lokacija_forma(request, get_object_or_404(Lokacija, pk=pk))


# ---------------------------------------------------------------- potpisivanje i slanje (K4)

@login_required
@require_POST
@role_permission_required()
def potpis_zatrazi(request, pk):
    """Arhivar šalje PDF iz upisa potpisniku (Pošalji na potpis)."""
    predmet = _predmet(request, pk)
    forma = ZahtevZaPotpisForm(request.POST, predmet=predmet)
    if forma.is_valid():
        try:
            zahtev = potpis.zatrazi(predmet, ko=request.user, **forma.cleaned_data)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            messages.success(request, f"„{zahtev.prilog.naziv}” je poslat na potpis: {potpis.ime_korisnika(zahtev.potpisnik)}.")
    else:
        messages.error(request, "Izaberite PDF i potpisnika.")
    return redirect("arhiva:predmet_detail", pk=predmet.pk)


@login_required
@require_POST
@role_permission_required()
def potpis_povuci(request, pk):
    zahtev = get_object_or_404(ZahtevZaPotpis, pk=pk, predmet__in=_vidljivi(request.user).values("pk"))
    try:
        potpis.povuci(zahtev, ko=request.user, razlog=request.POST.get("razlog", ""))
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, "Zahtev za potpis je povučen.")
    return redirect("arhiva:predmet_detail", pk=zahtev.predmet_id)


class ZaPotpisivanjeView(ArhivaContextMixin, LoginRequiredMixin, TemplateView):
    """Za potpisivanje (kao u Kancelarku): dokumenti koji čekaju potpis prijavljenog korisnika i istorija potpisanih.

    Dozvola po ulozi se ne traži: korisnik vidi samo zahteve u kojima je on potpisnik."""

    template_name = "arhiva/za_potpisivanje.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        moji = (ZahtevZaPotpis.objects.filter(potpisnik=self.request.user)
                .select_related("predmet__knjiga", "prilog", "potpisani_prilog", "zatrazio"))
        ctx.update(title="Za potpisivanje", cekaju=moji.filter(status=ZahtevZaPotpis.Status.CEKA),
                   istorija=moji.exclude(status=ZahtevZaPotpis.Status.CEKA)[:50],
                   vrati_forma=VratiPotpisanForm(), odbij_forma=OdbijPotpisForm())
        return ctx


def _moj_zahtev(request, pk):
    return get_object_or_404(ZahtevZaPotpis.objects.select_related("predmet", "prilog"), pk=pk,
                             potpisnik=request.user)


@login_required
def potpis_fajl(request, pk):
    """PDF za potpis: preuzima ga potpisnik (ili ko vidi upis), da ga potpiše van aplikacije."""
    zahtev = get_object_or_404(ZahtevZaPotpis.objects.select_related("prilog"), pk=pk)
    if zahtev.potpisnik_id != request.user.pk and not (
            user_has_role_permission(request.user, "arhiva:predmet_detail")
            and _vidljivi(request.user).filter(pk=zahtev.predmet_id).exists()):
        raise Http404
    try:
        otvoren = zahtev.prilog.fajl.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404("Fajl nije pronađen u skladištu.")
    return FileResponse(otvoren, filename=zahtev.prilog.naziv, as_attachment=True)


@login_required
@require_POST
def potpis_vrati(request, pk):
    zahtev = _moj_zahtev(request, pk)
    forma = VratiPotpisanForm(request.POST, request.FILES)
    if not forma.is_valid():
        messages.error(request, "Izaberite potpisani PDF.")
        return redirect("arhiva:za_potpisivanje")
    try:
        zahtev = potpis.vrati_potpisan(zahtev, forma.cleaned_data["fajl"], ko=request.user)
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        poruka = f"Potpisani dokument je sačuvan uz upis {zahtev.predmet.delovodni_broj}."
        if zahtev.provera == ZahtevZaPotpis.Provera.IZMENJEN or "Nije moguće potvrditi" in zahtev.provera_opis:
            messages.warning(request, f"{poruka} {zahtev.provera_opis}")
        else:
            messages.success(request, poruka)
    return redirect("arhiva:za_potpisivanje")


@login_required
@require_POST
def potpis_odbij(request, pk):
    zahtev = _moj_zahtev(request, pk)
    try:
        potpis.odbij(zahtev, ko=request.user, razlog=request.POST.get("razlog", ""))
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
    else:
        messages.success(request, "Dokument je vraćen bez potpisa.")
    return redirect("arhiva:za_potpisivanje")


@login_required
@role_permission_required()
def otprema_view(request, pk):
    """Pošalji: e-pošta iz aplikacije (kada je uključena) ili zabeleška o slanju van aplikacije, poštom ili lično."""
    from django.conf import settings

    predmet = _predmet(request, pk)
    forma = OtpremaForm(request.POST or None, predmet=predmet)
    if request.method == "POST" and forma.is_valid():
        try:
            poslato = otprema.posalji(predmet, ko=request.user, **forma.cleaned_data)
        except ValidationError as exc:
            for polje, greske in (exc.message_dict.items() if hasattr(exc, "error_dict") else [(None, exc.messages)]):
                forma.add_error(polje if polje in forma.fields else None, greske)
        else:
            if poslato.ishod == Otprema.Ishod.GRESKA:
                messages.error(request, f"Slanje nije uspelo: {poslato.greska}")
            else:
                messages.success(request, f"{poslato.get_nacin_display()}: {poslato.primalac} — zabeleženo.")
            return redirect("arhiva:predmet_detail", pk=predmet.pk)
    return render(request, "arhiva/otprema.html", {
        "title": f"Pošalji {predmet.delovodni_broj}", "predmet": predmet, "forma": forma,
        "slanje_epostom": settings.ARHIVA_SLANJE_EPOSTOM,
        "current_app": "arhiva", "sidebar_template": "sidebar_arhiva.html"}, status=400 if forma.errors else 200)
