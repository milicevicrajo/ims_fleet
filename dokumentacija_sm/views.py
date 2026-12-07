"""Dokumentacija SM — ekrani faze 1 (plan 3.13a).

Zaposleni: spisak važećih dokumenata, detalj sa PDF-om, „Šta je novo”, preuzimanje obrazaca.
Urednik (Služba za SM IMS): dokument, nacrt izdanja, objava, povlačenje, brisanje nacrta, izvoz IZ 004 i IZ 006.
Pravila su u `services`; ovde se samo prikazuje.
"""
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, HttpResponseNotFound
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.html import escape
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView

from core.exporting import tabela_xlsx_response
from core.mixins import RolePermissionRequiredMixin, role_permission_required
from dokumentacija_sm import services
from dokumentacija_sm.dozvole import je_urednik
from dokumentacija_sm.forms import DokumentForm, FilterForm, IzdanjeForm, ObjavaForm, PovlacenjeForm
from dokumentacija_sm.models import Dokument, Izdanje

logger = logging.getLogger(__name__)


def _kontekst(request, **ctx):
    ctx.setdefault("current_app", "dokumentacija_sm")
    ctx.setdefault("sidebar_template", "sidebar_dokumentacija_sm.html")
    ctx.setdefault("urednik", je_urednik(request.user))
    return ctx


class DokumentacijaMixin(LoginRequiredMixin, RolePermissionRequiredMixin):
    def get_context_data(self, **kwargs):
        return _kontekst(self.request, **super().get_context_data(**kwargs))


class SpisakView(DokumentacijaMixin, TemplateView):
    template_name = "dokumentacija_sm/spisak.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        forma = FilterForm(self.request.GET or None)
        f = forma.cleaned_data if forma.is_valid() else {}
        lista = services.dokumenti(urednik=ctx["urednik"], q=f.get("q", ""), vrsta=f.get("vrsta", ""),
                                   povuceni=f.get("povuceni", False))
        ctx.update(title="Dokumentacija SM", forma=forma, grupe=services.po_vrstama(lista), ukupno=len(lista),
                   filtrirano=bool(f.get("q") or f.get("vrsta") or f.get("povuceni")))
        return ctx


class NovoView(DokumentacijaMixin, TemplateView):
    template_name = "dokumentacija_sm/novo.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        objavljena, povuceni = services.sta_je_novo()
        ctx.update(title="Dokumentacija SM — šta je novo", objavljena=objavljena, povuceni=povuceni,
                   dana=services.STA_JE_NOVO_DANA)
        return ctx


class DokumentView(DokumentacijaMixin, TemplateView):
    template_name = "dokumentacija_sm/dokument.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        dokument = get_object_or_404(Dokument.objects.select_related("proistice_iz"), pk=self.kwargs["pk"])
        urednik = ctx["urednik"]
        vazece = dokument.izdanja.filter(status=Izdanje.VAZECE).first()
        if not urednik and (dokument.povucen or not vazece):
            raise Http404("Dokument nije važeći.")
        proisticu = dokument.proisticu.filter(status=Dokument.STATUS_VAZECI)
        if not urednik:
            proisticu = proisticu.filter(izdanja__status=Izdanje.VAZECE).distinct()
        nacrti = list(dokument.izdanja.filter(status=Izdanje.NACRT)) if urednik else []
        for n in nacrti:
            n.isti_pdf = services.isti_pdf_postoji(n)
        ctx.update(title=str(dokument), dokument=dokument, vazece=vazece,
                   istorija=services.istorija(dokument, urednik=urednik), proisticu=list(proisticu),
                   nacrti=nacrti, objava_forma=ObjavaForm(),
                   # Bočna navigacija (drvo po vrstama, samo oznake): isti dokumenti koje korisnik vidi na spisku.
                   navigacija=services.po_vrstama(services.dokumenti(urednik=urednik)))
        ctx["navigacija_ukupno"] = sum(len(clanovi) for _, _, clanovi in ctx["navigacija"])
        return ctx


