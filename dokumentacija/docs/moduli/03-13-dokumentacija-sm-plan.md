# 3.13a. Dokumentacija SM — analiza i plan (predlog)

Datum: 07.12.2026.
Status: **Faza 1 urađena 07.12.2026.** — stanje u kodu: [3.13. Dokumentacija SM](03-13-dokumentacija-sm.md).
Odluke 07.12.2026.: D-1 da, D-2 važeća izdanja sa intraneta, D-3 Marija i Milica, D-4 ne, D-5 kao predlog; D-6 (intranet) otvoreno.
Za koga: Služba za SM IMS (odluke u odeljcima 1, 2 i 6), programeri (odeljci 3–5, 7 i 8).

---

## 0. Ukratko

Služba za SM IMS traži mesto u IMS ERP gde **svi zaposleni čitaju važeću dokumentaciju sistema menadžmenta**, a
Služba **postavlja nova izdanja i povlači stara**. To je posao koji danas rade intranet i Excel master lista.

Predlog je mali modul **Dokumentacija SM**:

- **jedan spisak** dokumenata (politike, poslovnici, procedure, uputstva, obrasci) sa važećim izdanjem;
- **svaki zaposleni** vidi važeće izdanje u PDF-u i preuzima obrasce za popunjavanje;
- **urednik** (Služba za SM IMS) postavlja nacrt novog izdanja, objavljuje ga i povlači dokument;
- objavom novog izdanja prethodno se **samo povlači**, bez ručnog rada;
- lista važećih dokumenata (IZ 004) i evidencija izdanja (IZ 006) **izvoze se iz aplikacije** umesto da se vode u Excelu.

Bez tokova odobravanja, rokova preispitivanja i potvrde upoznavanja u prvoj fazi. To ima QMS LIMS 17025, a ovde
nije potrebno da bi se počelo.

Procena: **faza 1 oko 7 radnih dana** razvoja sa testovima i početnim unosom.

---

## 1. Zašto u IMS ERP

| Mogućnost | Za | Protiv |
|---|---|---|
| **Intranet, kao do sada** | nema razvoja | ne zna šta je važeće izdanje; master lista i IZ 006 se vode ručno; nema evidencije ko je šta postavio |
| **QMS LIMS 17025 (registar dokumenata)** | registar već postoji i u njega je unet seed dokumentacije SM (04.12.2026.) | namenjen je laboratorijama; zaposleni van laboratorija nemaju nalog; registar je složen (obuhvat po laboratorijama, preispitivanje, potvrde) |
| **IMS ERP, novi mali modul** (predlog) | **svaki zaposleni već ima nalog** (`uskladi_naloge_zaposlenih`, uloga Zaposleni); prijava, dozvole, evidencija rada i izvoz u Excel već postoje | potrebno je oko nedelju dana razvoja; dva registra dokumenata ako se ne odluči ko je glavni (odeljak 2) |

Ključna prednost IMS ERP-a je **pristup**: nalog dobija svaka aktivna osoba iz kadrovske evidencije, a nalog
osobe koja ode deaktivira se istom komandom. Lista distribucije (IZ 001) time postaje „svi zaposleni sa nalogom”.

---

## 2. Odnos prema QMS LIMS 17025

Isti dokument ne sme imati dva važeća izdanja na dva mesta. Predlog podele:

| Dokumenti | Glavno mesto | U drugoj aplikaciji |
|---|---|---|
| Dokumentacija SM: politike, poslovnici, IP, IU, BZR, obrasci IZ | **IMS ERP** | QMS LIMS 17025 ih ne menja; kasnije jednosmerno preuzimanje (faza 3) |
| Laboratorijska dokumenta: metode, LAB uputstva, ATS dokumenta, eksterni standardi | **QMS LIMS 17025** | nema ih u IMS ERP |

Seed u QMS LIMS 17025 (04.12.2026.) ostaje kakav je. Kada se u IMS ERP objavi novo izdanje, u QMS LIMS 17025 se ne
unosi ručno. Faza 3 predviđa izvoz paketa iz IMS ERP u **istom obliku koji već čita komanda
`seed_dokumentacija_sm`** (manifest.json + PDF), pa QMS LIMS 17025 može da se osvežava bez nove komande.

