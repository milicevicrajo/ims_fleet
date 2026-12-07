from django.urls import path

from . import views

app_name = "dokumentacija_sm"

# Ime rute je kod dozvole. Čitanje (spisak, dokument, fajl, novo) ima uloga Zaposleni; ostalo urednik (dozvole.py).
urlpatterns = [
    path("", views.SpisakView.as_view(), name="spisak"),
    path("novo/", views.NovoView.as_view(), name="novo"),
    path("dokument/<int:pk>/", views.DokumentView.as_view(), name="dokument"),
    path("izdanje/<int:pk>/fajl/<str:vrsta_fajla>/", views.fajl, name="fajl"),
    path("dokument/novi/", views.dokument_novi, name="dokument_novi"),
    path("dokument/<int:pk>/izmena/", views.dokument_izmena, name="dokument_izmena"),
    path("dokument/<int:pk>/izdanje/", views.izdanje_novo, name="izdanje_novo"),
    path("dokument/<int:pk>/povuci/", views.povuci, name="povuci"),
    path("izdanje/<int:pk>/objavi/", views.izdanje_objavi, name="izdanje_objavi"),
    path("izdanje/<int:pk>/brisanje/", views.izdanje_brisanje, name="izdanje_brisanje"),
    path("izvoz/", views.izvoz, name="izvoz"),
]
