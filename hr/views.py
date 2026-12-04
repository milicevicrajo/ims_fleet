import calendar
import json
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from core.mixins import RolePermissionRequiredMixin, role_permission_required, user_has_role_permission
from hr.access import visible_employees, zaposleni_za_popunjavanje

from .forms import (
    EmployeeCVItemForm,
    EmployeeForm,
    EmployeeNameCorrectionForm,
    WORK_TIME_SHEET_DAY_FIELDS,
    WORK_TIME_SHEET_LINE_COUNT,
    WorkTimeSheetForm,
    WorkTimeSheetLineFormSet,
)
from .services import obracun_csv
from .models import Employee, EmployeeCVItem, WorkTimeSheet, WorkTimeSheetLine, WorkTimeElement, AnnualLeaveAllowance, AnnualLeaveDecision, KomentarProlaza, RadnaListaPrilog, WorkTimeCategory
from .querysets import employee_list_queryset
from .services import moj_profil
from .services.attendance import (
    DEFAULT_CLOCK_BUTTON_DEFINITIONS,
    DEFAULT_ENTRY_BUTTONS,
    DEFAULT_EXIT_BUTTONS,
    DEFAULT_OFFICIAL_EXIT_BUTTONS,
    _event_datetime,
    calculate_daily_hours_from_clock_events,
    get_clock_events,
    month_period,
)
from .services.sick_leave import sick_leaves_by_day
from .services.praznici import neradni_praznici
from .services.work_time_prefill import podrazumevana_sifra, predlog as predlog_radne_liste
from .services import radna_lista as pravila_radne_liste
from .sync import sync_employees_from_hr_view


def _travel_orders_by_day(employee, year, month):
    from fleet.models import PutniNalog

    month_start = date(year, month, 1)
    days_in_month = calendar.monthrange(year, month)[1]
    month_end = date(year, month, days_in_month)
    orders_by_day = {}
    orders = (
        PutniNalog.objects.filter(
            employee=employee,
            storniran=False,
            travel_date__lte=month_end,
        )
        .select_related("job_code")
        .order_by("travel_date", "order_number")
    )

    for order in orders:
        order_days = max(order.number_of_days or 1, 1)
        order_start = order.travel_date
        order_end = order_start + timedelta(days=order_days - 1)
        if order_end < month_start:
            continue

        current_date = max(order_start, month_start)
        end_date = min(order_end, month_end)
        while current_date <= end_date:
            orders_by_day.setdefault(current_date, []).append(order)
            current_date += timedelta(days=1)

    return orders_by_day


def _collect_user_activities(user):
    if not user:
        return []

    from nabavka.models import (
        ProcurementCase,
        ProcurementContractLink,
        ProcurementInvoiceContractLink,
        ProcurementInvoiceLink,
        ProcurementItemInvoiceLink,
        ProcurementStatusLog,
        PurchaseOrder,
    )
    from naplata.models import AvansKlijent
    from pravna.models import DisciplinskiPostupak, Postupak, PromenaPostupka, TokPostupka
    from ugovori.models import BusinessRequest, Offer, Partner

    activities = []

    def append_items(queryset, category, description=None):
        for item in queryset:
            activities.append(
                {
                    "created_at": item.created_at,
                    "category": category,
                    "reference": str(item),
                    "description": description(item) if description else "",
                }
            )

    append_items(
        ProcurementCase.objects.filter(created_by=user),
        "Zahtev za nabavku i uslugu",
        lambda item: item.get_status_display(),
    )
    append_items(
        PurchaseOrder.objects.filter(created_by=user),
        "Narudzbenica",
        lambda item: item.get_status_display(),
    )
    append_items(
        ProcurementStatusLog.objects.filter(created_by=user).select_related("procurement_case"),
        "Promena statusa zahteva",
        lambda item: f"{item.get_old_status_display() or '-'} -> {item.get_new_status_display()}",
    )
    append_items(
        ProcurementInvoiceLink.objects.filter(created_by=user).select_related("procurement_case"),
        "Povezivanje fakture",
    )
    append_items(
        ProcurementItemInvoiceLink.objects.filter(created_by=user).select_related("invoice", "procurement_item"),
        "Povezivanje stavke fakture",
    )
    append_items(
        ProcurementContractLink.objects.filter(created_by=user).select_related("contract", "procurement_case"),
        "Povezivanje ugovora",
    )
    append_items(
        ProcurementInvoiceContractLink.objects.filter(created_by=user).select_related("invoice", "contract"),
        "Povezivanje fakture i ugovora",
    )
    append_items(Partner.objects.filter(created_by=user), "Partner")
    append_items(
        BusinessRequest.objects.filter(created_by=user),
        "Poslovni zahtev",
        lambda item: item.get_status_display(),
    )
    append_items(
        Offer.objects.filter(created_by=user),
        "Ponuda",
        lambda item: item.get_status_display(),
    )
    append_items(AvansKlijent.objects.filter(created_by=user), "Avans klijent")
    append_items(
        Postupak.objects.filter(created_by=user),
        "Pravni postupak",
        lambda item: item.get_tip_display(),
    )
    append_items(
        PromenaPostupka.objects.filter(created_by=user).select_related("postupak"),
        "Promena pravnog postupka",
    )
    append_items(
        DisciplinskiPostupak.objects.filter(created_by=user).select_related("zaposleni"),
        "Disciplinski postupak",
    )
    append_items(
        TokPostupka.objects.filter(created_by=user).select_related("postupak"),
        "Tok disciplinskog postupka",
    )

    return sorted(activities, key=lambda item: item["created_at"], reverse=True)


