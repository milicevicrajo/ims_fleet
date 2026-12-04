from django.urls import path

from .views import MyWorkTimeSheetView, WorkTimeSheetAttendancePrintView, WorkTimeSheetPrilogView, WorkTimeSheetPrintView
from .absence_views import SickLeaveImportView, SickLeaveListView
from .catalog_views import WorkTimeCatalogView, WorkTimeCatalogEditView
from .annual_leave_views import AnnualLeaveListView, annual_leave_sync_view
from .evaluation_views import (EvaluationListView, EvaluationCreateView, EvaluationDetailView, EvaluationPrintView,
    EvaluationCatalogView, EvaluationCatalogEditView, evaluation_approve_view, evaluation_bulk_approve_view)
from .resenja_views import (ResenjeListView, ResenjeFormView, ResenjeDetailView, ResenjePrintView,
    ResenjeBulkPrintView, ResenjeBulkCreateView, ResenjeCatalogView, ResenjeCatalogEditView,
    resenje_izdaj, resenje_storniraj, resenje_obrisi, resenje_predlog)
from .zahtevi_views import (ZahtevListView, ZahtevFormView, ZahtevDetailView, ZahtevPrintView, ZahtevBulkPrintView,
    ZahtevBulkCreateView, zahtev_podnesi, zahtev_storniraj, zahtev_resenje_create, zahtev_bulk_resenja, zahtev_predlog)
from .pregled_views import KadroviPregledView
from . import obracun_views, popuni_views, radne_liste_views
from .analitika_views import AnalitikaView, RodnaOrganiView, RodnaRavnopravnostView
from .ugovori_views import UgovorListView, UgovorDataView, UgovorDetailView, ugovor_update, ugovor_dokument, ugovor_sync

app_name = "hr"

