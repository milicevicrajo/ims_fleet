# 3.11. Arhiva — pisarnica i delovodnik

> **Za koga je ovo poglavlje:** arhivska služba, pisarnica i programeri.
> Status tvrdnji: **[P]** potvrđeno kodom, **[Z]** zaključeno, **[N]** nepotvrđeno.
> **Važeći plan** celog modula (overa, čuvanje, izlučivanje): [3.11a. Arhiva — plan implementacije](03-11-arhiva-plan.md).
> Važeći interni akt: Pravilnik o načinu evidentiranja, klasifikovanja, arhiviranja i čuvanja arhivske građe i
> dokumentarnog materijala (br. 20-16153 od 07.12.2021, izmena 24.02.2023) — poređenje sa planom u odeljku 4.5 plana.

---

## 1. Šta postoji (od 01.10.2026.) [P]

Prvi deo plana, **faza 1**: šifarnik Liste kategorija i delovodnik sa pisarnicom. Modul radi
**uporedo** sa sadašnjim načinom vođenja delovodnika (programa za delovodnik nema), kao probni rad.
Elektronski delovodnik počinje 01.01.2028. (pomereno sa 01.01.2027, revizija plana 26.11.2026.) od broja 1, bez uvoza ranijih godina (plan, odeljak 12; O-2 zatvoreno
05.10.2026.).

> **Revizija 08.12.2026. (predlog, plan odeljak 1.00):** delovodnik se vodi u programu Kancelarko (2025: 16.243 upisa,
> 2026: 14.874 do 08.12.), pa O-2 nije tačno. Predlog je da Arhiva zameni Kancelarko po njegovom uzoru, uz uvoz
> delovodnika 2025. i 2026., i da se pređe kada budu gotovi zavođenje, potpisivanje i slanje.
>
> **Faza K1 (kod 08.12.2026.):** Knjige dokumenata i Pregled knjige po uzoru na Kancelarko, uvoz iz Kancelarka i izvoz
> u Excel u istom obliku (odeljak 5). **Delovodnik 2025. i 2026. uvezen u IMS_ERP 08.12.2026.**

| Ekran | Adresa | Šta radi |
|---|---|---|
| **Pisarnica** | `/arhiva/pisarnica/` | Brzi unos ulazne, izlazne i interne pošte. Posle upisa forma ostaje otvorena sa istim smerom i OJ, a broj se prikazuje u poruci i u spisku današnjih upisa. |
| **Knjige dokumenata** | `/arhiva/` | Kao u Kancelarku: jedna knjiga delovodnika po godini — broj upisa, poslednji i sledeći broj, status (otvorena, zaključena, uvezena iz Kancelarka). Stara adresa `?godina=2026` vodi u knjigu te godine. |
| **Pregled knjige** | `/arhiva/knjige/<id>/` | Kolone kao u Kancelarku: Broj – Podbroj, Predmet, Datum zavođenja u knjigu dokumenata, Organizaciona jedinica, Prijem dokumenta/Firma, Slanje dokumenta/Firma, Akcije. Okvir „Uključeno je automatsko dodeljivanje brojeva. Sledeći broj: N” (uvezena knjiga: „samo za čitanje”). Filteri: pretraga, datum od–do, OJ, prijem/slanje; 10/25/50/100 po strani. **Izvoz u Excel** (`?izvoz=xlsx`) ima list, kolone i vrednosti izvoza iz Kancelarka, uz primenjene filtere. Dugme „Zavedi dokument u knjigu dokumenata” samo u otvorenoj knjizi tekuće godine. |
| Detalj predmeta | `/arhiva/predmeti/<id>/` | Podaci iz delovodnika, akti sa podbrojevima, novi akt, storno |
| **Lista kategorija** | `/arhiva/kategorije/` | Šifarnik sa rokovima čuvanja, po verziji. Filteri po grupi i vrsti roka. Duplikati su označeni i ne nude se pri izboru. |

