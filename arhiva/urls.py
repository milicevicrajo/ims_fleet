from django.urls import path

from . import views

app_name = "arhiva"

urlpatterns = [
    path("", views.KnjigeView.as_view(), name="delovodnik"),
    path("knjige/<int:pk>/", views.KnjigaView.as_view(), name="knjiga"),
    path("pisarnica/", views.PisarnicaView.as_view(), name="pisarnica"),
    path("predmeti/<int:pk>/", views.PredmetDetailView.as_view(), name="predmet_detail"),
    path("predmeti/<int:pk>/akt/", views.akt_add, name="akt_add"),
    path("predmeti/<int:pk>/storno/", views.predmet_storniraj, name="predmet_storniraj"),
    path("predmeti/<int:pk>/izmena/", views.predmet_izmena, name="predmet_izmena"),
    path("predmeti/<int:pk>/prilozi/", views.prilog_dodaj, name="prilog_dodaj"),
    path("prilozi/<int:pk>/", views.prilog, name="prilog"),
    path("knjige/nova/", views.NovaKnjigaView.as_view(), name="knjiga_nova"),
    path("adresar/", views.AdresarView.as_view(), name="adresar"),
    path("adresar/nova/", views.adresar_novi, name="adresar_novi"),
    path("adresar/<int:pk>/", views.adresar_izmena, name="adresar_izmena"),
    path("adresar/predlozi/", views.adresar_predlozi, name="adresar_predlozi"),
    path("kategorije/", views.KategorijeView.as_view(), name="kategorije"),
    path("arhivska-knjiga/", views.ArhivskaKnjigaView.as_view(), name="arhivska_knjiga"),
    path("arhivska-knjiga/upis/", views.arhivska_knjiga_upis, name="arhivska_knjiga_upis"),
    path("arhivska-knjiga/<int:pk>/", views.arhivska_knjiga_izmena, name="arhivska_knjiga_izmena"),
    path("arhivska-knjiga/podesavanja/", views.arhivska_knjiga_podesavanja, name="arhivska_knjiga_podesavanja"),
    path("lokacije/", views.LokacijeView.as_view(), name="lokacije"),
    path("lokacije/nova/", views.lokacija_nova, name="lokacija_nova"),
    path("lokacije/<int:pk>/", views.lokacija_izmena, name="lokacija_izmena"),
]
