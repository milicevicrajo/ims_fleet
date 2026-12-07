"""Kodovi dozvola Dokumentacije SM. Kod je ime rute, kao u celom sistemu (AGENTS.md §5).

- čitanje dobija uloga Zaposleni (svi zaposleni sa nalogom);
- urednik (uloga `dokumentacija-sm-urednik`) dobija sve kodove modula;
- `dokumentacija_sm:sve` nije ruta: daje pregled nacrta, povučenih izdanja i starih fajlova.
"""
from django.core.exceptions import PermissionDenied

from core.mixins import user_has_role_permission

PREFIKS = "dokumentacija_sm"
SVE = f"{PREFIKS}:sve"
CITANJE = (f"{PREFIKS}:spisak", f"{PREFIKS}:dokument", f"{PREFIKS}:fajl", f"{PREFIKS}:novo")
UREDNIK_SLUG = "dokumentacija-sm-urednik"
UREDNIK_NAZIV = "Dokumentacija SM – urednik"


def kodovi_modula():
    from core.permissions import collect_url_pattern_names
    from dokumentacija_sm import urls

    return collect_url_pattern_names(urls.urlpatterns, prefix=PREFIKS) + [SVE]


def je_urednik(user):
    return user_has_role_permission(user, SVE)


def trazi_urednika(user):
    if not je_urednik(user):
        raise PermissionDenied("Nemate potrebnu dozvolu za pristup.")
