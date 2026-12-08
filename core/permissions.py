from django.contrib.auth.models import Group
from django.db import transaction
from django.urls import URLPattern, URLResolver

from core.models import PermissionCode, Role, RolePermission


def collect_url_pattern_names(patterns, prefix=None):
    names = set()
    _collect_url_pattern_names(patterns, names)
    if prefix:
        return sorted(f"{prefix}:{name}" for name in names)
    return sorted(names)


def _collect_url_pattern_names(patterns, acc):
    for pattern in patterns:
        if isinstance(pattern, URLPattern):
            if pattern.name:
                acc.add(pattern.name)
        elif isinstance(pattern, URLResolver):
            _collect_url_pattern_names(pattern.url_patterns, acc)
    return acc


def collect_fleet_permission_codes():
    from fleet import urls as fleet_urls

    return collect_url_pattern_names(fleet_urls.urlpatterns)


def collect_naplata_permission_codes():
    from naplata import urls as naplata_urls

    return collect_url_pattern_names(naplata_urls.urlpatterns, prefix="naplata")


def collect_nabavka_permission_codes():
    from nabavka import urls as nabavka_urls

    return collect_url_pattern_names(nabavka_urls.urlpatterns, prefix="nabavka")


def collect_menice_permission_codes():
    from menice import urls as menice_urls

    return collect_url_pattern_names(menice_urls.urlpatterns, prefix="menice")


def collect_isplate_permission_codes():
    from isplate import urls as isplate_urls

    return collect_url_pattern_names(isplate_urls.urlpatterns, prefix="isplate")


def collect_ugovori_permission_codes():
    from ugovori import urls as ugovori_urls

    return collect_url_pattern_names(ugovori_urls.urlpatterns, prefix="ugovori")


def collect_pravna_permission_codes():
    from pravna import urls as pravna_urls

    return collect_url_pattern_names(pravna_urls.urlpatterns, prefix="pravna")


def collect_organizacija_permission_codes():
    from organizacija import urls as organizacija_urls

    return collect_url_pattern_names(organizacija_urls.urlpatterns, prefix="organizacija")


def collect_arhiva_permission_codes():
    from arhiva import urls as arhiva_urls

    return collect_url_pattern_names(arhiva_urls.urlpatterns, prefix="arhiva")


def collect_knjizenje_permission_codes():
    from knjizenje import urls as knjizenje_urls

    return collect_url_pattern_names(knjizenje_urls.urlpatterns, prefix="knjizenje")


def collect_mobilni_permission_codes():
    from mobilni import urls as mobilni_urls

    return collect_url_pattern_names(mobilni_urls.urlpatterns, prefix="mobilni")


# Mesecni pregled i Konta imaju sopstvene dozvole (od 08.10.2026.); pregled i sifre posla otvara `finansije:dashboard`.
# `kartica_posla`: sve tabele kartice posla (vozila, zaduzenja, zaposleni, putni nalozi, potrazivanja) za sifru u
# obuhvatu Finansija, bez dozvola i obuhvata Flote, Kadrova i Potrazivanja.
FINANSIJE_IZVESTAJI_CODES = ("finansije:mesecni_pregled", "finansije:konta", "finansije:kartica_posla")
# Uloga Finansijska analitika (od 08.10.2026.): samo Finansijski pregled, Sifre posla (sa celom karticom posla) i Banke.
FINANSIJSKA_ANALITIKA_CODES = ("finansije:dashboard", "finansije:kartica_posla", "finansije:bank_list",
                               "finansije:bank_detail")


