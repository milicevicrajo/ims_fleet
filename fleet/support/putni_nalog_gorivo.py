"""Dani čija točenja ulaze u obračun goriva na putnom nalogu vozila (V-23).

Dan smene je dan kada se jedan nalog vozila zatvara, a sledeći otvara. Točenje tog dana sme da bude samo na
jednom obračunu. Opšte pravilo (od 27.10.2026.): ide u nalog koji se tog dana **zatvara**. Izuzetak po vozilu
(od 30.11.2026.): za vozila iz `TOCENJE_NA_DAN_SMENE_U_NAREDNI_NALOG` ide u nalog koji se tog dana **otvara**.
"""
import datetime

from django.db.models import Q

from ..models import VehicleTravelOrder
from .vehicle import format_license_plate

# Vozila kod kojih točenje na dan smene ide u naredni obračun (nalog koji se tog dana otvara).
# Odobreno pisano 30.11.2026.: BG3380-NU (Dacia Bigster).
TOCENJE_NA_DAN_SMENE_U_NAREDNI_NALOG = frozenset({"BG3380-NU"})

DAN = datetime.timedelta(days=1)


def tocenje_na_dan_smene_u_naredni(tablica):
    return bool(tablica) and format_license_plate(tablica) in TOCENJE_NA_DAN_SMENE_U_NAREDNI_NALOG


def period_goriva(order, period_end, tablica):
    """(od, do) — prvi i poslednji dan čija točenja ulaze u obračun naloga.

    `period_end` je datum zatvaranja ili današnji dan; `tablica` je poslednja registarska oznaka vozila.
    Nalog zatvoren bez naslednika tog dana zadržava svoj poslednji dan, da nijedno točenje ne ostane van obračuna.
    """
    od, do = order.created_at, period_end
    ostali = VehicleTravelOrder.objects.filter(vehicle_id=order.vehicle_id).exclude(pk=order.pk)
    if tocenje_na_dan_smene_u_naredni(tablica):
        naslednik = ostali.filter(created_at=order.closed_at).filter(Q(created_at__gt=order.created_at) | Q(pk__gt=order.pk))
        if order.closed_at and naslednik.exists():
            do = order.closed_at - DAN
    elif ostali.filter(closed_at=od).exists():
        od = od + DAN
    return od, do
