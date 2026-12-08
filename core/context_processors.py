from core.mixins import user_has_role_permission


def _knjizenje_gorivo(request):
    from knjizenje.gorivo import meni

    return meni(request.user) if request.user.is_authenticated else []


def _arhiva_za_potpis(request):
    if not request.user.is_authenticated:
        return 0
    from arhiva.models import ZahtevZaPotpis

    return ZahtevZaPotpis.objects.filter(potpisnik=request.user, status=ZahtevZaPotpis.Status.CEKA).count()


def current_app(request):
    from potrazivanja.access import can_view, can_view_all, can_sync
    app = request.session.get("current_app", "fleet")
    sidebar_map = {
        "fleet": "sidebar_fleet.html",
        "naplata": "sidebar_naplata.html",
        "potrazivanja": "sidebar_potrazivanja.html",
        "isplate": "sidebar_isplate.html",
        "pravna": "sidebar_pravna.html",
        "kadrovi": "sidebar_kadrovi.html",
        "administracija": "sidebar_administracija.html",
        "menice": "sidebar_menice.html",
        "ugovori": "sidebar_ugovori.html",
        "nabavka": "sidebar_nabavka.html",
        "mobilni": "sidebar_mobilni.html",
        "finansije": "sidebar_finansije.html",
        "organizacija": "sidebar_organizacija.html",
        "arhiva": "sidebar_arhiva.html",
        "knjizenje": "sidebar_knjizenje.html",
        "dokumentacija_sm": "sidebar_dokumentacija_sm.html",
    }
    nabavka_codes = [
        "dashboard",
        "case_list",
        "case_create",
        "euf_invoice_list",
        "fiskalni_list",
        "fiskalni_scan",
        "fiskalni_refresh",
        "fiskalni_update",
        "fiskalni_delete",
        "fiskalni_returned",
        "uf_sef_list",
        "purchase_contract_list",
        "public_procurement_list",
        "purchase_order_list",
        "reports",
        "magacin",
        "alerts",
    ]
    naplata_codes = [
        "lista_dugovanja_po_bucketima",
        "lista_avans_klijenti",
        "lista_tuzenih",
        "lista_opomena",
        "izvestaj_po_siframa_posla",
        "neodobrene_if_izvestaj",
        "export_dugovanja_excel",
        "toggle_avans_klijent",
    ]
    from core.novosti import neprocitane

    return {
        "current_app": app,
        # Obaveštenje o novostima modula dok ga korisnik ne potvrdi („Razumem”).
        "novosti_modula": neprocitane(request),
        "potrazivanja_permissions": {"dashboard": can_view(request.user), "view_all": can_view_all(request.user), "sync_status": can_sync(request.user),
                                     "alta_banka": user_has_role_permission(request.user, "potrazivanja:alta_banka")},
        "finansije_permissions": {
            code: user_has_role_permission(request.user, f"finansije:{code}")
            for code in ("dashboard", "ledger", "export", "sync_status", "view_all", "bank_list", "bank_detail", "sef_list",
                         "mesecni_pregled", "konta", "konto_tabela", "bruto_bilans", "bilans_stanja", "bilans_uspeha", "bilansi_metodologija",
                         "nadzorni_odbor", "kursna_lista", "racio_analiza")
        },
        "hr_permissions": {
            code: user_has_role_permission(request.user, f"hr:{code}")
            for code in ("sick_leave_list", "sick_leave_import", "work_time_catalog", "annual_leave_list",
                         "evaluation_list", "resenje_list", "zahtev_list", "ugovor_list", "analitika", "radne_liste",
                         "popuni_za_drugog")
        },
        "knjizenje_permissions": {
            code: user_has_role_permission(request.user, f"knjizenje:{code}") for code in ("racuni", "sifre_vozila")
        },
        # Izveštaji o gorivu u meniju Knjiženja (od 08.10.2026.) — računaju se samo dok je otvoren taj modul.
        "knjizenje_gorivo": _knjizenje_gorivo(request) if app == "knjizenje" else [],
        "ugovori_permissions": {
            code: user_has_role_permission(request.user, f"ugovori:{code}") for code in ("contract_list",)
        },
        "arhiva_permissions": {
            code: user_has_role_permission(request.user, f"arhiva:{code}")
            for code in ("delovodnik", "pisarnica", "arhivska_knjiga", "kategorije", "lokacije")
        } | {"partneri": user_has_role_permission(request.user, "ugovori:partner_list")},
        # Arhiva K4: dokumenti koji čekaju potpis prijavljenog korisnika (broj u meniju), samo dok je otvoren modul.
        "arhiva_za_potpis": (_arhiva_za_potpis(request) if "arhiva" in (app, getattr(request.resolver_match, "namespace", ""))
                             else 0),
        # Dokumentacija SM (plan 3.13a): čitanje ima uloga Zaposleni, ostalo urednik.
        "dokumentacija_sm_permissions": {
            code: user_has_role_permission(request.user, f"dokumentacija_sm:{code}")
            for code in ("spisak", "novo", "dokument_novi", "izvoz")
        },
        "sidebar_template": sidebar_map.get(app, "sidebar_fleet.html"),
        # Organizaciju vide svi prijavljeni korisnici (organizacija/views.py). Uporedni izvestaj
        # registra i modula (`organizacija:flota`) od 02.10.2026. nije u meniju — kontrola prelaska.
        "organizacija_permissions": {
            **{code: request.user.is_authenticated for code in ("stablo", "sema")},
            "flota": user_has_role_permission(request.user, "organizacija:flota"),
            "dodele": user_has_role_permission(request.user, "organizacija:dodele"),
        },
        "nabavka_permissions": {
            code: user_has_role_permission(request.user, f"nabavka:{code}")
            for code in nabavka_codes
        },
        "naplata_permissions": {
            code: user_has_role_permission(request.user, f"naplata:{code}")
            for code in naplata_codes
        },
        "must_change_password": (
            request.user.is_authenticated
            and getattr(request.user, "must_change_password", False)
        ),
    }