def _employee_detail_context(employee, *, is_self_profile=False, user=None):
    from fleet.models import Incident, PutniNalog, VehicleTravelOrder
    from ugovori.models import Contract

    from .models import EmployeeCVItem, Resenje, SickLeave, UgovorZaposlenog, WorkTimeSheet, Zahtev
    from .services.osobe import _redosled

    # Sve kartice obuhvataju sva zaposlenja osobe (JMBG): ponovni prijem i rad van radnog odnosa
    # imaju svoje brojeve radnika, a pregled je za čoveka (od 06.10.2026.).
    zaposlenja = sorted(employee.osoba.zaposlenja.all(), key=_redosled) if employee.osoba_id else [employee]
    ids = [z.pk for z in zaposlenja]

    travel_orders = (
        PutniNalog.objects.filter(employee__in=ids)
        .select_related("vehicle", "job_code", "employee")
        .order_by("-order_date", "-id")
    )
    vehicle_travel_orders = (
        VehicleTravelOrder.objects.filter(employee__in=ids)
        .select_related("vehicle", "employee")
        .order_by("-created_at", "-id")
    )
    incidents = (
        Incident.objects.filter(employee__in=ids)
        .select_related("vehicle", "employee")
        .order_by("-date", "-id")
    )
    work_time_sheets = list(
        WorkTimeSheet.objects.filter(employee__in=ids).select_related("meal_organizational_unit", "employee")
        .prefetch_related("lines")
        .order_by("-year", "-month")
    )
    month_labels = MyWorkTimeSheetView.MONTH_LABELS if "MyWorkTimeSheetView" in globals() else []
    for sheet in work_time_sheets:
        sheet.month_label = month_labels[sheet.month - 1] if month_labels and 1 <= sheet.month <= 12 else sheet.month
    cv_items = EmployeeCVItem.objects.filter(employee__in=ids)
    linked_user = getattr(employee, "user_account", None)

    contracts = (
        Contract.objects.filter(parties__partner__external_sif_par__in=[z.employee_code for z in zaposlenja])
        .select_related("contract_type")
        .prefetch_related("parties__partner")
        .distinct()
        .order_by("-contract_date", "-id")
    )

    # Ugovori o radu i van radnog odnosa iz kadrovske baze (Kadrovi → Ugovori), vezani za zaposlenog.
    ugovori_zaposlenog = (UgovorZaposlenog.objects.filter(employee__in=ids)
                          .select_related("glavni_ugovor", "employee").prefetch_related("dodatna_radna_mesta")
                          .order_by("-datum_od", "-redni_broj"))

    resenja = Resenje.objects.filter(zaposleni__in=ids).select_related("vrsta", "zaposleni").order_by("-datum_resenja", "-pk")
    zahtevi = (Zahtev.objects.filter(zaposleni__in=ids).select_related("vrsta", "podnosilac", "zaposleni")
               .prefetch_related("resenja").order_by("-datum_zahteva", "-redni_broj"))

    # Bolovanja su zdravstveni podaci: samo uz pravo na spisak bolovanja, nikad na sopstvenom profilu.
    can_view_sick_leave = bool(user) and not is_self_profile and user_has_role_permission(user, "hr:sick_leave_list")
    bolovanja = SickLeave.objects.none()
    if can_view_sick_leave:
        jmbg_osobe = employee.osoba.jmbg if employee.osoba_id else ""
        bolovanja = SickLeave.objects.filter(Q(employee__in=ids) | (Q(personal_number=jmbg_osobe) if jmbg_osobe else Q(pk__in=[])))

    korisnici = {z.user_account for z in zaposlenja if getattr(z, "user_account", None)}
    activities = sorted((a for korisnik in korisnici for a in _collect_user_activities(korisnik)),
                        key=lambda item: item["created_at"], reverse=True)
    return {
        "zaposlenja": zaposlenja,
        "vise_zaposlenja": len(zaposlenja) > 1,
        "bolovanja": bolovanja,
        "bolovanja_count": bolovanja.count(),
        "can_view_sick_leave": can_view_sick_leave,
        "resenja": resenja,
        "resenja_count": resenja.count(),
        "zahtevi": zahtevi,
        "zahtevi_count": zahtevi.count(),
        "employee": employee,
        "title": str(employee),
        "is_self_profile": is_self_profile,
        "linked_user": linked_user,
        "cv_items": cv_items,
        "cv_items_count": cv_items.count(),
        "travel_orders": travel_orders,
        "travel_orders_count": travel_orders.count(),
        "vehicle_travel_orders": vehicle_travel_orders,
        "vehicle_travel_orders_count": vehicle_travel_orders.count(),
        "work_time_sheets": work_time_sheets,
        "work_time_sheets_count": len(work_time_sheets),
        "annual_allowances": AnnualLeaveAllowance.objects.filter(employee__in=ids),
        "annual_decisions": AnnualLeaveDecision.objects.filter(employee__in=ids),
        "incidents": incidents,
        "incidents_count": incidents.count(),
        "contracts": contracts,
        "contracts_count": contracts.count(),
        "ugovori_zaposlenog": ugovori_zaposlenog,
        "ugovori_zaposlenog_count": ugovori_zaposlenog.count(),
        "can_view_ugovor": bool(user) and not is_self_profile and user_has_role_permission(user, "hr:ugovor_detail"),
        "can_open_ugovor_dokument": bool(user) and not is_self_profile and user_has_role_permission(user, "hr:ugovor_dokument"),
        "activities": activities,
        "activities_count": len(activities),
    }