urlpatterns = [
    path("", KadroviPregledView.as_view(), name="pregled"),
    path("analitika/", AnalitikaView.as_view(), name="analitika"),
    path("analitika/rodna-ravnopravnost/", RodnaRavnopravnostView.as_view(), name="rodna_ravnopravnost"),
    path("analitika/rodna-ravnopravnost/organi/", RodnaOrganiView.as_view(), name="rodna_organi"),
    path("ocenjivanje/", EvaluationListView.as_view(), name="evaluation_list"),
    path("ocenjivanje/novo/", EvaluationCreateView.as_view(), name="evaluation_create"),
    path("ocenjivanje/saglasnost/", evaluation_bulk_approve_view, name="evaluation_bulk_approve"),
    path("ocenjivanje/<int:pk>/", EvaluationDetailView.as_view(), name="evaluation_detail"),
    path("ocenjivanje/<int:pk>/stampa/", EvaluationPrintView.as_view(), name="evaluation_print"),
    path("ocenjivanje/<int:pk>/saglasnost/", evaluation_approve_view, name="evaluation_approve"),
    path("ocenjivanje/sifrarnik/", EvaluationCatalogView.as_view(), name="evaluation_catalog"),
    path("ocenjivanje/sifrarnik/<str:kind>/novo/", EvaluationCatalogEditView.as_view(), name="evaluation_catalog_create"),
    path("ocenjivanje/sifrarnik/<str:kind>/<int:pk>/", EvaluationCatalogEditView.as_view(), name="evaluation_catalog_edit"),
    path("zahtevi/", ZahtevListView.as_view(), name="zahtev_list"),
    path("zahtevi/novi/", ZahtevFormView.as_view(), name="zahtev_create"),
    path("zahtevi/grupno/", ZahtevBulkCreateView.as_view(), name="zahtev_bulk_create"),
    path("zahtevi/stampa/", ZahtevBulkPrintView.as_view(), name="zahtev_bulk_print"),
    path("zahtevi/resenja/", zahtev_bulk_resenja, name="zahtev_bulk_resenja"),
    path("zahtevi/predlog/", zahtev_predlog, name="zahtev_predlog"),
    path("zahtevi/<int:pk>/", ZahtevDetailView.as_view(), name="zahtev_detail"),
    path("zahtevi/<int:pk>/izmena/", ZahtevFormView.as_view(), name="zahtev_edit"),
    path("zahtevi/<int:pk>/stampa/", ZahtevPrintView.as_view(), name="zahtev_print"),
    path("zahtevi/<int:pk>/podnosenje/", zahtev_podnesi, name="zahtev_podnesi"),
    path("zahtevi/<int:pk>/storniranje/", zahtev_storniraj, name="zahtev_storniraj"),
    path("zahtevi/<int:pk>/resenje/", zahtev_resenje_create, name="zahtev_resenje_create"),
    path("resenja/", ResenjeListView.as_view(), name="resenje_list"),
    path("resenja/novo/", ResenjeFormView.as_view(), name="resenje_create"),
    path("resenja/grupno/", ResenjeBulkCreateView.as_view(), name="resenje_bulk_create"),
    path("resenja/stampa/", ResenjeBulkPrintView.as_view(), name="resenje_bulk_print"),
    path("resenja/predlog/", resenje_predlog, name="resenje_predlog"),
    path("resenja/sifrarnik/", ResenjeCatalogView.as_view(), name="resenje_catalog"),
    path("resenja/sifrarnik/<str:kind>/novo/", ResenjeCatalogEditView.as_view(), name="resenje_catalog_create"),
    path("resenja/sifrarnik/<str:kind>/<int:pk>/", ResenjeCatalogEditView.as_view(), name="resenje_catalog_edit"),
    path("resenja/<int:pk>/", ResenjeDetailView.as_view(), name="resenje_detail"),
    path("resenja/<int:pk>/izmena/", ResenjeFormView.as_view(), name="resenje_edit"),
    path("resenja/<int:pk>/stampa/", ResenjePrintView.as_view(), name="resenje_print"),
    path("resenja/<int:pk>/izdavanje/", resenje_izdaj, name="resenje_izdaj"),
    path("resenja/<int:pk>/storniranje/", resenje_storniraj, name="resenje_storniraj"),
    path("resenja/<int:pk>/brisanje/", resenje_obrisi, name="resenje_obrisi"),
    path("godisnji-odmori/", AnnualLeaveListView.as_view(), name="annual_leave_list"),
    path("godisnji-odmori/sinhronizacija/", annual_leave_sync_view, name="annual_leave_sync"),
    path("sifrarnici/elementi-rl/", WorkTimeCatalogView.as_view(), name="work_time_catalog"),
    path("sifrarnici/<str:kind>/novo/", WorkTimeCatalogEditView.as_view(), name="work_time_catalog_create"),
    path("sifrarnici/<str:kind>/<int:pk>/", WorkTimeCatalogEditView.as_view(), name="work_time_catalog_edit"),
    path("bolovanja/", SickLeaveListView.as_view(), name="sick_leave_list"),
    path("bolovanja/uvoz/", SickLeaveImportView.as_view(), name="sick_leave_import"),
    path("radna-lista/", MyWorkTimeSheetView.as_view(), name="work_time_sheet"),
    path("zaposleni/<int:employee_pk>/radna-lista/", MyWorkTimeSheetView.as_view(), name="employee_work_time_sheet"),
    path("radna-lista/<int:pk>/stampa/", WorkTimeSheetPrintView.as_view(), name="work_time_sheet_print"),
    # Popuni za drugog radnu listu (od 02.12.2026.): spisak zaposlenih iz obuhvata dodele i njihova radna lista.
    path("popuni-za-drugog/", popuni_views.PopuniZaDrugogView.as_view(), name="popuni_za_drugog"),
    path("popuni-za-drugog/<int:employee_pk>/", popuni_views.PopuniZaDrugogListaView.as_view(),
         name="popuni_za_drugog_lista"),
    # CSV za učitavanje obračuna zarada (od 09.10.2026.): jedan radnik ili svi radnici za mesec.
    path("radna-lista/<int:pk>/obracun-csv/", obracun_views.work_time_sheet_csv, name="work_time_sheet_csv"),
    path("radne-liste/obracun-csv/", obracun_views.work_time_sheets_csv, name="work_time_sheets_csv"),
    # Pregled radnih lista (od 09.10.2026.): spisak meseca, kontrola, odobravanje i vraćanje u pripremu.
    path("radne-liste/", radne_liste_views.RadneListePregledView.as_view(), name="radne_liste"),
    path("radna-lista/<int:pk>/odobri/", radne_liste_views.work_time_sheet_odobri, name="work_time_sheet_odobri"),
    path("radna-lista/<int:pk>/vrati/", radne_liste_views.work_time_sheet_vrati, name="work_time_sheet_vrati"),
    path("radna-lista/<int:pk>/prilog/<int:prilog_pk>/", WorkTimeSheetPrilogView.as_view(), name="work_time_sheet_prilog"),
    path("radna-lista/<int:pk>/prolazi/stampa/", WorkTimeSheetAttendancePrintView.as_view(),
         name="work_time_sheet_attendance_print"),
    path("ugovori/", UgovorListView.as_view(), name="ugovor_list"),
    path("ugovori/podaci/", UgovorDataView.as_view(), name="ugovor_data"),
    path("ugovori/sinhronizacija/", ugovor_sync, name="ugovor_sync"),
    path("ugovori/<int:pk>/", UgovorDetailView.as_view(), name="ugovor_detail"),
    path("ugovori/<int:pk>/izmena/", ugovor_update, name="ugovor_update"),
    path("ugovori/<int:pk>/dokument/", ugovor_dokument, name="ugovor_dokument"),
]