@xframe_options_sameorigin
@login_required
@role_permission_required()
def fajl(request, pk, vrsta_fajla):
    """PDF se otvara u stranici; izvorni fajl (Word/Excel) se preuzima. Bez dozvole za fajl — 404.

    404 se vraća kao odgovor, ne kao izuzetak: tako dobija `X-Frame-Options: SAMEORIGIN`, pa okvir sa PDF-om
    prikaže poruku umesto „refused to connect / ERR_BLOCKED_BY_RESPONSE” (Django greškama daje DENY).
    """
    if vrsta_fajla not in ("pdf", "izvorni"):
        return _fajl_nije_dostupan("Nepoznata vrsta fajla.")
    izdanje = Izdanje.objects.select_related("dokument").filter(pk=pk).first()
    if izdanje is None or not services.moze_fajl(izdanje, vrsta_fajla, urednik=je_urednik(request.user)):
        return _fajl_nije_dostupan("Fajl nije dostupan.")
    polje, naziv = ((izdanje.pdf, izdanje.pdf_naziv) if vrsta_fajla == "pdf"
                    else (izdanje.izvorni_fajl, izdanje.izvorni_naziv))
    if not polje:
        return _fajl_nije_dostupan("Izdanje nema ovaj fajl.")
    try:
        otvoren = polje.open("rb")
    except FileNotFoundError:
        logger.error("Dokumentacija SM: fajl %s izdanja %s nije u skladištu %s", polje.name, izdanje.pk,
                     polje.storage.location)
        return _fajl_nije_dostupan("Fajl nije pronađen u skladištu na serveru. Javite Službi za SM IMS ili "
                                   "administratoru aplikacije.")
    preuzmi = vrsta_fajla == "izvorni" or request.GET.get("preuzmi") == "1"
    return FileResponse(otvoren, filename=naziv or polje.name.rsplit("/", 1)[-1], as_attachment=preuzmi,
                        content_type="application/pdf" if vrsta_fajla == "pdf" else None)


def _fajl_nije_dostupan(poruka):
    return HttpResponseNotFound(
        '<div style="font:15px Arial,sans-serif;color:#6b4a00;background:#fff8e6;border:1px solid #f1d28d;'
        f'border-radius:6px;padding:14px 16px;margin:16px">{escape(poruka)}</div>')


def _forma(request, naslov, forma, *, dokument=None, dugme="Sačuvaj", opis="", multipart=False):
    return render(request, "dokumentacija_sm/forma.html", _kontekst(
        request, title=naslov, naslov=naslov, forma=forma, dokument=dokument, dugme=dugme, opis=opis,
        multipart=multipart))


@login_required
@role_permission_required()
def dokument_novi(request):
    forma = DokumentForm(request.POST or None)
    if request.method == "POST" and forma.is_valid():
        dokument = forma.save(commit=False)
        dokument.kreirao = dokument.izmenio = request.user
        dokument.save()
        messages.success(request, f"Dokument {dokument} je upisan. Dodajte prvo izdanje.")
        return redirect("dokumentacija_sm:izdanje_novo", pk=dokument.pk)
    return _forma(request, "Novi dokument", forma, dugme="Upiši dokument")


@login_required
@role_permission_required()
def dokument_izmena(request, pk):
    dokument = get_object_or_404(Dokument, pk=pk)
    forma = DokumentForm(request.POST or None, instance=dokument)
    if request.method == "POST" and forma.is_valid():
        dokument = forma.save(commit=False)
        dokument.izmenio = request.user
        dokument.save()
        messages.success(request, "Podaci o dokumentu su sačuvani.")
        return redirect("dokumentacija_sm:dokument", pk=dokument.pk)
    return _forma(request, f"Izmena podataka — {dokument}", forma, dokument=dokument,
                  opis="Menjaju se samo podaci o dokumentu. Objavljeno izdanje se ne menja.")