---

## 3. Šta modul radi

### 3.1 Zaposleni (svi)

| Ekran | Šta vidi |
|---|---|
| **Dokumentacija SM** (spisak) | važeći dokumenti po vrstama, kao fascikle novog šablona: Politike, Poslovnici, Procedure, Uputstva, Skraćena uputstva za BZR, Obrasci; pretraga po oznaci i nazivu; oznaka „novo” uz izdanje objavljeno u poslednjih 30 dana |
| **Detalj dokumenta** | PDF važećeg izdanja u stranici; oznaka i datum izdanja; obrasci koji iz dokumenta proističu; **istorija izmena** (izdanje, datum, opis izmene — bez starih fajlova) |
| **Šta je novo** | izdanja objavljena i dokumenti povučeni u poslednjih 90 dana |
| **Preuzimanje obrasca** | za obrasce i izvorni fajl (Word ili Excel), da može da se popuni |

Zaposleni **ne vidi** nacrte, povučena izdanja ni izvorne fajlove procedura i uputstava.

Na vrhu svakog PDF-a u stranici stoji: „Važeće izdanje je uvek u IMS ERP. Odštampan primerak je nekontrolisana
kopija.” PDF se pri tome ne menja.

### 3.2 Urednik (Služba za SM IMS)

| Radnja | Pravilo |
|---|---|
| Novi dokument | oznaka (jedinstvena), naziv, vrsta, „proističe iz” (npr. obrazac iz procedure), vlasnik dokumenta |
| Novo izdanje (nacrt) | oznaka izdanja (i1, i2 …), PDF (obavezan), izvorni fajl (Word/Excel, neobavezan), opis izmene |
| **Objavi** | unosi datum odobrenja i ko je odobrio; nacrt postaje važeći, a dotad važeće izdanje se **samo povlači**, u istoj transakciji |
| Povuci dokument | dokument i važeće izdanje dobijaju status „povučen”, sa datumom i razlogom; ostaje u istoriji |
| Ispravka podataka | naziv, vrsta, vlasnik; objavljeno izdanje se ne menja — greška u fajlu ispravlja se novim izdanjem |
| Brisanje | samo nacrta; objavljeno izdanje se nikada ne briše |
| Izvoz | **Lista važećih dokumenata (IZ 004)** i **Evidencija izdanja (IZ 006)** u Excel i PDF |
| Pregled svega | nacrti, povučena izdanja i stari fajlovi |

Svaka radnja se beleži: ko je i kada postavio, objavio ili povukao (u modelu), uz postojeću evidenciju rada
(`ActivityLog`), koja beleži i ko je otvorio koji dokument.

### 3.3 Šta namerno nije u fazi 1

- tok odobravanja u aplikaciji (odobrava se kao i do sada, prema IP 01; urednik samo upisuje ko je odobrio);
- potvrda upoznavanja zaposlenih;
- rokovi preispitivanja;
- obaveštenja e-poštom (slanje e-pošte iz aplikacije još nije podešeno);
- eksterni dokumenti (zakoni, standardi) — standardi su zaštićeni autorskim pravom i ne dele se svima;
- opšti akti Instituta (pravilnici) — mogu da se dodaju kao posebna vrsta kada vlasnik (Pravna služba) to zatraži.

---

## 4. Model podataka

Nova aplikacija **`dokumentacija_sm`**. Ne zove se `dokumentacija`, jer u korenu repozitorijuma već postoji
fascikla `dokumentacija/` sa dokumentacijom aplikacije.

### 4.1 `Dokument`

