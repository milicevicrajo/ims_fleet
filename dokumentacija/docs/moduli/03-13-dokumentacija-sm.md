# 3.13. Dokumentacija SM

> **Za koga je ovo poglavlje:** Služba za SM IMS (urednici), svi zaposleni (čitaoci) i programeri.
> Status tvrdnji: **[P]** potvrđeno kodom, **[Z]** zaključeno, **[N]** nepotvrđeno.
> Plan i odluke: [3.13a. Dokumentacija SM — analiza i plan](03-13-dokumentacija-sm-plan.md).

---

## 1. Šta postoji (od 07.12.2026., faza 1) [P]

Mesto gde **svi zaposleni čitaju važeću dokumentaciju sistema menadžmenta**, a Služba za SM IMS postavlja nova
izdanja i povlači stara. IMS ERP je glavno mesto dokumentacije SM (odluka D-1, 07.12.2026.); QMS LIMS 17025 zadržava
laboratorijska dokumenta.

| Ekran | Adresa | Ko | Šta radi |
|---|---|---|---|
| **Spisak** | `/dokumentacija-sm/` | svi zaposleni | važeći dokumenti po vrstama (politike, poslovnici, procedure, uputstva, BZR, obrasci, administrativni obrasci) u harmonikama — zatvorene sa brojem dokumenata, otvorene kad je uključen filter, uz „Otvori sve / Zatvori sve”; pretraga po oznaci i nazivu, oznaka „novo” (objavljeno u poslednjih 30 dana), PDF i — samo za obrasce — Word/Excel za popunjavanje |
| **Detalj dokumenta** | `/dokumentacija-sm/dokument/<id>/` | svi zaposleni | levo drvo po vrstama sa oznakama (brza navigacija: otvorena vrsta tekućeg dokumenta, označen dokument, pretraga oznake), PDF važećeg izdanja u stranici, napomena „odštampan primerak je nekontrolisana kopija”, podaci, obrasci koji proističu, istorija izmena (izdanje, datum, opis — bez starih fajlova) |
| **Šta je novo** | `/dokumentacija-sm/novo/` | svi zaposleni | izdanja objavljena i dokumenti povučeni u poslednjih 90 dana |
| Fajl | `/dokumentacija-sm/izdanje/<id>/fajl/pdf/` i `…/izvorni/` | svi zaposleni / urednik | PDF se otvara u stranici (`?preuzmi=1` preuzima), izvorni fajl se preuzima |
| Novi dokument, izmena podataka | `/dokumentacija-sm/dokument/novi/`, `…/<id>/izmena/` | urednik | oznaka (jedinstvena; politike mogu bez nje), naziv, vrsta, „proističe iz”, vlasnik, redosled |
| **Novo izdanje** | `/dokumentacija-sm/dokument/<id>/izdanje/` | urednik | nacrt: oznaka izdanja, opis izmene, PDF (obavezan), izvorni fajl; upozorenje kada isti PDF već postoji |
| **Objavi** | na detalju dokumenta | urednik | datum odobrenja i ko je odobrio; nacrt postaje važeći, dotad važeće izdanje se povlači |
| Povuci | `/dokumentacija-sm/dokument/<id>/povuci/` | urednik | dokument i važeće izdanje dobijaju status „povučen”, sa datumom i razlogom |
| Brisanje nacrta | na detalju dokumenta | urednik | samo nacrt; objavljeno izdanje se ne briše |
| **Izvoz** | `/dokumentacija-sm/izvoz/?lista=vazeci` i `?lista=izdanja` | urednik | Lista važećih dokumenata (IZ 004) i Evidencija izdanja (IZ 006) u Excel; `&format=stampa` — A4 za štampu ili PDF iz pregledača |

Zaposleni **ne vide** nacrte, povučena izdanja, povučene dokumente ni izvorne fajlove procedura i uputstava
(odluke D-4 i D-5). Za fajl koji ne sme da otvori dobija 404.

---

## 2. Pravila [P]

| Pravilo | Kako radi |
|---|---|
| Jedno važeće izdanje | Filtrirani jedinstveni indeks `dsm_jedno_vazece_izdanje`; objava ide kroz `services.objavi()` sa `select_for_update` |
| Objava | Samo nacrt sa PDF-om i datumom odobrenja. Prethodno važeće izdanje → povučeno (sa vremenom), u istoj transakciji. Objava povučenog dokumenta ga vraća u važeće |
| Nepromenljivost | Objavljeno izdanje se ne menja i ne briše; greška se ispravlja novim izdanjem |
| Fajlovi | `DOKUMENTACIJA_SM_STORAGE_ROOT` (podrazumevano `<aplikacija>/dokumentacija_sm_skladiste`), **van `MEDIA_ROOT`**: uz `DEBUG = True` se `/media/` servira bez prijave. Skladište nema javnu adresu (`url()` baca grešku). Najviše `DOKUMENTACIJA_SM_MAX_FAJL` (30 MB). PDF mora počinjati sa `%PDF-`; izvorni fajl je `.doc`, `.docx`, `.xls` ili `.xlsx` |
| Originalni naziv i SHA-256 | Pamte se za PDF i izvorni fajl (`pdf_naziv`, `sha256_pdf`, …) |
| Preuzimanje | Svaki link za preuzimanje ima `download`, a PDF u novoj kartici `target="_blank"` — inače loader iz `base.html` ostaje upaljen (test `PreuzimanjeBezLoaderaTests`) |
| Evidencija | Objava, povlačenje i brisanje nacrta upisuju se u evidenciju rada (`log_activity`); otvaranje fajlova beleži `ActivityLogMiddleware` |

