"""Kadrovi → Popuni za drugog radnu listu (od 02.12.2026.).

Uloga **Popunjavanje radnih lista** (`popunjavanje-radnih-lista`) sa dodelom na centar, jedinicu ili celu firmu
(Organizacija → Dodele uloga). Korisnik vidi spisak aktivnih zaposlenih iz obuhvata te dodele, otvara radnu listu i
popunjava je, predaje i štampa kao sam zaposleni. Odobravanje, vraćanje u pripremu i CSV ostaju ulozi Radne liste.
Obuhvat je samo iz dodela sa ovom dozvolom (`hr.access.zaposleni_za_popunjavanje`) i ne širi obuhvat Kadrova.
"""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.generic import TemplateView

from core.mixins import RolePermissionRequiredMixin

from .access import zaposleni_za_popunjavanje
from .models import WorkTimeSheet
from .radne_liste_views import MESECI, STATUSI, _sati
from .services import radna_lista as pravila
from .views import MyWorkTimeSheetView


def _period(g):
    danas = timezone.localdate()
    try:
        godina, mesec = int(g.get("year") or danas.year), int(g.get("month") or danas.month)
    except ValueError:
        godina, mesec = danas.year, danas.month
    if not (2000 <= godina <= 2100 and 1 <= mesec <= 12):
        godina, mesec = danas.year, danas.month
    return godina, mesec


class PopuniZaDrugogView(RolePermissionRequiredMixin, LoginRequiredMixin, TemplateView):
    """Spisak zaposlenih kojima korisnik sme da popuni radnu listu, sa statusom liste za izabrani mesec."""

    template_name = "hr/popuni_za_drugog.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        g, user = self.request.GET, self.request.user
        godina, mesec = _period(g)
        zaposleni = (zaposleni_za_popunjavanje(user).filter(is_active=True)
                     .exclude(pk=user.employee_id).order_by("last_name", "first_name"))
        q = (g.get("q") or "").strip()
        for rec in q.split():
            uslov = (Q(first_name__icontains=rec) | Q(last_name__icontains=rec) | Q(display_first_name_override__icontains=rec)
                     | Q(display_last_name_override__icontains=rec))
            if rec.isdigit():
                uslov |= Q(employee_code=int(rec))
            zaposleni = zaposleni.filter(uslov)
        zaposleni = list(zaposleni)
        liste = {s.employee_id: s for s in WorkTimeSheet.objects.filter(
            employee__in=zaposleni, year=godina, month=mesec).prefetch_related("lines__work_category")}
        redovi = []
        for z in zaposleni:
            lista = liste.get(z.pk)
            st = lista.status if lista else "nema"
            red = {"zaposleni": z, "lista": lista, "status": st, "status_naziv": STATUSI[st],
                   "fond": pravila.fond_sati(godina, mesec, z.date_of_joining)}
            if lista:
                red["sati"], red["dodatno"] = _sati(lista)
            redovi.append(red)
        danas = timezone.localdate()
        ctx.update(
            title="Popuni za drugog radnu listu", sidebar_template="sidebar_kadrovi.html", current_app="kadrovi",
            godina=godina, mesec=mesec, mesec_naziv=MESECI[mesec - 1], q=q, redovi=redovi,
            meseci=list(enumerate(MESECI, start=1)), godine=range(danas.year - 2, danas.year + 2),
        )
        return ctx


class PopuniZaDrugogListaView(RolePermissionRequiredMixin, MyWorkTimeSheetView):
    """Radna lista zaposlenog iz obuhvata popunjavanja — isti ekran i pravila kao sopstvena radna lista."""

    def get_employee(self):
        return get_object_or_404(zaposleni_za_popunjavanje(self.request.user), pk=self.kwargs["employee_pk"])

    def get_sheet_url(self):
        return reverse("hr:popuni_za_drugog_lista", kwargs={"employee_pk": self.kwargs["employee_pk"]})

    def build_context(self, **kwargs):
        context = super().build_context(**kwargs)
        context["spisak_popunjavanja_url"] = (
            f"{reverse('hr:popuni_za_drugog')}?month={context['month']}&year={context['year']}")
        return context