| Polje | Opis |
|---|---|
| `oznaka` | npr. `IP 15`, `IZ 050`; jedinstvena |
| `naziv` | |
| `vrsta` | izbor u kodu: politika, poslovnik, prilog poslovnika, procedura, uputstvo, skraćeno uputstvo za BZR, obrazac, administrativni obrazac |
| `proistice_iz` | FK na `Dokument`, neobavezan (obrazac → procedura) |
| `vlasnik` | tekst (služba ili organizaciona celina); bez veze na registar organizacije u fazi 1 |
| `status` | važeći / povučen |
| `povucen_datum`, `povucen_razlog` | |
| `redosled` | za prikaz unutar vrste |
| `kreirao`, `kreirano`, `izmenio`, `izmenjeno` | |

### 4.2 `Izdanje`

| Polje | Opis |
|---|---|
| `dokument` | FK |
| `oznaka` | `i1`, `i2` …; jedinstvena u okviru dokumenta |
| `status` | nacrt / važeće / povučeno |
| `datum_odobrenja`, `odobrio` | upisuje se pri objavi |
| `opis_izmene` | tekst za IZ 006 i istoriju izmena |
| `pdf` | obavezan |
| `izvorni_fajl` | Word ili Excel, neobavezan |
| `sha256_pdf`, `sha256_izvorni` | upozorenje kada se isti fajl postavi ponovo |
| `postavio`, `postavljeno`, `objavio`, `objavljeno`, `povuceno` | |

**Najviše jedno važeće izdanje po dokumentu.** Uslovno jedinstveno ograničenje
(`UniqueConstraint(fields=["dokument"], condition=Q(status="vazece"))`) na SQL Serveru postaje filtrirani indeks.
Proveriti da ga `mssql-django` pravi; u svakom slučaju objava ide kroz servis sa `select_for_update`.

### 4.3 Servis

`dokumentacija_sm/services.py`: `objavi(izdanje, datum, odobrio, korisnik)`, `povuci(dokument, razlog, korisnik)`,
`izvoz_lista_vazecih()`, `izvoz_evidencija_izdanja()`. View-ovi samo prikazuju (AGENTS.md §3).

---

## 5. Fajlovi i pristup

### 5.1 Skladište

- **Ne pod `MEDIA_ROOT`.** U produkciji je `DEBUG = True` (AGENTS.md §11), pa se `/media/` servira direktno, bez
  prijave i bez provere dozvole. Isto rešenje kao u planu Arhive (3.11a, 6.8): posebna putanja
  `DOKUMENTACIJA_SM_STORAGE_ROOT`, van `media/`, u `.gitignore`, koju isporuka koda ne sme da prepiše.
- Fajl se otvara **samo kroz view** koji proverava dozvolu i status izdanja (`FileResponse`, PDF u stranici,
  izvorni fajl kao preuzimanje — kao `ugovori:contract_file_view`).
- Dozvoljeni tipovi: PDF; za izvorni fajl DOCX, DOC, XLSX, XLS. Najviše 30 MB po fajlu.
- Procena veličine: oko 180 dokumenata, oko 1 MB po izdanju — zanemarljivo.
- **Rezervna kopija** skladišta zajedno sa bazom. Postupak rezervnih kopija IMS ERP još nije zapisan
  (8.9, red 2) — to je uslov i za ovaj modul.

### 5.2 Dozvole

Po pravilu sistema, kod dozvole je ime rute.

| Rute | Ko |
|---|---|
| `dokumentacija_sm:spisak`, `:dokument`, `:fajl`, `:novo` | uloga **Zaposleni** — kodovi se dodaju u `sync_permission_codes`, kao `zaposleni_codes` u `core/permissions.py` |
| `:dokument_novi`, `:dokument_izmena`, `:izdanje_novo`, `:izdanje_objavi`, `:izdanje_brisanje`, `:povuci`, `:izvoz`, `:sve` | nova uloga **Dokumentacija SM – urednik** (`dokumentacija-sm-urednik`) |

Uprava dobija sve automatski. Obuhvat po registru organizacije se ne koristi: dokumentacija SM važi za ceo
Institut. Bočni meni: stavka **Dokumentacija SM**, vidljiva svima.

---

## 6. Odluke

