"""Kodovi dozvola Arhive. Kod je ime rute, kao u celom sistemu (AGENTS.md §5).

Delovodnik menja samo arhivska služba (O-11): uloga `arhiva-arhivista` dobija sve kodove modula — zavođenje, izmenu,
podbroj, fajlove, storno, novu knjigu, potpis i slanje, arhivsku knjigu i pregled. Uprava ih dobija automatski. Ostali korisnici dobijaju samo
pregled (`arhiva:delovodnik`, `arhiva:predmet_detail`), u obuhvatu iz registra organizacije.
"""
PREFIKS = "arhiva"
ARHIVISTA_SLUG = "arhiva-arhivista"
ARHIVISTA_NAZIV = "Arhiva – arhivista"

# Firme su u centralnom šifarniku partnera (Ugovori); arhivista ga samo čita (prečica „Partneri” u meniju Arhive).
PARTNERI = ("ugovori:partner_list", "ugovori:partner_data", "ugovori:partner_detail")


def kodovi_modula():
    from arhiva import urls
    from core.permissions import collect_url_pattern_names

    return collect_url_pattern_names(urls.urlpatterns, prefix=PREFIKS)


def kodovi_arhiviste():
    """Svi kodovi modula i čitanje šifarnika partnera."""
    return set(kodovi_modula()) | set(PARTNERI)