@login_required
@role_permission_required()
def izdanje_novo(request, pk):
    dokument = get_object_or_404(Dokument, pk=pk)
    forma = IzdanjeForm(request.POST or None, request.FILES or None, dokument=dokument)
    if request.method == "POST" and forma.is_valid():
        f = forma.cleaned_data
        izdanje = Izdanje(dokument=dokument, oznaka=f["oznaka"], opis_izmene=f["opis_izmene"], postavio=request.user)
        services.sacuvaj_fajl(izdanje, "pdf", f["pdf"])
        if f.get("izvorni"):
            services.sacuvaj_fajl(izdanje, "izvorni_fajl", f["izvorni"])
        izdanje.save()
        isti = services.isti_pdf_postoji(izdanje)
        if isti:
            messages.warning(request, f"Isti PDF već postoji u izdanju {isti.oznaka}. Proverite da li je izabran pravi fajl.")
        messages.success(request, f"Nacrt izdanja {izdanje.oznaka} je postavljen. Zaposleni ga ne vide dok se ne objavi.")
        return redirect("dokumentacija_sm:dokument", pk=dokument.pk)
    return _forma(request, f"Novo izdanje — {dokument}", forma, dokument=dokument, dugme="Postavi nacrt",
                  multipart=True,
                  opis="Izdanje se postavlja kao nacrt. Važeće postaje tek kada se objavi; tada se dosadašnje "
                       "važeće izdanje samo povlači.")


@login_required
@role_permission_required()
@require_POST
def izdanje_objavi(request, pk):
    izdanje = get_object_or_404(Izdanje, pk=pk)
    forma = ObjavaForm(request.POST)
    if not forma.is_valid():
        messages.error(request, "Upišite datum odobrenja.")
    else:
        try:
            services.objavi(izdanje, datum_odobrenja=forma.cleaned_data["datum_odobrenja"],
                            odobrio=forma.cleaned_data["odobrio"], korisnik=request.user, request=request)
            messages.success(request, f"Izdanje {izdanje.oznaka} je objavljeno i važeće je za sve zaposlene.")
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))
    return redirect("dokumentacija_sm:dokument", pk=izdanje.dokument_id)


@login_required
@role_permission_required()
@require_POST
def izdanje_brisanje(request, pk):
    izdanje = get_object_or_404(Izdanje, pk=pk)
    try:
        services.obrisi_nacrt(izdanje, korisnik=request.user, request=request)
        messages.success(request, f"Nacrt {izdanje.oznaka} je obrisan.")
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
    return redirect("dokumentacija_sm:dokument", pk=izdanje.dokument_id)


@login_required
@role_permission_required()
def povuci(request, pk):
    dokument = get_object_or_404(Dokument, pk=pk)
    forma = PovlacenjeForm(request.POST or None)
    if request.method == "POST" and forma.is_valid():
        try:
            services.povuci(dokument, razlog=forma.cleaned_data["razlog"], datum=forma.cleaned_data["datum"],
                            korisnik=request.user, request=request)
            messages.success(request, f"Dokument {dokument} je povučen.")
            return redirect("dokumentacija_sm:dokument", pk=dokument.pk)
        except ValidationError as e:
            forma.add_error(None, " ".join(e.messages))
    return _forma(request, f"Povlačenje — {dokument}", forma, dokument=dokument, dugme="Povuci dokument",
                  opis="Dokument i njegovo važeće izdanje dobijaju status „povučen”. Ništa se ne briše; "
                       "zaposleni ga više ne vide.")


@login_required
@role_permission_required()
def izvoz(request):
    """`?lista=vazeci` — Lista važećih dokumenata (IZ 004); `?lista=izdanja` — Evidencija izdanja (IZ 006).
    `?format=stampa` daje A4 stranu za štampu (i čuvanje kao PDF iz pregledača), inače Excel."""
    lista = request.GET.get("lista", "vazeci")
    if lista == "izdanja":
        naslov, (zaglavlje, redovi) = "Evidencija izdanja dokumenata (IZ 006)", services.evidencija_izdanja_redovi()
        ime = "evidencija-izdanja"
    else:
        naslov, (zaglavlje, redovi) = "Lista važećih dokumenata (IZ 004)", services.lista_vazecih_redovi()
        ime = "lista-vazecih-dokumenata"
    danas = timezone.localdate()
    podnaslov = f"Dokumentacija SM, stanje {danas:%d.%m.%Y.}"
    if request.GET.get("format") == "stampa":
        return render(request, "dokumentacija_sm/izvoz_stampa.html",
                      {"naslov": naslov, "podnaslov": podnaslov, "zaglavlje": zaglavlje, "redovi": redovi,
                       "vreme": timezone.localtime()})
    return tabela_xlsx_response(f"{ime}-{danas:%Y-%m-%d}.xlsx", "Dokumentacija SM", zaglavlje, redovi,
                                naslov=naslov, podnaslov=podnaslov)