| # | Pitanje | Predlog |
|---|---|---|
| D-1 | Da li je IMS ERP glavno mesto dokumentacije SM (odeljak 2) | **da**; QMS LIMS 17025 zadržava laboratorijska dokumenta |
| D-2 | **Šta se unosi na početku** | **važeća izdanja sa intraneta**. Novi nacrti iz fascikle „Dokumentacija SM - novi šablon 2026-12” još nisu odobreni; zaposleni ne smeju da ih vide kao važeće. Objavljuju se po paketima izdanja, kako ih Služba za SM IMS odobri |
| D-3 | Ko je urednik | dve osobe iz Službe za SM IMS (jedna je zamena drugoj) |
| D-4 | Da li zaposleni vide stara izdanja | ne; vide istoriju izmena (opis), a stari fajlovi samo urednik i Uprava |
| D-5 | Izvorni fajl za preuzimanje | samo za obrasce; procedure i uputstva samo PDF |
| D-6 | Intranet | jedan do dva meseca uporedo, zatim stranica intraneta vodi na IMS ERP |
| D-7 | Izmena IP 01 | IP 01 propisuje objavu u IMS ERP; IZ 004 i IZ 006 se vode u aplikaciji (talas 1 plana uvođenja IMS ERP u SM) |

---

## 7. Faze

| Faza | Sadržaj | Trajanje | Uslov |
|---|---|---|---|
| **1** | modeli, servis, spisak, detalj, PDF u stranici, preuzimanje obrazaca, urednik (dokument, izdanje, objava, povlačenje), izvoz IZ 004 i IZ 006, uvoz iz paketa, testovi | oko 7 radnih dana | D-1 do D-5 |
| **2** | „Šta je novo” sa brojem na meniju, pretraga po tekstu PDF-a (`pypdf`, već u okruženju), potvrda upoznavanja za izabrane dokumente (npr. BZR), rokovi preispitivanja | oko 4 dana | upotreba faze 1 |
| **3** | izvoz paketa za QMS LIMS 17025 (manifest.json + PDF); delovodni broj odluke o izdanju iz Arhive; elektronsko odobravanje | po potrebi | D-1; Arhiva u upotrebi |

### 7.1 Početni unos

Komanda `import_dokumentacija_sm <fascikla>` čita **manifest.json + pdf/** u obliku paketa za QMS LIMS 17025
(`podaci/LIMS - seed dokumentacije SM 2026-12-04`). Za odluku D-2 pravi se novi paket od važećih izdanja sa
intraneta, istim alatom kojim je napravljen paket za QMS LIMS 17025. Komanda je ponovljiva: postojeći dokument i
izdanje sa istom oznakom se ne dupliraju. Prvo se pokreće sa `--dry-run`.

### 7.2 Isporuka

- migracija nove aplikacije, `sync_permission_codes` (dodaje kodove ulozi Zaposleni i pravi ulogu urednika);
- podešavanje `DOKUMENTACIJA_SM_STORAGE_ROOT` na serveru i uključenje u rezervnu kopiju;
- uvoz sa `--dry-run`, pa stvarni uvoz;
- dodela uloge urednika;
- novi Celery zadatak nije potreban.

---

## 8. Testovi

| Šta | Očekivano |
|---|---|
| Zaposleni otvara spisak i važeći PDF | 200 |
| Zaposleni traži nacrt, povučeno izdanje ili izvorni fajl procedure | 404 ili 403 |
| Zaposleni preuzima izvorni fajl obrasca | 200 |
| Objava novog izdanja | prethodno je povučeno, novo važeće, tačno jedno važeće |
| Dve istovremene objave istog dokumenta | jedna uspeva, druga ne pravi drugo važeće |
| Brisanje objavljenog izdanja | nije dozvoljeno |
| Fajl van `MEDIA_ROOT` | ne postoji adresa pod `/media/` za fajl modula |
| Izvoz IZ 004 i IZ 006 | sadrži sve važeće dokumente, odnosno sva izdanja sa opisom |
| Uvoz istog paketa dva puta | bez duplikata |
| Korisnik bez uloge Zaposleni | ne vidi meni ni dokumente |

Pokretanje: `manage.py test dokumentacija_sm --settings=ims_erp.settings.testing`.