def sync_finance_permissions():
    """Register finance access without modifying assignments in other applications."""
    from finansije import urls as finansije_urls

    codes = (collect_url_pattern_names(finansije_urls.urlpatterns, prefix="finansije") + ["finansije:view_all"]
             + list(FINANSIJE_IZVESTAJI_CODES))
    finance_role, _ = Role.objects.get_or_create(
        slug="finansije", defaults={"name": "Finansijska analitika", "description": "Finansijski izveštaji za dodeljene centre."},
    )
    management, _ = Role.objects.get_or_create(name="Uprava", slug="uprava")
    for code in codes:
        permission, _ = PermissionCode.objects.get_or_create(code=code)
        RolePermission.objects.get_or_create(role=management, permission=permission)
        if code in FINANSIJSKA_ANALITIKA_CODES:
            RolePermission.objects.get_or_create(role=finance_role, permission=permission)
    # Ostale dozvole Finansija se skidaju sa uloge (Knjizenja, izvoz, ...); dozvole drugih modula ostaju.
    RolePermission.objects.filter(role=finance_role, permission__code__startswith="finansije:").exclude(
        permission__code__in=FINANSIJSKA_ANALITIKA_CODES).delete()
    return codes


def collect_permission_codes():
    from hr import urls as hr_urls
    from finansije import urls as finansije_urls
    codes = set(collect_fleet_permission_codes())
    codes.update(collect_url_pattern_names(hr_urls.urlpatterns, prefix="hr"))
    codes.add('hr:evaluation_view_all')
    codes.add('hr:resenje_view_all')
    codes.add('hr:kadrovi_manage')
    codes.add('hr:analitika_view_all')
    codes.update(collect_naplata_permission_codes())
    codes.update(collect_nabavka_permission_codes())
    codes.update(collect_menice_permission_codes())
    codes.update(collect_isplate_permission_codes())
    codes.update(collect_ugovori_permission_codes())
    codes.update(collect_pravna_permission_codes())
    codes.update(collect_mobilni_permission_codes())
    codes.update(collect_organizacija_permission_codes())
    codes.update(collect_arhiva_permission_codes())
    codes.update(collect_knjizenje_permission_codes())
    from dokumentacija_sm.dozvole import kodovi_modula as dokumentacija_sm_codes
    codes.update(dokumentacija_sm_codes())
    codes.update(collect_url_pattern_names(finansije_urls.urlpatterns, prefix="finansije"))
    codes.add("finansije:view_all")
    codes.update(FINANSIJE_IZVESTAJI_CODES)
    from potrazivanja.permissions import PERMISSIONS
    codes.update(f"potrazivanja:{code}" for code in PERMISSIONS)
    return sorted(codes)


# Pravna služba vidi analitiku zaposlenih cele firme (od 06.10.2026.) i statistiku rodne ravnopravnosti (07.10.2026.).
# Od 06.11.2026. i unos članova organa za tačku 14 (`hr:rodna_organi`).
PRAVNA_KADROVI_CODES = {'hr:analitika', 'hr:analitika_view_all', 'hr:rodna_ravnopravnost', 'hr:rodna_organi'}

# Rukovodilac (od 08.10.2026.): samo citanje Finansija, vozila, putnih naloga, zaposlenih i Potrazivanja.
# Obuhvat nije u ulozi — daje ga odobrena dodela na cvor rukovodioca (Organizacija → Dodele uloga).
# Bez `view_all`, sinhronizacija, izmena, banaka i SEF-a (cela firma) i zajednickih troskova (samo cela firma).
RUKOVODILAC_CODES = (
    "finansije:dashboard", "finansije:report", "finansije:vizuelni_pregled", "finansije:jobs_data",
    "finansije:job_card", "finansije:job_table", "finansije:ledger", "finansije:export",
    "finansije:mesecni_pregled", "finansije:konta",
    "dashboard", "vehicle_list", "vehicle_data", "vehicle_detail", "vehicle_assessment_detail",
    "fleet_analytics", "center_statistics",
    "putninalog_list", "putninalog_data", "putninalog_detail", "putninalog_print", "putninalog_print_list",
    "putninalog_foreign_print",
    "employee_list", "employee_detail", "hr:pregled", "hr:analitika",
    "potrazivanja:dashboard", "potrazivanja:table_data", "potrazivanja:partner_detail", "potrazivanja:export",
    "potrazivanja:print",
)


