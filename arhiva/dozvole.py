"""Kodovi dozvola Arhive. Kod je ime rute, kao u celom sistemu (AGENTS.md §5).

Delovodnik menja samo arhivska služba (O-11): uloga `arhiva-arhivista` dobija sve kodove modula — zavođenje, izmenu,
podbroj, fajlove, storno, novu knjigu, adresar i pregled. Uprava ih dobija automatski. Ostali korisnici dobijaju samo
pregled (`arhiva:delovodnik`, `arhiva:predmet_detail`), u obuhvatu iz registra organizacije.
"""
PREFIKS = "arhiva"
ARHIVISTA_SLUG = "arhiva-arhivista"
ARHIVISTA_NAZIV = "Arhiva – arhivista"


def kodovi_modula():
    from arhiva import urls
    from core.permissions import collect_url_pattern_names

    return collect_url_pattern_names(urls.urlpatterns, prefix=PREFIKS)