Dozvole su imena ruta (`arhiva:delovodnik`, `arhiva:pisarnica`, `arhiva:predmet_detail`,
`arhiva:akt_add`, `arhiva:predmet_storniraj`, `arhiva:kategorije`). Pregled knjige (`arhiva:knjiga`) traži
dozvolu `arhiva:delovodnik`, pa nova dozvola ne mora da se dodeljuje. Postaju stvarne posle
`manage.py sync_permission_codes`, a Uprava ih dobija automatski.

---

## 2. Delovodni broj [P]

| Pravilo | Kako radi |
|---|---|
| Ko daje broj | Samo `arhiva/services/delovodnik.py: zavedi()`. Forma samo prikuplja podatke. |
| Format | Iz podešavanja: `ARHIVA_FORMAT_BROJA = "{centar}-{broj}"`, `ARHIVA_FORMAT_PODBROJA = "{osnovni}/{podbroj}"` (`ims_erp/settings/base.py`). Podrazumevano `43-15238` i `43-15238/2`, kao brojevi zahteva u Kadrovima. **Odlučeno 05.10.2026. (plan, O-1): ide postojeći način brojanja** — jedan niz osnovnih brojeva za ceo Institut po godini, uz oznaku OJ; nema niza po OJ. |
| Niz | Jedan niz za ceo Institut, za kalendarsku godinu (`EvidencionaKnjiga` + `BrojacKnjige`). Nova godina počinje od 1. |
| Izbor OJ u pisarnici | Grupisan po centrima: „ceo centar”, pa njegove OJ. Naziv OJ je naziv iz registra, a kada ga registar nema, isti **predlog naziva kao u stablu organizacije** (`organizacija.services.tree.predlog_naziva_jedinice`), pa naziv iz kadrovske evidencije, pa „bez naziva u registru” (`arhiva/oj.py`). U registar se ništa ne upisuje. Naučni projekti (`3-…`) se ne nude. |
| Centar u broju | Oznaka centra glavne OJ predmeta, iz registra organizacije: centar daje svoju šifru, OJ šifru nadređenog centra. Na šifru posla se ne zavodi. Oznaka se pamti na predmetu (`oznaka_centra`). |
| Istovremeni upis | Red brojača se zaključava (`select_for_update`, na SQL Serveru UPDLOCK). Unique ograničenje na (knjiga, osnovni broj) i (knjiga, delovodni broj) je druga linija zaštite. **Ne koristi se `MAX()+1`.** |
| Podbroj | Osnovni akt je podbroj 1 i nosi broj predmeta. Odgovori i dopisi su `/2`, `/3` … Predmet se zaključava dok se računa podbroj. |
| Storno | Pogrešan upis se ne briše: status „Storniran", razlog, ko i kada. Broj se ne koristi ponovo. U storniran predmet se ne upisuju novi akti. |
| Zaključenje knjige | `zakljuci_knjigu()` upisuje broj upisa i službenu zabelešku. Posle toga upis nije moguć. Ekran za zaključenje još ne postoji. |
| Uvezena knjiga | Knjiga uvezena iz Kancelarka je `istorijska`: u nju se ne zavodi, ne upisuje se podbroj i ne stornira se (`zavedi`, `dodaj_podbroj`, `storniraj` odbijaju). Brojač je na poslednjem uvezenom broju, da aplikacija pri prelasku nastavi Kancelarkov niz. |
| Firma | Kao u Kancelarku, upis ima „Prijem dokumenta/Firma” i „Slanje dokumenta/Firma”. Pisarnica upisuje pošiljaoca ulaznog akta u „Prijem”, a primaoca izlaznog u „Slanje”; OJ se pamti i kao šifra (`oj_tekst`). |
| Pretraga | Polje `pretraga`: broj, predmet, firme i OJ latinicom, malim slovima, bez kvačica (`arhiva/pretraga.py`). Isto se radi sa upitom, pa „cacak”, „čačak” i „Чачак” nalaze isti upis. Svaka reč upita mora da se nađe. |

---

## 3. Obuhvat [P]