# Radne liste (od 09.10.2026.): pregled radnih lista meseca, otvaranje tuđe liste, štampa, odobravanje, vraćanje u
# pripremu i CSV za obračun zarada. Obuhvat (koje radnike vidi) daje dodela uloge — npr. cela firma.
RADNE_LISTE_CODES = (
    "hr:radne_liste", "hr:employee_work_time_sheet", "hr:work_time_sheet_print", "hr:work_time_sheet_attendance_print",
    "hr:work_time_sheet_prilog", "hr:work_time_sheet_csv", "hr:work_time_sheets_csv", "hr:work_time_sheet_odobri",
    "hr:work_time_sheet_vrati",
)


def sync_radne_liste_role():
    """Uloga Radne liste; dozvole se samo dopunjuju."""
    role, _ = Role.objects.get_or_create(
        slug="radne-liste",
        defaults={"name": "Radne liste", "is_active": True,
                  "description": "Pregled, odobravanje i CSV za obračun zarada iz radnih lista, za obuhvat iz dodele uloge."},
    )
    if not role.is_active:
        role.is_active = True
        role.save(update_fields=["is_active"])
    for code in RADNE_LISTE_CODES:
        permission, _ = PermissionCode.objects.get_or_create(code=code)
        RolePermission.objects.get_or_create(role=role, permission=permission)
    return role


# Popunjavanje radnih lista (od 02.12.2026.): Kadrovi → Popuni za drugog radnu listu. Spisak zaposlenih iz obuhvata
# dodele (centar, jedinica ili cela firma) i njihova radna lista — popunjavanje, predaja, štampa i prilozi; bez
# odobravanja, vraćanja i CSV-a. Obuhvat je samo iz dodela ove uloge (`hr.access.zaposleni_za_popunjavanje`).
POPUNJAVANJE_RADNIH_LISTA_CODES = ("hr:popuni_za_drugog", "hr:popuni_za_drugog_lista")


def sync_popunjavanje_radnih_lista_role():
    """Uloga Popunjavanje radnih lista; dozvole se samo dopunjuju."""
    role, _ = Role.objects.get_or_create(
        slug="popunjavanje-radnih-lista",
        defaults={"name": "Popunjavanje radnih lista", "is_active": True,
                  "description": "Popunjavanje, predaja i štampa radnih lista drugih zaposlenih, za obuhvat iz dodele uloge."},
    )
    if not role.is_active:
        role.is_active = True
        role.save(update_fields=["is_active"])
    for code in POPUNJAVANJE_RADNIH_LISTA_CODES:
        permission, _ = PermissionCode.objects.get_or_create(code=code)
        RolePermission.objects.get_or_create(role=role, permission=permission)
    return role


# Bolovanja (od 02.11.2026.): pregled bolovanja; od 01.12.2026. i uvoz iz RFZO. Obuhvat pregleda daje dodela uloge.
BOLOVANJA_CODES = ("hr:sick_leave_list", "hr:sick_leave_import")


def sync_bolovanja_role():
    """Uloga Bolovanja; dozvole se samo dopunjuju."""
    role, _ = Role.objects.get_or_create(
        slug="bolovanja",
        defaults={"name": "Bolovanja", "is_active": True,
                  "description": "Pregled bolovanja i uvoz iz RFZO, za obuhvat iz dodele uloge."},
    )
    if not role.is_active:
        role.is_active = True
        role.save(update_fields=["is_active"])
    for code in BOLOVANJA_CODES:
        permission, _ = PermissionCode.objects.get_or_create(code=code)
        RolePermission.objects.get_or_create(role=role, permission=permission)
    return role