---

## 3. Dozvole [P]

| Kodovi | Uloga |
|---|---|
| `dokumentacija_sm:spisak`, `:dokument`, `:fajl`, `:novo` | **Zaposleni** (dodaje ih `sync_permission_codes`) |
| svi kodovi modula + `dokumentacija_sm:sve` (nije ruta: nacrti, povučena izdanja, stari i izvorni fajlovi) | **Dokumentacija SM – urednik** (`dokumentacija-sm-urednik`) |

Uprava dobija sve automatski. Obuhvat po registru organizacije se ne koristi — dokumentacija važi za ceo Institut.
Korisnik bez uloge Zaposleni ne vidi modul. Urednici su Marija i Milica iz Službe za SM IMS (odluka D-3); ulogu
dodeljuje administrator u Administraciji → Korisnici.

---

## 4. Početni unos [P]

```powershell
.\.venv\Scripts\python.exe manage.py import_dokumentacija_sm "<fascikla paketa>" --dry-run
.\.venv\Scripts\python.exe manage.py import_dokumentacija_sm "<fascikla paketa>" --korisnik <korisničko ime>
```

Paket je u obliku paketa za QMS LIMS 17025: `manifest.json` + `pdf/` (+ `izvorni/`). Vrste: `QM-POL` → politika,
`QM-MAN` → poslovnik, `PR` → procedura, `WI` → uputstvo (`BZR …` → skraćeno uputstvo za BZR), `FR` → obrazac;
može i `vrsta_sm` sa vrednošću iz modela (npr. `administrativni`). Ostale vrste (eksterna dokumenta) se preskaču.
Komanda je ponovljiva, ne menja ručno objavljeno važeće izdanje i ne upisuje datum objave (uvezeno se ne prikazuje u
„Šta je novo”). Dokument bez važećeg izdanja i nacrta upisuje se kao povučen.

Odluka D-2: na početku se unose **važeća izdanja sa intraneta** (`podaci/Dokumentacija SM - intranet 2026-12-02`),
ne nacrti iz novog šablona. Paket za početni unos: `podaci/IMS ERP - paket dokumentacije SM (intranet) 2026-12-07`
(208 dokumenata, 375 izdanja sa istorijom iz IZ 006, izvorni Word/Excel za 131 obrazac; spisak i šta nije uneto u
`Pregled paketa.xlsx`). Administrativni obrasci sa intraneta su u paketu kao vrsta `administrativni`; IZ 083 nije
unet, jer fajl na intranetu sadrži obrazac IZ 053. Paket za QMS LIMS 17025 (`podaci/LIMS - seed dokumentacije SM 2026-12-04`) sadrži i
nova izdanja od 04.12.2026. i **nije** za početni unos u IMS ERP.

---

## 5. Isporuka

1. `manage.py migrate` (aplikacija `dokumentacija_sm`, migracija `0001`).
2. `manage.py sync_permission_codes` — kodovi ulozi Zaposleni i uloga urednika (ili noćni zadatak u 01:00).
3. Na serveru: fascikla `C:\DjangoApps\ims_fleet\dokumentacija_sm_skladiste` (pored `manage.py`; unutra `dokumenti\<id>\…`) (ili `DOKUMENTACIJA_SM_STORAGE_ROOT` u
   `.env`) — u rezervnoj kopiji zajedno sa bazom; isporuka koda je ne briše.
4. Uvoz sa `--dry-run`, pa stvarni uvoz. **Urađeno 07.12.2026.** sa razvojnog računara u bazu IMS_ERP (208 dokumenata,
   375 izdanja, `--korisnik rajo`). Fajlovi (339, oko 50 MB) su u fascikli `dokumentacija_sm_skladiste` tog projekta, a
   baza čuva relativne putanje — pri isporuci celu fasciklu prekopirati u skladište na serveru (korak 3), inače PDF-ovi
   daju 404. Uvoz se ne ponavlja na serveru.
5. Uloga urednika Mariji i Milici.

Novi Celery zadatak nije potreban.

---

## 6. Fajlovi

| Šta | Gde |
|---|---|
| Modeli i skladište | `dokumentacija_sm/models.py` |
| Pravila (objava, povlačenje, izvoz) | `dokumentacija_sm/services.py` |
| Dozvole | `dokumentacija_sm/dozvole.py`, `core/permissions.py` |
| Ekrani | `dokumentacija_sm/views.py`, `dokumentacija_sm/templates/dokumentacija_sm/`, `templates/sidebar_dokumentacija_sm.html` |
| Uvoz | `dokumentacija_sm/management/commands/import_dokumentacija_sm.py` |
| Testovi | `dokumentacija_sm/tests.py` |