class EmployeeListView(RolePermissionRequiredMixin, LoginRequiredMixin, ListView):
    model = Employee
    template_name = "hr/employee_list.html"
    context_object_name = "employees"

    def get(self, request, *args, **kwargs):
        # Štampa (A4, „Sačuvaj kao PDF”) i Excel idu na istu rutu, pa važe ista dozvola i obuhvat.
        izvoz = request.GET.get("izvoz")
        if izvoz not in ("stampa", "xlsx"):
            return super().get(request, *args, **kwargs)
        from .models import RecipientType
        from .services import spisak_zaposlenih

        employees = list(self.get_queryset())
        recipient = request.GET.get("recipient", "").strip()
        filteri = spisak_zaposlenih.opis_filtera(
            self._status(), request.GET.get("oj", "").strip(),
            RecipientType.objects.filter(code=recipient).first() if recipient else None, request.GET.get("q", "").strip())
        if izvoz == "xlsx":
            return spisak_zaposlenih.excel(employees, filteri)
        return render(request, "hr/employee_list_print.html", {
            "redovi": spisak_zaposlenih.redovi(employees), "filteri": filteri, "institut": spisak_zaposlenih.INSTITUT,
            "adresa": spisak_zaposlenih.ADRESA, "izradjeno": timezone.localtime(),
        })

    def _status(self):
        return self.request.GET.get("status", "inactive" if self.request.GET.get("inactive") == "1" else "active")

    def get_queryset(self):
        status = self._status()
        qs = visible_employees(self.request.user).order_by("last_name", "first_name")
        if status != "all":
            qs = qs.filter(is_active=status != "inactive")
        if status == "inactive":  # neaktivna je osoba bez ijednog aktivnog zaposlenja
            qs = qs.exclude(osoba__zaposlenja__is_active=True)
        oj = self.request.GET.get("oj", "").strip()
        if oj:
            match = Q(org_unit_code=oj)
            if oj.isdigit():
                match |= (Q(org_unit_code__isnull=True) | Q(org_unit_code="")) & Q(department_code=int(oj))
            qs = qs.filter(match)
        recipient = self.request.GET.get("recipient", "").strip()
        if recipient:
            qs = qs.filter(recipient_code=recipient)
        for term in self.request.GET.get("q", "").split():
            match = Q(first_name__icontains=term) | Q(last_name__icontains=term) | Q(display_first_name_override__icontains=term) | Q(display_last_name_override__icontains=term)
            if term.isdigit():
                match |= Q(employee_code=int(term))
            qs = qs.filter(match)
        # Jedan red po osobi (JMBG): ista osoba sa više brojeva radnika se ne ponavlja.
        from .services.osobe import jedan_po_osobi
        return jedan_po_osobi(qs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Lista zaposlenih"
        context["status"] = self._status()
        upit = self.request.GET.copy()
        upit.pop("izvoz", None)
        context["izvoz_upit"] = upit.urlencode()
        context["show_inactive"] = context["status"] == "inactive"
        context["query"] = self.request.GET.get("q", "")
        context["selected_oj"] = self.request.GET.get("oj", "")
        context["selected_recipient"] = self.request.GET.get("recipient", "")
        context["oj_options"] = sorted({str(code or department) for code, department in visible_employees(self.request.user).values_list("org_unit_code", "department_code")})
        from .models import RecipientType
        context["recipient_options"] = RecipientType.objects.all()
        context["can_view_employee"] = user_has_role_permission(self.request.user, "employee_detail")
        context["can_sync_employees"] = user_has_role_permission(
            self.request.user,
            "employee_sync",
        )
        return context


@login_required
@require_POST
@role_permission_required("employee_sync")
def employee_sync_view(request):
    try:
        result = sync_employees_from_hr_view()
    except Exception as exc:
        messages.error(request, f"Sinhronizacija zaposlenih nije uspela: {exc}")
    else:
        messages.success(
            request,
            "Sinhronizacija zaposlenih zavrsena. "
            f"Ukupno: {result['total']}, "
            f"Kreirano: {result['created']}, "
            f"Azurirano: {result['updated']}, "
            f"Azurirano neaktivnih: {result['updated_inactive']}, "
            f"Preskoceno neaktivnih: {result['skipped_inactive']}.",
        )
    return redirect("employee_list")


class EmployeeCreateView(RolePermissionRequiredMixin, LoginRequiredMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "hr/employee_form.html"
    success_url = reverse_lazy("employee_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Novi zaposleni"
        context["submit_button_label"] = "Dodaj zaposlenog"
        context["cancel_url"] = reverse("employee_list")
        return context


class EmployeeUpdateView(RolePermissionRequiredMixin, LoginRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "hr/employee_form.html"
    success_url = reverse_lazy("employee_list")

    def get_queryset(self):
        return visible_employees(self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Izmena podataka zaposlenog"
        context["submit_button_label"] = "Sačuvaj izmene"
        context["cancel_url"] = reverse("employee_detail", args=[self.object.pk])
        return context


class EmployeeDetailView(RolePermissionRequiredMixin, LoginRequiredMixin, DetailView):
    model = Employee
    template_name = "hr/employee_detail.html"
    context_object_name = "employee"

    def get_queryset(self):
        return visible_employees(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_employee_detail_context(self.object, user=self.request.user))
        context['can_manage_work_time'] = user_has_role_permission(self.request.user, 'hr:employee_work_time_sheet')
        return context


class MyEmployeeProfileView(LoginRequiredMixin, TemplateView):
    template_name = "hr/employee_detail.html"

    def get_template_names(self):
        if not self.request.user.employee_id:
            return ["hr/my_profile_unlinked.html"]
        return super().get_template_names()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.employee_id:
            employee = self.request.user.employee
            context.update(_employee_detail_context(employee, is_self_profile=True, user=self.request.user))
            # Kartica „Pregled”: brze akcije i podaci o sebi (hr/services/moj_profil.py).
            context["moj"] = moj_profil.pregled(employee, context, timezone.localdate())
            context["moze_zahtev"] = user_has_role_permission(self.request.user, "hr:zahtev_create")
            context["title"] = "Moj profil"
        return context


class MyEmployeeNameCorrectionView(LoginRequiredMixin, UpdateView):
    model = Employee
    form_class = EmployeeNameCorrectionForm
    template_name = "hr/name_correction_form.html"

    def get_object(self, queryset=None):
        if not self.request.user.employee_id:
            raise PermissionDenied("Korisnicki nalog nije povezan sa zaposlenim.")
        return self.request.user.employee

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title="Ispravka imena i prezimena", submit_button_label="Sačuvaj korekciju",
                       cancel_url=reverse("my_employee_profile"))
        return context

    def get_success_url(self):
        return reverse("my_employee_profile")


class OwnEmployeeCVMixin(LoginRequiredMixin):
    def get_employee(self):
        if not self.request.user.employee_id:
            raise PermissionDenied("Korisnicki nalog nije povezan sa zaposlenim.")
        return self.request.user.employee

    def get_queryset(self):
        return EmployeeCVItem.objects.filter(employee=self.get_employee())

    def get_success_url(self):
        return f"{reverse('my_employee_profile')}#cv"


class EmployeeCVItemCreateView(OwnEmployeeCVMixin, CreateView):
    model = EmployeeCVItem
    form_class = EmployeeCVItemForm
    template_name = "hr/cv_item_form.html"

    def form_valid(self, form):
        form.instance.employee = self.get_employee()
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title="Nova CV stavka", submit_button_label="Sačuvaj stavku",
                       cancel_url=f"{reverse('my_employee_profile')}#cv")
        return context


class EmployeeCVItemUpdateView(OwnEmployeeCVMixin, UpdateView):
    model = EmployeeCVItem
    form_class = EmployeeCVItemForm
    template_name = "hr/cv_item_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(title="Izmena CV stavke", submit_button_label="Sačuvaj stavku",
                       cancel_url=f"{reverse('my_employee_profile')}#cv")
        return context


class EmployeeCVItemDeleteView(OwnEmployeeCVMixin, DeleteView):
    model = EmployeeCVItem
    template_name = "hr/cv_item_confirm_delete.html"


DANI_U_NEDELJI = ("pon", "uto", "sre", "čet", "pet", "sub", "ned")


def _naziv_prolaza(button):
    """Kratak naziv prolaza za štampu: ulaz, izlaz, službeni izlaz ili naziv tastera."""
    taster = str(button if button is not None else "").strip()
    if taster in DEFAULT_ENTRY_BUTTONS:
        return "ulaz"
    if taster in DEFAULT_EXIT_BUTTONS:
        return "izlaz"
    if taster in DEFAULT_OFFICIAL_EXIT_BUTTONS:
        return "službeni izlaz"
    return DEFAULT_CLOCK_BUTTON_DEFINITIONS.get(taster, f"taster {taster}").lower()


def evidencija_prolaza(employee, year, month, days_in_month):
    """Evidencija prolaza za mesec: isti podaci za ekran radne liste, štampu priloga i predlog."""
    attendance_error = None
    try:
        date_from, date_to, _last_day = month_period(year, month)
        clock_events = get_clock_events(
            date_from=date_from,
            date_to=date_to,
            employee_code=employee.employee_code,
        )
        daily_hours, issues = calculate_daily_hours_from_clock_events(clock_events)
    except DatabaseError:
        attendance_error = "Izvor prolazaka trenutno nije dostupan. Bolovanja i putni nalozi prikazani su iz aplikacije."
        clock_events, daily_hours, issues = [], [], []

    daily_by_date = {item.date: item for item in daily_hours}
    passes_by_date = {}
    for event in clock_events:
        event_dt = _event_datetime(event.event_time)
        if event_dt:
            passes_by_date.setdefault(event_dt.date(), []).append(
                {"time": event_dt.strftime("%H:%M"), "label": _naziv_prolaza(event.button)}
            )
    travel_orders_by_day = _travel_orders_by_day(employee, year, month)
    leaves_by_day = sick_leaves_by_day(employee, year, month)
    holidays = neradni_praznici(year)
    notes_by_date = {}
    for issue in issues:
        notes_by_date.setdefault(issue.date, []).append(issue)
    komentari = {k.datum: k for k in KomentarProlaza.objects.filter(
        employee=employee, datum__year=year, datum__month=month).select_related("updated_by")}

    rows = []
    total_minutes = 0
    for day in range(1, days_in_month + 1):
        work_date = date(year, month, day)
        item = daily_by_date.get(work_date)
        day_notes = notes_by_date.get(work_date, [])
        day_problems = [note for note in day_notes if note.is_problem]
        total_minutes += item.total_minutes if item else 0

        if day_problems:
            status = "Problem"
            status_class = "problem"
        elif item and item.pair_count:
            status = "OK"
            status_class = "ok"
        else:
            status = "Nema prolaza"
            status_class = "empty"

        issue_messages = []
        for issue in day_notes:
            issue_time = issue.event_time.strftime("%H:%M") if hasattr(issue.event_time, "strftime") else issue.event_time
            issue_messages.append(f"{issue_time} - {issue.message}")
        travel_orders = [
            {
                "order_number": order.order_number,
                "location": order.travel_location,
            }
            for order in travel_orders_by_day.get(work_date, [])
        ]
        sick_leaves = leaves_by_day.get(work_date, [])
        if sick_leaves and not day_problems and not (item and item.pair_count):
            status, status_class = "Bolovanje", "leave"
        elif attendance_error:
            status, status_class = "Nije učitano", "empty"

        rows.append(
            {
                "day": day,
                "date": work_date,
                "weekday": work_date.strftime("%a"),
                "weekday_label": DANI_U_NEDELJI[work_date.weekday()],
                "passes": passes_by_date.get(work_date, []),
                "is_weekend": calendar.weekday(year, month, day) >= 5,
                "hours_label": "—" if attendance_error else (f"{item.hours}:{item.minutes:02d}" if item else "0:00"),
                "decimal_label": "—" if attendance_error else (f"{item.total_hours:.2f}" if item else "0.00"),
                "pair_count": item.pair_count if item else 0,
                "issue_count": len(day_problems),
                "status": status,
                "status_class": status_class,
                "issue_messages": issue_messages,
                "travel_orders": travel_orders,
                "sick_leaves": sick_leaves,
                "holiday": holidays.get(work_date, ""),
                "komentar": komentari.get(work_date),
                # Komentar se nudi kada prolaz nije u redu ili ga nema na radni dan (ne za vikend i praznik).
                "moze_komentar": status_class == "problem" or (
                    status_class == "empty" and calendar.weekday(year, month, day) < 5 and work_date not in holidays),
            }
        )

    return {
        "clock_attendance_error": attendance_error,
        "clock_attendance_rows": rows,
        "clock_attendance_summary": {
            "event_count": len(clock_events),
            "day_count": len([item for item in daily_hours if item.pair_count or item.issue_count]),
            "total_label": "—" if attendance_error else f"{total_minutes // 60}:{total_minutes % 60:02d}",
            "issue_count": len([issue for issue in issues if issue.is_problem]),
            "komentara": len(komentari),
        },
        # Isti podaci služe i za predlog popunjavanja, da se izvor prolazaka ne čita dvaput.
        "_prefill_sources": {
            "prolazi_po_danu": daily_by_date,
            "putni_nalozi_po_danu": travel_orders_by_day,
            "bolovanja_po_danu": leaves_by_day,
            "prolazi_ucitani": attendance_error is None,
        },
    }


NAZIVI_POLJA_RADNE_LISTE = {
    "status": "Status",
    "meal_days": "Topli obrok (dana)",
    "meal_organizational_unit": "Topli obrok — šifra",
    "field_allowance_days": "Terenski dodatak (dana)",
    "organizational_unit": "šifra posla",
    "work_category": "vrsta rada / odsustva",
    "work_conditions": "uslovi rada",
}


def greske_cuvanja_radne_liste(header_form, line_formset):
    """Šta je sprečilo čuvanje ili predaju — prikazuje se u prozoru sa obaveštenjem (od 02.11.2026.)."""
    greske = [str(poruka) for poruka in line_formset.non_form_errors()]
    for polje, poruke in header_form.errors.items():
        naziv = NAZIVI_POLJA_RADNE_LISTE.get(polje)
        greske += [f"{naziv}: {poruka}" if naziv else str(poruka) for poruka in poruke]
    for i, forma in enumerate(line_formset.forms, start=1):
        broj = forma.instance.line_number or i
        for polje, poruke in forma.errors.items():
            naziv = (f"dan {polje[4:]}" if polje.startswith("day_") else NAZIVI_POLJA_RADNE_LISTE.get(polje))
            greske += [f"Red {broj}" + (f", {naziv}" if naziv else "") + f": {poruka}" for poruka in poruke]
    return greske


class MyWorkTimeSheetView(LoginRequiredMixin, TemplateView):
    template_name = "hr/work_time_sheet.html"
    MONTH_LABELS = [
        "Januar",
        "Februar",
        "Mart",
        "April",
        "Maj",
        "Jun",
        "Jul",
        "Avgust",
        "Septembar",
        "Oktobar",
        "Novembar",
        "Decembar",
    ]

    def get_employee(self):
        employee_pk = self.kwargs.get("employee_pk")
        if employee_pk is not None:
            if not user_has_role_permission(self.request.user, 'hr:employee_work_time_sheet'):
                raise PermissionDenied("Nemate dozvolu za radne liste drugih zaposlenih.")
            return get_object_or_404(visible_employees(self.request.user), pk=employee_pk)
        if not self.request.user.employee_id:
            raise PermissionDenied("Korisnicki nalog nije povezan sa zaposlenim.")
        return self.request.user.employee

    def get_sheet_url(self):
        employee_pk = self.kwargs.get("employee_pk")
        if employee_pk is not None:
            return reverse("hr:employee_work_time_sheet", kwargs={"employee_pk": employee_pk})
        return reverse("hr:work_time_sheet")

    def get_period(self):
        today = timezone.localdate()
        source = self.request.POST if self.request.method == "POST" else self.request.GET
        try:
            month = int(source.get("month") or today.month)
            year = int(source.get("year") or today.year)
        except (TypeError, ValueError):
            month = today.month
            year = today.year

        if month < 1 or month > 12:
            month = today.month
        if year < 2000 or year > 2100:
            year = today.year
        return year, month

    def get_sheet(self, employee, year, month):
        sheet, created = WorkTimeSheet.objects.get_or_create(
            employee=employee,
            year=year,
            month=month,
            defaults={"created_by": self.request.user, "updated_by": self.request.user},
        )
        existing_line_numbers = set(sheet.lines.values_list("line_number", flat=True))
        missing_lines = [
            WorkTimeSheetLine(sheet=sheet, line_number=line_number)
            for line_number in range(1, WORK_TIME_SHEET_LINE_COUNT + 1)
            if line_number not in existing_line_numbers
        ]
        if missing_lines:
            WorkTimeSheetLine.objects.bulk_create(missing_lines)
        return sheet

    def build_clock_attendance_context(self, employee, year, month, days_in_month):
        return evidencija_prolaza(employee, year, month, days_in_month)

    def build_context(self, *, header_form=None, line_formset=None):
        employee = self.get_employee()
        year, month = self.get_period()
        sheet = self.get_sheet(employee, year, month)
        days_in_month = calendar.monthrange(year, month)[1]
        attendance_context = self.build_clock_attendance_context(employee, year, month, days_in_month)
        topli_obrok_predlog = (None if attendance_context["clock_attendance_error"]
                               else pravila_radne_liste.dani_sa_kucanjem(attendance_context["clock_attendance_rows"]))
        if header_form is None:
            initial = {}
            if sheet.meal_days is None and topli_obrok_predlog is not None and sheet.status == WorkTimeSheet.Status.DRAFT:
                # Topli obrok je obavezan; predlog je broj radnih dana sa kucanjem, zaposleni ga može promeniti.
                initial["meal_days"] = topli_obrok_predlog
                if topli_obrok_predlog and not sheet.meal_organizational_unit_id:
                    sifra = podrazumevana_sifra(employee)
                    if sifra:
                        initial["meal_organizational_unit"] = sifra.pk
            header_form = WorkTimeSheetForm(instance=sheet, initial=initial)
        if line_formset is None:
            line_formset = WorkTimeSheetLineFormSet(
                instance=sheet,
                queryset=sheet.lines.order_by("line_number"),
                form_kwargs={"employee": employee},
            )
        prefill = predlog_radne_liste(employee, year, month, days_in_month, **attendance_context.pop("_prefill_sources"))
        filled_line = Q(organizational_unit__isnull=False) | Q(work_category__isnull=False)
        for field in WORK_TIME_SHEET_DAY_FIELDS:
            filled_line |= Q(**{f"{field}__isnull": False})
        sheet_is_empty = (
            not sheet.meal_days and not sheet.field_allowance_days and not sheet.meal_organizational_unit_id
            and not sheet.lines.filter(filled_line).exists()
        )
        if sheet_is_empty and sheet.status == WorkTimeSheet.Status.DRAFT and line_formset.forms:
            # Prazna lista: prvi red odmah dobija podrazumevanu šifru posla zaposlenog (od 09.10.2026.).
            sifra = podrazumevana_sifra(employee)
            prvi = line_formset.forms[0]
            if sifra and not prvi.instance.organizational_unit_id and not prvi.is_bound:
                prvi.initial["organizational_unit"] = sifra.pk

        context = {
            "title": "Radna lista",
            "sidebar_template": "sidebar_kadrovi.html",
            "employee": employee,
            "sheet": sheet,
            "header_form": header_form,
            "line_formset": line_formset,
            "day_fields": [
                {
                    "day": day,
                    "field": field_name,
                    "active": day <= days_in_month,
                    "is_weekend": day <= days_in_month and calendar.weekday(year, month, day) >= 5,
                }
                for day, field_name in enumerate(WORK_TIME_SHEET_DAY_FIELDS, start=1)
            ],
            "month": month,
            "year": year,
            "month_name": self.MONTH_LABELS[month - 1],
            "days_in_month": days_in_month,
            "is_other_employee_sheet": employee.pk != self.request.user.employee_id,
            # CSV za učitavanje obračuna zarada (od 09.10.2026.): ovaj radnik ili svi radnici za mesec.
            "can_obracun_csv": user_has_role_permission(self.request.user, "hr:work_time_sheet_csv"),
            "can_odobri": user_has_role_permission(self.request.user, "hr:work_time_sheet_odobri"),
            "can_vrati": user_has_role_permission(self.request.user, "hr:work_time_sheet_vrati"),
            "can_employee_detail": user_has_role_permission(self.request.user, "employee_detail"),
            "kontrola": pravila_radne_liste.kontrola_liste(sheet) if sheet.status == WorkTimeSheet.Status.SUBMITTED else [],
            "can_obracun_csv_svi": user_has_role_permission(self.request.user, "hr:work_time_sheets_csv"),
            # Šta CSV ove liste ne bi mogao da prenese tačno (red bez šifre posla, vrsta bez elementa zarade).
            "obracun_upozorenja": (obracun_csv.stavke([sheet], 0)[1]
                                   if user_has_role_permission(self.request.user, "hr:work_time_sheet_csv") else []),
            "topli_obrok_predlog": topli_obrok_predlog,
            "prilozi": sheet.prilozi.select_related("created_by"),
            "vrste_priloga": RadnaListaPrilog.Vrsta.choices,
            # za proveru pre predaje u pregledaču (isto proverava server): vrste koje čine fond i fond meseca
            "fond_vrste_json": json.dumps([str(pk) for pk in WorkTimeCategory.objects.filter(
                code__in=pravila_radne_liste.FOND_VRSTE).values_list("pk", flat=True)]),
            "fond_sati": pravila_radne_liste.fond_sati(year, month, employee.date_of_joining),
            # Godišnji odmor (od 15.10.2026.): ukupno / iskorišćeno / preostalo; pregledač preračunava dok se upisuje.
            "godisnji": pravila_radne_liste.godisnji_odmor_liste(sheet),
            "godisnji_vrste_json": json.dumps([str(pk) for pk in WorkTimeCategory.objects.filter(
                code=pravila_radne_liste.GODISNJI_ODMOR).values_list("pk", flat=True)]),
            "datum_predaje": pravila_radne_liste.prvi_radni_dan_predaje(year, month),
            "prefill": prefill,
            # Prazna lista u pripremi dobija predlog odmah; inače se predlog primenjuje dugmetom.
            # Posle neuspelog čuvanja forma nosi ono što je korisnik uneo — predlog se tada ne upisuje ponovo.
            "prefill_auto": (prefill["ima_predlog"] and sheet_is_empty and sheet.status == WorkTimeSheet.Status.DRAFT
                             and not line_formset.is_bound),
            "greske_cuvanja": greske_cuvanja_radne_liste(header_form, line_formset) if line_formset.is_bound else [],
            "has_work_categories": WorkTimeElement.objects.filter(
                recipient_type__code=employee.recipient_code, recipient_type__is_active=True,
                is_active=True, category__is_active=True, category__employee_selectable=True,
            ).exists(),
            "available_years": range(timezone.localdate().year - 2, timezone.localdate().year + 2),
            "available_months": [
                {"value": index, "label": label}
                for index, label in enumerate(self.MONTH_LABELS, start=1)
            ],
        }
        context.update(attendance_context)
        return context

    def get_context_data(self, **kwargs):
        header_form = kwargs.pop("header_form", None)
        line_formset = kwargs.pop("line_formset", None)
        context = super().get_context_data(**kwargs)
        context.update(self.build_context(header_form=header_form, line_formset=line_formset))
        return context

    def sacuvaj_komentar_prolaza(self, request, employee, year, month, sheet):
        """Komentar za jedan dan evidencije prolaza; prazan tekst briše komentar. Odobrena lista je zaključana."""
        adresa = f"{self.get_sheet_url()}?month={month}&year={year}#evidencija-prolaza"
        if sheet.status == WorkTimeSheet.Status.APPROVED:
            messages.error(request, "Radna lista je odobrena; komentar na prolaze više ne može da se menja.")
            return redirect(adresa)
        try:
            datum = date(year, month, int(request.POST.get("dan", "")))
        except (TypeError, ValueError):
            messages.error(request, "Neispravan dan za komentar.")
            return redirect(adresa)
        tekst = " ".join((request.POST.get("tekst") or "").split())[:500]
        if not tekst:
            KomentarProlaza.objects.filter(employee=employee, datum=datum).delete()
            messages.success(request, f"Komentar za {datum:%d.%m.%Y.} je obrisan.")
            return redirect(adresa)
        komentar, novi = KomentarProlaza.objects.get_or_create(
            employee=employee, datum=datum, defaults={"tekst": tekst, "created_by": request.user, "updated_by": request.user})
        if not novi:
            komentar.tekst, komentar.updated_by = tekst, request.user
            komentar.save(update_fields=["tekst", "updated_by", "updated_at"])
        messages.success(request, f"Komentar za {datum:%d.%m.%Y.} je sačuvan.")
        return redirect(adresa)

    PRILOG_NAJVISE_MB = 20
    PRILOG_NASTAVCI = (".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff")

    def prilog(self, request, action, year, month, sheet):
        """Skenirani dokumenti uz radnu listu: dodaju se i posle predaje; odobrena lista ih ne briše."""
        adresa = f"{self.get_sheet_url()}?month={month}&year={year}#prilozi-radne-liste"
        if action == "prilog_obrisi":
            prilog = get_object_or_404(RadnaListaPrilog, pk=request.POST.get("prilog"), sheet=sheet)
            if sheet.status == WorkTimeSheet.Status.APPROVED:
                messages.error(request, "Radna lista je odobrena; prilog više ne može da se obriše.")
                return redirect(adresa)
            prilog.fajl.delete(save=False)
            prilog.delete()
            messages.success(request, f"Prilog „{prilog.naziv}” je obrisan.")
            return redirect(adresa)
        fajlovi = request.FILES.getlist("fajl")
        vrsta = request.POST.get("vrsta")
        if vrsta not in RadnaListaPrilog.Vrsta.values:
            vrsta = RadnaListaPrilog.Vrsta.OSTALO
        if not fajlovi:
            messages.error(request, "Izaberite skenirani dokument.")
            return redirect(adresa)
        for fajl in fajlovi:
            if not fajl.name.lower().endswith(self.PRILOG_NASTAVCI):
                messages.error(request, f"„{fajl.name}”: dozvoljeni su PDF i slike (JPG, PNG, TIFF).")
                return redirect(adresa)
            if fajl.size > self.PRILOG_NAJVISE_MB * 1024 * 1024:
                messages.error(request, f"„{fajl.name}” je veći od {self.PRILOG_NAJVISE_MB} MB.")
                return redirect(adresa)
        napomena = " ".join((request.POST.get("napomena") or "").split())[:255]
        for fajl in fajlovi:
            RadnaListaPrilog.objects.create(sheet=sheet, vrsta=vrsta, fajl=fajl, naziv=fajl.name[:255],
                                            velicina=fajl.size, napomena=napomena, created_by=request.user)
        messages.success(request, f"Dodato priloga: {len(fajlovi)}.")
        return redirect(adresa)

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        employee = self.get_employee()
        year, month = self.get_period()
        sheet = self.get_sheet(employee, year, month)
        action = request.POST.get("action") or "save"
        if action == "komentar_prolaza":
            return self.sacuvaj_komentar_prolaza(request, employee, year, month, sheet)
        if action in ("prilog_dodaj", "prilog_obrisi"):
            return self.prilog(request, action, year, month, sheet)
        if sheet.status == WorkTimeSheet.Status.APPROVED:
            messages.error(request, "Radna lista je odobrena i više se ne menja. Kadrovi je mogu vratiti u pripremu.")
            return redirect(f"{self.get_sheet_url()}?month={month}&year={year}")
        bila_predata = sheet.status == WorkTimeSheet.Status.SUBMITTED
        header_form = WorkTimeSheetForm(request.POST, instance=sheet)
        line_formset = WorkTimeSheetLineFormSet(
            request.POST,
            instance=sheet,
            queryset=sheet.lines.order_by("line_number"),
            form_kwargs={"employee": employee},
        )

        days_in_month = calendar.monthrange(year, month)[1]
        if (header_form.is_valid() and line_formset.is_valid()
                and (action != "submit_print"
                     or pravila_radne_liste.provera_predaje(header_form, line_formset, days_in_month, year, month,
                                                            employee.date_of_joining))):
            saved_sheet = header_form.save(commit=False)
            saved_sheet.employee = employee
            saved_sheet.year = year
            saved_sheet.month = month
            if action == "submit_print":
                saved_sheet.status = WorkTimeSheet.Status.SUBMITTED
            elif bila_predata:
                # Izmena predate liste vraća je u pripremu — odobrava se samo ono što je predato.
                saved_sheet.status = WorkTimeSheet.Status.DRAFT
            saved_sheet.updated_by = request.user
            if saved_sheet.created_by_id is None:
                saved_sheet.created_by = request.user
            saved_sheet.save()

            lines = line_formset.save(commit=False)
            for index, line in enumerate(lines, start=1):
                line.sheet = saved_sheet
                if not line.line_number:
                    line.line_number = index
                for day in range(days_in_month + 1, 32):
                    setattr(line, f"day_{day}", None)
                line.save()
            if action == "submit_print":
                return redirect("hr:work_time_sheet_print", pk=saved_sheet.pk)
            if bila_predata:
                messages.warning(request, "Radna lista je sačuvana i vraćena u pripremu — predajte je ponovo.")
                return redirect(f"{self.get_sheet_url()}?month={month}&year={year}")
            messages.success(request, "Radna lista je sacuvana.")
            return redirect(f"{self.get_sheet_url()}?month={month}&year={year}")

        context = self.get_context_data(header_form=header_form, line_formset=line_formset)
        return self.render_to_response(context)


class WorkTimeSheetPrintView(LoginRequiredMixin, TemplateView):
    template_name = "hr/work_time_sheet_print.html"
    MONTH_LABELS = MyWorkTimeSheetView.MONTH_LABELS

    def get_sheet(self):
        sheet = get_object_or_404(
            WorkTimeSheet.objects.select_related("employee", "meal_organizational_unit")
            .prefetch_related("lines__organizational_unit", "lines__work_category"),
            pk=self.kwargs["pk"],
        )
        if (sheet.employee_id != self.request.user.employee_id
                and zaposleni_za_popunjavanje(self.request.user).filter(pk=sheet.employee_id).exists()):
            return sheet  # Popuni za drugog radnu listu: štampa, prilozi i prolazi kao na samoj listi.
        can_print_other = self.request.user.is_superuser or user_has_role_permission(self.request.user, "employee_list")
        if sheet.employee_id != self.request.user.employee_id and not can_print_other:
            raise PermissionDenied("Mozes stampati samo svoju radnu listu.")
        if sheet.employee_id != self.request.user.employee_id:
            get_object_or_404(visible_employees(self.request.user), pk=sheet.employee_id)
        return sheet

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sheet = self.get_sheet()
        days_in_month = calendar.monthrange(sheet.year, sheet.month)[1]
        lines = list(sheet.lines.all())
        working_days = sum(
            1
            for day in range(1, days_in_month + 1)
            if calendar.weekday(sheet.year, sheet.month, day) < 5
        )
        day_fields = [
            {
                "day": day,
                "field": f"day_{day}",
                "active": day <= days_in_month,
                "is_weekend": day <= days_in_month and calendar.weekday(sheet.year, sheet.month, day) >= 5,
                "total": sum((getattr(line, f"day_{day}") or 0) for line in lines),
            }
            for day in range(1, 32)
        ]
        context.update(
            {
                "sheet": sheet,
                "employee": sheet.employee,
                "lines": lines,
                "day_fields": day_fields,
                "month_name": self.MONTH_LABELS[sheet.month - 1],
                "days_in_month": days_in_month,
                "working_days": working_days,
                "generated_date": timezone.localdate(),
                "datum_predaje": pravila_radne_liste.prvi_radni_dan_predaje(sheet.year, sheet.month),
            }
        )
        return context


class WorkTimeSheetPrilogView(WorkTimeSheetPrintView):
    """Otvaranje priloga radne liste — ista prava kao štampa radne liste."""

    def get(self, request, *args, **kwargs):
        from django.http import FileResponse, Http404

        sheet = self.get_sheet()
        prilog = get_object_or_404(RadnaListaPrilog, pk=self.kwargs["prilog_pk"], sheet=sheet)
        try:
            fajl = prilog.fajl.open("rb")
        except FileNotFoundError:
            raise Http404("Prilog nije pronađen na disku.")
        return FileResponse(fajl, as_attachment=not prilog.naziv.lower().endswith((".pdf", ".jpg", ".jpeg", ".png")),
                            filename=prilog.naziv)


class WorkTimeSheetAttendancePrintView(WorkTimeSheetPrintView):
    """Evidencija prolaza za mesec radne liste — prilog uz radnu listu. Ista prava kao štampa radne liste."""

    template_name = "hr/work_time_sheet_attendance_print.html"

    def get_context_data(self, **kwargs):
        context = TemplateView.get_context_data(self, **kwargs)
        sheet = self.get_sheet()
        days_in_month = calendar.monthrange(sheet.year, sheet.month)[1]
        attendance = evidencija_prolaza(sheet.employee, sheet.year, sheet.month, days_in_month)
        attendance.pop("_prefill_sources")
        context.update(attendance)
        context.update(
            {
                "sheet": sheet,
                "employee": sheet.employee,
                "month_name": self.MONTH_LABELS[sheet.month - 1],
                "generated_at": timezone.localtime(),
            }
        )
        return context


class EmployeeDeleteView(RolePermissionRequiredMixin, LoginRequiredMixin, DeleteView):
    model = Employee
    success_url = reverse_lazy("employee_list")
    template_name = "hr/employee_confirm_delete.html"
    context_object_name = "employee"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Obrisi zaposlenog"
        return context