Arhiva je **na registru organizacije od prvog dana** (`PRAVA_PO_REGISTRU["arhiva"] = True`,
`arhiva/access.py`). Predmet pripada centru ili OJ, a ne šifri posla, pa se ne koristi provera
preko putanja šifara posla.

- Predmet se vidi kada mu je **glavna ili dodatna OJ** u obuhvatu odobrene dodele uloge sa nekom dozvolom
  `arhiva:`. Dodeljen centar obuhvata i sve njegove OJ.
- **Zaduženi referent** i onaj ko je predmet **zaveo** uvek ga vide.
- Pisarnica i arhivista dobijaju dodelu **cele firme**.
- `allowed_center_codes` / `allowed_centers` se ne čitaju.

U testovima je prekidač isključen (`testing.py`), a novi put se proverava sa `override_settings`.

---

## 4. Lista kategorija [P]

Uvoz: `manage.py import_lista_kategorija <fajl>` (`arhiva/services/lista.py`).

| Tema | Pravilo |
|---|---|
| Ulaz | Word `.docx` (tabela: redni broj, klasifikaciona oznaka, kategorija, rok) ili Excel sa istim kolonama, npr. očišćena lista od arhiviste. Stari `.doc` se prvo sačuva kao `.docx`. Red bez rednog broja je **grupa** i nosi klasifikacionu oznaku. |
| Rok | „Trajno", „Trajno operativno", „N godina", i „N godina" uz događaj od kog rok teče (prestanak važenja, istek zakupa, okončanje postupka…). Rok koji ne može da se izračuna (npr. „70 godina osim Trajno kod istaknutih ličnosti") dobija „određuje se pojedinačno". |
| Verzije | Svaki uvoz pravi novu verziju. Stare se ne menjaju. Aktivna (`--aktivna`) je samo jedna i samo se ona nudi pri zavođenju. |
| Duplikati | Ista stavka u istoj grupi sa istim rokom označava se kao duplikat prve i ne nudi se pri izboru. Ista stavka sa različitim rokom se ne označava, nego ide arhivisti na odluku. |
| Izveštaj | `--izvestaj sporne.xlsx` (uz `--samo-izvestaj` bez upisa u bazu). List „Sporne stavke" je poređan po važnosti: isti naziv sa različitim rokom; isti dokument sa različitim rokom (ulazni/izlazni računi 10 i 5 godina); duplikati; neobična klasifikaciona oznaka (426); nejasan rok; rok koji teče od događaja; „trajno operativno"; isti naziv u više grupa; pravopis roka. List „Sve kategorije" prikazuje kako je pročitana svaka stavka. |
| Nalaz za Listu od 10.03.2023. | 454 kategorije u 23 grupe, **33 sporne stavke**. Izveštaj je predat arhivskoj službi (`aRhiva-docs/Lista kategorija - sporne stavke za odluku.xlsx`). |

---

## 5. Uvoz delovodnika iz Kancelarka [P]

```powershell
.\.venv\Scripts\python.exe manage.py import_delovodnik_kancelarko "delovodnik_info 2025.xlsx" --zakljuci --dry-run
.\.venv\Scripts\python.exe manage.py import_delovodnik_kancelarko "delovodnik_info 2026.xlsx" --provera
```

Ulaz je izvoz knjige iz Kancelarka (Knjige dokumenata → izvoz u Excel, `delovodnik_info.xlsx`, list „Worksheet”,
7 kolona). Servis: `arhiva/services/kancelarko.py`.

| Pravilo | Kako radi |
|---|---|
| Knjiga | Po godini iz datuma. Svi upisi u fajlu moraju biti iz iste godine. Uvezena knjiga je `istorijska` (samo za čitanje). |
| Ponovni uvoz | Upis se prepoznaje po broju: novi se dodaju, promenjeni menjaju (i osnovni akt), **ništa se ne briše**. Tekst ostaje kako je upisan (ćirilica). Tekuća godina se uvozi ponovo do prelaska. |
| Odbija | zaključenu knjigu; knjigu u koju je već zavođeno u aplikaciji (dva niza brojeva bi se pomešala); pogrešno zaglavlje; broj koji se ponavlja; datum koji nije `dd.mm.gggg`. |
| Smer | „Slanje” popunjeno → izlazni; inače „Prijem” sa nazivom firme → ulazni; inače (prazno ili broj OJ u „Prijemu”) → interni. Oba polja ostaju kako su upisana. |
| OJ | Šifra koja postoji u registru kao centar ili OJ (važeća verzija, jedinstvena) vezuje se za registar i ulazi u obuhvat. Kancelarko poslovni i naučni blok vodi kao `20` i `30`, a registar kao centre `2` i `3`: oni se vezuju za te centre (`OZNAKA_CENTRA_IZ_KNJIZENJA`, odlučeno 08.12.2026.), a oznaka i broj ostaju kako su upisani. Broj je `OJ-broj` (`43-14875`) kad je OJ broj, inače samo broj. Nepravilne vrednosti (`41/43`, `43ПЦ`, prazno) i šifre kojih nema u registru ostaju kao tekst, bez veze, i idu u izveštaj. Upis bez veze sa registrom vide samo korisnici sa dodelom cele firme. |
| Prazan red | Broj bez ijednog podatka (2025, broj 5361) uvozi se kao prazan upis, da niz ostane ceo. Datum je od prethodnog upisa; izvoz ga vraća prazan. |
| Opcije | `--dry-run` (samo izveštaj, ništa se ne upisuje), `--zakljuci` (prethodna godina; službena zabeleška o uvozu), `--korisnik`, `--provera` (posle uvoza poredi izvoz iz aplikacije sa ulaznim fajlom). |
| Uvoz 08.12.2026. (IMS_ERP) | 2025: 16.243 upisa, knjiga zaključena; 2026: 14.874 upisa (do broja 14.874), uvezena, ponovo se uvozi do prelaska. Izvoz iz aplikacije je **isti** kao izvoz iz Kancelarka za obe godine (`--provera`). Za registar je vezano 16.110 i 14.686 upisa; bez veze ostaju nepravilne i prazne OJ (22 i 19) i šifre kojih nema u registru: `2090` (80 i 143), `120` (29 i 26), `7` (1). Uvoz traje oko 2 s, ponovni oko 1 s. |

## 6. Šta još ne postoji

Zavođenje po uzoru na Kancelarko (K2: Zavedi dokument, Adresar, fajlovi, štampa), arhivska knjiga (K3),
potpisivanje i slanje (K4), dostavne knjige i potvrda prijema, Moji predmeti, završetak predmeta sa obaveznom
kategorijom, otprema (P-3), veze sa dokumentima drugih modula, prelazak brojača zahteva iz Kadrova na arhivu,
elektronska overa, izlučivanje i ekran za zaključenje knjige. Redosled je u planu (odeljak 1.00, faze K1–K4).

---

## 7. Fajlovi

| Šta | Gde |
|---|---|
| Modeli | `arhiva/models.py`: `VerzijaListe`, `GrupaKategorija`, `Kategorija`, `EvidencionaKnjiga`, `BrojacKnjige`, `Predmet`, `Akt` (tabele `arhiva_*`) |
| Broj, podbroj, storno, zaključenje | `arhiva/services/delovodnik.py` |
| Uvoz iz Kancelarka i izvoz u istom obliku | `arhiva/services/kancelarko.py`, komanda `import_delovodnik_kancelarko` |
| Pretraga nezavisna od pisma | `arhiva/pretraga.py` |
| Lista: čitanje, provera, uvoz, izveštaj | `arhiva/services/lista.py`, komanda `import_lista_kategorija` |
| Obuhvat | `arhiva/access.py` |
| Ekrani | `arhiva/views.py`, `arhiva/templates/arhiva/`, meni `templates/sidebar_arhiva.html` |
| Testovi | `arhiva/tests.py` |