def sync_rukovodilac_role():
    """Uloga Rukovodilac; dozvole se samo dopunjuju, kao kod Sekretarijata."""
    role, _ = Role.objects.get_or_create(
        slug="rukovodilac",
        defaults={
            "name": "Rukovodilac",
            "description": "Pregled Finansija, vozila, putnih naloga, zaposlenih i Potraživanja za čvor iz dodele uloge.",
            "is_active": True,
        },
    )
    if not role.is_active:
        role.is_active = True
        role.save(update_fields=["is_active"])
    for code in RUKOVODILAC_CODES:
        permission, _ = PermissionCode.objects.get_or_create(code=code)
        RolePermission.objects.get_or_create(role=role, permission=permission)
    return role


@transaction.atomic
def sync_pravna_resenja_permissions():
    """Dopunjava samo Pravnu službu i rešenja, bez brisanja postojećih dozvola."""
    from hr.permissions import RESENJA_ADMIN_CODES, collect_resenja_permission_codes

    pravna_codes = set(collect_pravna_permission_codes())
    resenja_codes = set(collect_resenja_permission_codes())
    operational_codes = resenja_codes - RESENJA_ADMIN_CODES
    assignments = (
        ('uprava', 'Uprava', pravna_codes | resenja_codes),
        ('pravna', 'Pravna sluzba', pravna_codes | PRAVNA_KADROVI_CODES),
        ('sekretarijat', 'Sekretarijat', operational_codes),
    )
    permissions = {}
    created = 0
    for code in sorted(pravna_codes | resenja_codes | PRAVNA_KADROVI_CODES):
        permission, is_new = PermissionCode.objects.get_or_create(code=code)
        permissions[code] = permission
        created += is_new
    grants = {}
    for slug, name, codes in assignments:
        role, _ = Role.objects.get_or_create(slug=slug, defaults={'name': name})
        added = 0
        for code in sorted(codes):
            _, is_new = RolePermission.objects.get_or_create(role=role, permission=permissions[code])
            added += is_new
        grants[slug] = added
    kadrovi = sync_kadrovi_permissions()
    grants['kadrovi'] = kadrovi['granted']
    return {'created': created + kadrovi['created'], 'grants': grants}


@transaction.atomic
def sync_kadrovi_permissions():
    """Jedna uloga za ceo modul; čuva članstvo i ranije dodatne dozvole."""
    from hr.permissions import collect_kadrovi_permission_codes

    old = Role.objects.filter(slug='kadrovik-resenja').first()
    role = Role.objects.filter(slug='kadrovi').first() or Role.objects.filter(name='Kadrovi').first()
    if role is None:
        role = old or Role(name='Kadrovi', slug='kadrovi')
    role.name = 'Kadrovi'
    role.slug = 'kadrovi'
    role.description = 'Ceo modul Kadrovi: zaposleni, radne liste, odmori, bolovanja, ocenjivanje, rešenja i šifarnici. Podaci prema dodeljenom obuhvatu.'
    role.save()
    merged_users = 0
    if old and old.pk != role.pk:
        for user in old.users.all():
            user.roles.add(role)
            merged_users += 1
        role.permissions.add(*old.permissions.all())
        old.delete()
    created = granted = 0
    for code in collect_kadrovi_permission_codes():
        permission, is_new = PermissionCode.objects.get_or_create(code=code)
        created += is_new
        _, is_new = RolePermission.objects.get_or_create(role=role, permission=permission)
        granted += is_new
    return {'created': created, 'granted': granted, 'merged_users': merged_users, 'role': role}


def sync_permission_codes():
    codes = collect_permission_codes()
    created = 0

    for code in codes:
        _, was_created = PermissionCode.objects.get_or_create(code=code)
        if was_created:
            created += 1

    role, _ = Role.objects.get_or_create(name="Uprava", slug="uprava")
    for perm in PermissionCode.objects.all():
        RolePermission.objects.get_or_create(role=role, permission=perm)

    sync_finance_permissions()

    nabavka_codes = collect_nabavka_permission_codes()
    nabavka_role, _ = Role.objects.get_or_create(
        name="Nabavka",
        slug="nabavka",
        defaults={"description": "Pristup svim funkcijama aplikacije nabavka."},
    )
    RolePermission.objects.filter(role=nabavka_role).exclude(
        permission__code__in=nabavka_codes
    ).delete()
    for perm in PermissionCode.objects.filter(code__in=nabavka_codes):
        RolePermission.objects.get_or_create(role=nabavka_role, permission=perm)

    menice_codes = collect_menice_permission_codes()
    menice_role, _ = Role.objects.get_or_create(
        name="Menice",
        slug="menice",
        defaults={"description": "Pristup samo aplikaciji menice."},
    )
    RolePermission.objects.filter(role=menice_role).exclude(
        permission__code__in=menice_codes
    ).delete()
    for perm in PermissionCode.objects.filter(code__in=menice_codes):
        RolePermission.objects.get_or_create(role=menice_role, permission=perm)

    # Modul Knjiženje (od 07.10.2026.): uloga Knjiženje dobija samo njegove kodove i (od 08.10.2026.) izveštaje
    # o gorivu iz Flote (meni Knjiženja). Isplate račune samo šalju.
    from knjizenje.gorivo import KODOVI as knjizenje_gorivo_codes
    knjizenje_codes = collect_knjizenje_permission_codes() + list(knjizenje_gorivo_codes)
    knjizenje_role, _ = Role.objects.get_or_create(
        slug="knjizenje",
        defaults={"name": "Knjiženje", "description": "Modul Knjiženje: knjiženje fiskalnih računa koje šalju Isplate."},
    )
    RolePermission.objects.filter(role=knjizenje_role).exclude(permission__code__in=knjizenje_codes).delete()
    for perm in PermissionCode.objects.filter(code__in=knjizenje_codes):
        RolePermission.objects.get_or_create(role=knjizenje_role, permission=perm)

    # Dokumentacija SM (plan 3.13a): urednik (Služba za SM IMS) dobija sve kodove modula; čitanje ima uloga Zaposleni.
    from dokumentacija_sm import dozvole as dokumentacija_sm_dozvole
    dsm_codes = dokumentacija_sm_dozvole.kodovi_modula()
    dsm_role, _ = Role.objects.get_or_create(
        slug=dokumentacija_sm_dozvole.UREDNIK_SLUG,
        defaults={"name": dokumentacija_sm_dozvole.UREDNIK_NAZIV,
                  "description": "Dokumentacija SM: dokumenti, izdanja, objava, povlačenje i izvoz IZ 004 i IZ 006."},
    )
    RolePermission.objects.filter(role=dsm_role).exclude(permission__code__in=dsm_codes).delete()
    for perm in PermissionCode.objects.filter(code__in=dsm_codes):
        RolePermission.objects.get_or_create(role=dsm_role, permission=perm)

    # Arhiva (O-11): delovodnik menja samo arhivska služba — uloga arhivista dobija sve kodove modula.
    from arhiva import dozvole as arhiva_dozvole
    arhiva_codes = arhiva_dozvole.kodovi_arhiviste()
    arhiva_role, _ = Role.objects.get_or_create(
        slug=arhiva_dozvole.ARHIVISTA_SLUG,
        defaults={"name": arhiva_dozvole.ARHIVISTA_NAZIV,
                  "description": "Arhiva: knjige dokumenata, zavođenje, izmena, podbroj, fajlovi, storno, nova knjiga, "
                                 "potpis i slanje, arhivska knjiga i lista kategorija (O-11: delovodnik menja samo "
                                 "arhivska služba)."},
    )
    RolePermission.objects.filter(role=arhiva_role).exclude(permission__code__in=arhiva_codes).delete()
    for perm in PermissionCode.objects.filter(code__in=arhiva_codes):
        RolePermission.objects.get_or_create(role=arhiva_role, permission=perm)

    isplate_codes = collect_isplate_permission_codes()
    blagajna_role, _ = Role.objects.get_or_create(
        name="Blagajna",
        slug="blagajna",
        defaults={"description": "Pristup svim funkcijama aplikacije isplate."},
    )
    RolePermission.objects.filter(role=blagajna_role).exclude(
        permission__code__in=isplate_codes
    ).delete()
    for perm in PermissionCode.objects.filter(code__in=isplate_codes):
        RolePermission.objects.get_or_create(role=blagajna_role, permission=perm)

    ugovori_codes = collect_ugovori_permission_codes()
    pravna_role, _ = Role.objects.get_or_create(
        slug="pravna",
        defaults={
            "name": "Pravna sluzba",
            "description": "Pristup funkcijama pravne sluzbe i aplikaciji ugovori.",
            "is_active": True,
        },
    )
    if not pravna_role.is_active:
        pravna_role.is_active = True
        pravna_role.save(update_fields=["is_active"])
    pravna_codes = list(ugovori_codes) + collect_pravna_permission_codes() + sorted(PRAVNA_KADROVI_CODES)
    for perm in PermissionCode.objects.filter(code__in=pravna_codes):
        RolePermission.objects.get_or_create(role=pravna_role, permission=perm)

    mobilni_codes = collect_mobilni_permission_codes()
    mobilni_role, _ = Role.objects.get_or_create(
        slug="mobilni",
        defaults={
            "name": "Mobilni",
            "description": "Pristup svim funkcijama aplikacije mobilni telefoni.",
            "is_active": True,
        },
    )
    mobilni_role_changes = []
    if mobilni_role.name != "Mobilni":
        mobilni_role.name = "Mobilni"
        mobilni_role_changes.append("name")
    if not mobilni_role.is_active:
        mobilni_role.is_active = True
        mobilni_role_changes.append("is_active")
    if mobilni_role_changes:
        mobilni_role.save(update_fields=mobilni_role_changes)
    RolePermission.objects.filter(role=mobilni_role).exclude(
        permission__code__in=mobilni_codes
    ).delete()
    for perm in PermissionCode.objects.filter(code__in=mobilni_codes):
        RolePermission.objects.get_or_create(role=mobilni_role, permission=perm)

    pregled_naplate_codes = [
        "naplata:lista_dugovanja",
        "naplata:lista_dugovanja_po_bucketima",
        "naplata:lista_avans_klijenti",
        "naplata:detalji_partner",
        "naplata:izvestaj_po_siframa_posla",
        "naplata:neodobrene_if_izvestaj",
        "naplata:lista_tuzenih",
        "naplata:lista_kontakata",
        "naplata:lista_napomena",
        "naplata:lista_opomena",
        "naplata:lista_poziva",
        "naplata:lista_pozivnih_pisma",
        "naplata:lista_tuzbi",
        "pravna:cases_list",
        "pravna:izvestaj",
        "pravna:izvestaj_excel",
        "pravna:detalj",
        "naplata:export_dugovanja_excel",
        "naplata:export_neodobrene_if_excel",
        "naplata:export_partner_baketi_excel",
        "naplata:export_utuzene_fakture",
        "naplata:export_opomene_fakture",
        "naplata:export_baket_90_excel",
        "naplata:export_baket_60_excel",
    ]
    pregled_naplate_role, _ = Role.objects.get_or_create(
        slug="pregled-naplate",
        defaults={
            "name": "Pregled naplate",
            "description": "Pregled lista, detalja i Excel izvoza u aplikaciji naplate, bez izmena i provere.",
            "is_active": True,
        },
    )
    role_changes = []
    if pregled_naplate_role.name != "Pregled naplate":
        pregled_naplate_role.name = "Pregled naplate"
        role_changes.append("name")
    if not pregled_naplate_role.is_active:
        pregled_naplate_role.is_active = True
        role_changes.append("is_active")
    if role_changes:
        pregled_naplate_role.save(update_fields=role_changes)
    RolePermission.objects.filter(role=pregled_naplate_role).exclude(
        permission__code__in=pregled_naplate_codes
    ).delete()
    for perm in PermissionCode.objects.filter(code__in=pregled_naplate_codes):
        RolePermission.objects.get_or_create(role=pregled_naplate_role, permission=perm)

    zahtev_codes = [
        "nabavka:dashboard",
        "nabavka:case_list",
        "nabavka:case_data",
        "nabavka:case_create",
        "nabavka:case_detail",
        "nabavka:case_print",
        "nabavka:case_material_requisition_print",
        "nabavka:item_create",
        "nabavka:item_delete",
    ]
    zahtev_role, _ = Role.objects.get_or_create(
        name="Zahtev",
        slug="zahtev",
        defaults={"description": "Kreiranje zahteva sa stavkama i stampa, bez komercijalne obrade."},
    )
    RolePermission.objects.filter(role=zahtev_role).exclude(
        permission__code__in=zahtev_codes
    ).delete()
    for perm in PermissionCode.objects.filter(code__in=zahtev_codes):
        RolePermission.objects.get_or_create(role=zahtev_role, permission=perm)

    sekretarijat_codes = [
        "employee_list",
        "employee_sync",
        "putninalog_create",
        "putninalog_detail",
        "putninalog_foreign_print",
        "putninalog_print",
        "putninalog_print_list",
        "putninalog_storniraj",
        "putninalog_update",
    ]
    sekretarijat_role, _ = Role.objects.get_or_create(
        slug="sekretarijat",
        defaults={
            "name": "Sekretarijat",
            "description": "Pristup funkcijama sekretarijata.",
            "is_active": True,
        },
    )
    if sekretarijat_role.name != "Sekretarijat" or not sekretarijat_role.is_active:
        sekretarijat_role.name = "Sekretarijat"
        sekretarijat_role.is_active = True
        sekretarijat_role.save(update_fields=["name", "is_active"])
    for perm in PermissionCode.objects.filter(code__in=sekretarijat_codes):
        RolePermission.objects.get_or_create(role=sekretarijat_role, permission=perm)
    RolePermission.objects.filter(
        role=sekretarijat_role,
        permission__code__in=mobilni_codes,
    ).delete()

    zaposleni_codes = [
        "vehicle_travel_order_list",
        "vehicle_travel_order_data",
        "vehicle_travel_order_create",
        "vehicle_travel_order_detail",
        "vehicle_travel_order_fuel_report",
        "vehicle_travel_order_print_open",
        "vehicle_travel_order_request",
    ]
    # Zahtev za sebe u Kadrovima; obuhvat ostaje sopstveni (hr.access.DOZVOLE_ZAHTEVA_ZA_SEBE).
    from hr.access import DOZVOLE_ZAHTEVA_ZA_SEBE
    zaposleni_codes += sorted(DOZVOLE_ZAHTEVA_ZA_SEBE)
    # Dokumentacija SM: svaki zaposleni čita važeća izdanja (plan 3.13a).
    from dokumentacija_sm.dozvole import CITANJE as dokumentacija_sm_citanje
    zaposleni_codes += list(dokumentacija_sm_citanje)
    zaposleni_role, _ = Role.objects.get_or_create(
        slug="zaposleni",
        defaults={
            "name": "Zaposleni",
            "description": "Pristup sopstvenom profilu i otvaranju zaduzenja vozila.",
            "is_active": True,
        },
    )
    if zaposleni_role.name != "Zaposleni" or not zaposleni_role.is_active:
        zaposleni_role.name = "Zaposleni"
        zaposleni_role.is_active = True
        zaposleni_role.save(update_fields=["name", "is_active"])
    for perm in PermissionCode.objects.filter(code__in=zaposleni_codes):
        RolePermission.objects.get_or_create(role=zaposleni_role, permission=perm)
    RolePermission.objects.filter(
        role=zaposleni_role,
        permission__code="vehicle_travel_order_update",
    ).delete()
    rukovodilac_role = sync_rukovodilac_role()
    radne_liste_role = sync_radne_liste_role()
    sync_bolovanja_role()
    sync_popunjavanje_radnih_lista_role()

    sekretarijat_group_users_synced = 0
    sekretarijat_group = Group.objects.filter(name__iexact="Sekretarijat").first()
    if sekretarijat_group:
        for user in sekretarijat_group.user_set.all():
            user.roles.add(sekretarijat_role)
            sekretarijat_group_users_synced += 1

    zaposleni_group_users_synced = 0
    zaposleni_group = Group.objects.filter(name__iexact="Zaposleni").first()
    if zaposleni_group:
        for user in zaposleni_group.user_set.all():
            user.roles.add(zaposleni_role)
            zaposleni_group_users_synced += 1

    pregled_naplate_group_users_synced = 0
    pregled_naplate_group = Group.objects.filter(name__iexact="Pregled naplate").first()
    if pregled_naplate_group:
        for user in pregled_naplate_group.user_set.all():
            user.roles.add(pregled_naplate_role)
            pregled_naplate_group_users_synced += 1

    # Preserve equivalent grants in the independent collections namespace after
    # the standard role reconciliation above. This does not change Naplata grants.
    from potrazivanja.permissions import configure_permissions
    configure_permissions()
    # Nove rute Flote zadrzavaju obuhvat postojece dozvole od koje su izvedene.
    # Bez ovoga bi ekrani koji su ranije bili dostupni svakom prijavljenom korisniku
    # (analitika) ili po pripadnosti centru (statistika centra) ostali zakljucani.
    for source_code, target_codes in {
        'vehicle_update': ('vehicle_analysis_settings', 'vehicle_assessment_create'),
        'vehicle_detail': ('vehicle_assessment_detail', 'fleet_analytics', 'center_statistics'),
        'lease_update': ('lease_interest_update',),
    }.items():
        role_ids = list(RolePermission.objects.filter(permission__code=source_code).values_list('role_id', flat=True))
        for target_code in target_codes:
            target, _ = PermissionCode.objects.get_or_create(code=target_code)
            for role_id in role_ids:
                RolePermission.objects.get_or_create(role_id=role_id, permission=target)
    pravna_resenja_result = sync_pravna_resenja_permissions()
    # Dokumentaciju SM čitaju svi (07.12.2026.): kodovi čitanja idu SVAKOJ aktivnoj ulozi, ne samo Zaposlenima —
    # i Sekretarijat, Pravna, Nabavka… bez uloge Zaposleni. Na kraju, posle usklađivanja koja uloge svode na tačan skup.
    from dokumentacija_sm.dozvole import CITANJE as dokumentacija_sm_citanje_svi
    dsm_citanje = list(PermissionCode.objects.filter(code__in=dokumentacija_sm_citanje_svi))
    # Izuzete su uloge koje su namerno tačan skup kodova svog modula (Rukovodilac, Knjiženje — čuvaju ih testovi);
    # njihovi korisnici imaju i ulogu Zaposleni.
    for aktivna_uloga in Role.objects.filter(is_active=True).exclude(slug__in=("rukovodilac", "knjizenje")):
        for perm in dsm_citanje:
            RolePermission.objects.get_or_create(role=aktivna_uloga, permission=perm)
    return {
        "synced": len(codes),
        "created": created,
        "role": role,
        "nabavka_role": nabavka_role,
        "menice_role": menice_role,
        "blagajna_role": blagajna_role,
        "pravna_role": pravna_role,
        "mobilni_role": mobilni_role,
        "pregled_naplate_role": pregled_naplate_role,
        "zahtev_role": zahtev_role,
        "sekretarijat_role": sekretarijat_role,
        "zaposleni_role": zaposleni_role,
        "rukovodilac_role": rukovodilac_role,
        "radne_liste_role": radne_liste_role,
        "sekretarijat_group_users_synced": sekretarijat_group_users_synced,
        "zaposleni_group_users_synced": zaposleni_group_users_synced,
        "pregled_naplate_group_users_synced": pregled_naplate_group_users_synced,
        "pravna_resenja_grants": pravna_resenja_result['grants'],
    }
