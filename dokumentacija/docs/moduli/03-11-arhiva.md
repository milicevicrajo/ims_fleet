# 3.11. Arhiva — knjige dokumenata (delovodnik)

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
>
> **Faza K2 (kod 08.12.2026.):** zavođenje po uzoru na Kancelarko — Zavedi dokument (izbor knjige, firme iz šifarnika
> partnera, glavni fajl i prilozi), izmena upisa, podbroj sa fajlom, storno, istorija upisa, nova i probna knjiga,
> štampa knjige; prava po O-11 (odeljak 6). Probni rad ide na **probnoj knjizi**, jer je delovodnik 2026 uvezen i samo
> za čitanje.
>
> **Faza K3 (kod 08.12.2026.):** arhivska knjiga po obrascu AK (11 rubrika), lokacije, podaci o stvaraocu, štampa,
> izvoz u Excel i PDF prepis (odeljak 7). Cilj: prepis za 2026. spreman pre 30.04.2027.
>
> **Faza K4 (kod 08.12.2026.):** potpisivanje (preuzmi – potpiši – vrati, provera potpisa) i slanje (e-pošta iz
> aplikacije kada se uključi, inače zabeleška o slanju) — odeljak 8.

| Ekran | Adresa | Šta radi |
|---|---|---|
| **Knjige dokumenata** | `/arhiva/` | Kao u Kancelarku: knjige delovodnika — broj upisa, poslednji i sledeći broj, status (otvorena, zaključena, uvezena iz Kancelarka, probna). Dugmad „Nova knjiga” i „Zavedi”. Stara adresa `?godina=2026` vodi u knjigu te godine. |
| **Nova knjiga** | `/arhiva/knjige/nova/` | Delovodnik za novu godinu (bez oznake, jedan za godinu) ili **probna knjiga** (oznaka `PROBA`, svoj niz brojeva, upisi bez pravne snage). |
| **Zavedi dokument** | `/arhiva/pisarnica/` | Kao u Kancelarku: knjiga, Predmet, Datum zavođenja, OJ (registar), Prijem dokumenta/Firma, Slanje dokumenta/Firma (predlozi iz šifarnika partnera; može se upisati i naziv kog tamo nema), Klasifikaciona oznaka (nije obavezna), glavni fajl i prilozi, napomena. Smer se izvodi iz firmi. Posle upisa forma ostaje otvorena sa istom knjigom i OJ; okvir „Sledeći broj: N” i spisak današnjih upisa. Isti fajl već zaveden pod drugim brojem javlja se kao upozorenje. `?knjiga=<id>` bira knjigu. |
| **Pregled knjige** | `/arhiva/knjige/<id>/` | Kolone kao u Kancelarku: Broj – Podbroj, Predmet, Datum zavođenja u knjigu dokumenata, Organizaciona jedinica, Prijem dokumenta/Firma, Slanje dokumenta/Firma, Akcije. Okvir „Uključeno je automatsko dodeljivanje brojeva. Sledeći broj: N” (uvezena knjiga: „samo za čitanje”). Filteri: pretraga, datum od–do, OJ, prijem/slanje, sa fajlom/bez fajla; 10/25/50/100 po strani. Filteri i za potpis (čeka potpis, potpisan) i slanje (poslato, nije poslato). Uz broj: broj akata (podbrojeva), spajalica kad upis ima fajl, pero (čeka potpis) ili pečat (potpisan) i strelica (poslato). **Izvoz u Excel** (`?izvoz=xlsx`) ima list, kolone i vrednosti izvoza iz Kancelarka, uz primenjene filtere. **Štampa** (`?izvoz=stampa`, nova kartica, A4 položeno, najviše 3.000 upisa). Dugme „Zavedi dokument u knjigu dokumenata” samo u otvorenoj knjizi. |
| Detalj upisa | `/arhiva/predmeti/<id>/` | Podaci, fajlovi (PDF se otvara u novoj kartici, ostalo se preuzima), akti sa podbrojevima, potpis i slanje (zahtevi za potpis sa ishodom provere, slanja), istorija (ko, kada, šta); dugmad Izmeni, novi akt (podbroj, uz fajl), dodaj fajlove, **Pošalji na potpis**, **Pošalji**, storno. U uvezenoj i zaključenoj knjizi samo čitanje. |
| Izmena upisa | `/arhiva/predmeti/<id>/izmena/` | Predmet, firme, klasifikaciona oznaka, napomena. **Broj, datum i OJ se ne menjaju** — pogrešni se ispravljaju stornom i novim upisom. Svaka izmena ide u istoriju kao „staro → novo”. |
| Partneri (prečica) | `/ugovori/partneri/` | Spisak partnera iz Ugovora — centralni šifarnik firmi; Arhiva nema svoj adresar. Odeljak 6. |
| **Lista kategorija** | `/arhiva/kategorije/` | Šifarnik sa rokovima čuvanja, po verziji — **redni brojevi i stavke kako ih je odobrio Državni arhiv**, i duplikati (obaveza; od 09.12.2026.). Tabela sa pretragom, redosledom i stranicama (DataTable, 100 po strani). Duplikat je obeležen („Duplikat stavke 75.”, žuti red), a prva stavka „Ponavlja se kao 96.”; pri izboru se nudi samo prva. Filteri po obrascu aplikacije: verzija, grupa, vrsta roka, duplikati (sve / samo stavke koje se ponavljaju / bez duplikata). U zaglavlju broj i datum saglasnosti. |
| **Arhivska knjiga** | `/arhiva/arhivska-knjiga/` | Kao u Kancelarku: 11 rubrika obrasca AK. Okvir sa sledećim rednim brojem i rokom prepisa (30.04.). Filteri: pretraga, godina nastanka, status (spremni za izlučivanje, treba poslati arhivu, poslato arhivu, uništeno), nosač; 10/25/50/100 po strani. **Štampaj** (nova kartica), **Izvoz u Excel** i **PDF prepis** (nova kartica) uz primenjene filtere. Odeljak 7. |
| Novi upis / izmena | `/arhiva/arhivska-knjiga/upis/`, `/arhiva/arhivska-knjiga/<id>/` | Rubrike u tri dela: materijal (2–7, kategorija iz Liste popunjava 5–7), količina i lokacija (8–9, prema nosaču), zapisnik i primedba (10–11). „Sačuvaj i upiši sledeći”. Redni broj se ne menja. |
| Podešavanja arhivske knjige | `/arhiva/arhivska-knjiga/podesavanja/` | Podaci o stvaraocu (zaglavlje prepisa: naziv, sedište, matični broj, PIB, JBKJS, ovlašćeno i odgovorno lice, nadležni arhiv) i poslednji redni broj ranije knjige. |
| **Za potpisivanje** | `/arhiva/za-potpisivanje/` | Kao „Dokumenti za potpisivanje” u Kancelarku: dokumenti koji čekaju potpis prijavljenog korisnika — preuzmi PDF, vrati potpisan ili vrati bez potpisa (uz razlog); istorija poslednjih 50. U meniju je broj dokumenata koji čekaju. Odeljak 8. |
| Pošalji | `/arhiva/predmeti/<id>/posalji/` | Način (e-pošta iz aplikacije, e-pošta van aplikacije, pošta, lična dostava), primalac (predlog: „Slanje dokumenta/Firma”), adresa (e-adresa partnera iz šifarnika partnera), datum, fajlovi (predlog: poslednji potpisani, inače glavni), naslov i tekst poruke. Odeljak 8. |
| **Lokacije** | `/arhiva/lokacije/` | Kao „Fizičke lokacije” u Kancelarku: stablo prostorija → regal → polica → pozicija i uređaji za elektronski materijal; broj upisa po lokaciji. Lokacija se ne briše, isključuje se. |

Dozvole su imena ruta. Postaju stvarne posle `manage.py sync_permission_codes`, a Uprava ih dobija automatski.

| Ko | Dozvole |
|---|---|
| Svi koji pregledaju (obuhvat po registru) | `arhiva:delovodnik` (knjige, pregled knjige, izvoz, štampa), `arhiva:predmet_detail` (detalj i fajlovi upisa), `arhiva:kategorije` |
| **Samo arhivar** (O-11: delovodnik menja samo arhivska služba) — uloga **„Arhiva – arhivista”** (`arhiva-arhivista`, `arhiva/dozvole.py`), koju `sync_permission_codes` održava sa svim kodovima modula (napravljena u IMS_ERP 08.12.2026.); korisnicima je dodeljuje administrator, uz dodelu cele firme | `arhiva:pisarnica` (Zavedi dokument), `arhiva:predmet_izmena`, `arhiva:akt_add`, `arhiva:prilog_dodaj`, `arhiva:predmet_storniraj`, `arhiva:knjiga_nova`; čitanje šifarnika partnera: `ugovori:partner_list`, `ugovori:partner_data`, `ugovori:partner_detail`; arhivska knjiga: `arhiva:arhivska_knjiga` (pregled, štampa, izvoz, prepis), `arhiva:arhivska_knjiga_upis`, `arhiva:arhivska_knjiga_izmena`, `arhiva:arhivska_knjiga_podesavanja`, `arhiva:lokacije`, `arhiva:lokacija_nova`, `arhiva:lokacija_izmena`; potpis i slanje: `arhiva:potpis_zatrazi`, `arhiva:potpis_povuci`, `arhiva:otprema` |
| **Potpisnik** (bilo koji prijavljeni korisnik kome je dokument poslat na potpis) | uloga nije potrebna: `arhiva:za_potpisivanje`, `arhiva:potpis_fajl`, `arhiva:potpis_vrati` i `arhiva:potpis_odbij` traže samo prijavu, a korisnik vidi i menja samo zahteve u kojima je on potpisnik (fajl vidi i ko vidi upis) |

Rute `arhiva:knjiga` i `arhiva:prilog` traže `arhiva:delovodnik` odnosno `arhiva:predmet_detail`, a predlozi
partnera (`arhiva:partneri_predlozi`) `arhiva:pisarnica`, `arhiva:predmet_izmena` ili `arhiva:otprema` — njih ne treba
dodeljivati.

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
| Knjiga za upis | Zavedi dokument zavodi u izabranu otvorenu knjigu; datum mora biti u godini knjige. `zavedi()` bez knjige (zavođenje iz drugih modula) zavodi u delovodnik godine iz datuma. Svaka knjiga ima svoj niz; probna knjiga ne troši brojeve delovodnika Instituta. |
| Zaključenje knjige | `zakljuci_knjigu()` upisuje broj upisa i službenu zabelešku. Posle toga upis nije moguć. Ekran za zaključenje još ne postoji. |
| Uvezena knjiga | Knjiga uvezena iz Kancelarka je `istorijska`: u nju se ne zavodi, ne upisuje se podbroj i ne stornira se (`zavedi`, `dodaj_podbroj`, `storniraj` odbijaju). Brojač je na poslednjem uvezenom broju, da aplikacija pri prelasku nastavi Kancelarkov niz. |
| Firma i smer | Kao u Kancelarku, upis ima „Prijem dokumenta/Firma” i „Slanje dokumenta/Firma”. Smer se izvodi iz njih (`smer_iz_firmi`): „Slanje” popunjeno → izlazni; „Prijem” sa nazivom → ulazni; inače (prazno ili broj OJ u „Prijemu”) → interni. Isto pravilo važi za uvoz iz Kancelarka. OJ se pamti i kao šifra (`oj_tekst`). |
| Fajlovi | Glavni fajl (najviše jedan) i prilozi, uz upis ili uz akt (podbroj). Skladište van `MEDIA_ROOT`: `ARHIVA_STORAGE_ROOT` (podrazumevano `arhiva_skladiste/` u direktorijumu aplikacije; mora biti u rezervnoj kopiji, nije u git-u), putanja `godina/knjiga/broj/`. Najviše `ARHIVA_MAX_FAJL` (50 MB); primaju se PDF, Office, slike, e-pošta (`.msg`, `.eml`), arhive i potpisani fajlovi (`.p7m`, `.asice` …). Pamte se originalni naziv, veličina i SHA-256. Otvaraju se samo kroz `arhiva:prilog` (dozvola i obuhvat kao za upis). Fajl se ne briše (O-11). Ako upis padne, snimljeni fajlovi se brišu i broj se ne troši. |
| Istorija | `IstorijaUpisa`: zaveden, izmena (staro → novo), podbroj, prilog, storno — ko i kada. Upisi uvezeni iz Kancelarka nemaju istoriju pre uvoza. |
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
| Ispravke kucanja | Od 09.12.2026. Lista se primenjuje kakva je odobrena — iste stavke, redni brojevi, rokovi i duplikati — a u aplikaciji se ispravljaju samo slovne greške (`ISPRAVKE_KUCANJA`: „sradnji”, „novačnim”, „oduke”, „komercionalno”…), razmaci, zarezi i zagrade (`ispravi_kucanje`) i oblik reči u roku („5 godine” → „5 godina”, `ispravi_rok`). Uvoz ih primenjuje sam; na već uvezenoj verziji: `manage.py ispravi_listu_kategorija [--verzija N] [--proba]`. Na Listi od 10.03.2022: 38 ispravki. Izvorni tekst ostaje u odobrenom dokumentu. |
| Duplikati | Ista stavka u istoj grupi sa istim rokom označava se kao duplikat prve i ne nudi se pri izboru. Ista stavka sa različitim rokom se ne označava, nego ide arhivisti na odluku. „Ista” znači: nazivi se poklapaju bar 97 %, a reči po kojima se razlikuju i same liče („sistemskog” / „sistematskog”). „… iz oblasti BZR” i „… iz oblasti ZOP” nisu iste stavke (ispravljeno 08.12.2026: stavka 415 je bila pogrešno sakrivena kao duplikat stavke 400). |
| Izveštaj | `--izvestaj sporne.xlsx` (uz `--samo-izvestaj` bez upisa u bazu). List „Sporne stavke" je poređan po važnosti: isti naziv sa različitim rokom; isti dokument sa različitim rokom (ulazni/izlazni računi 10 i 5 godina); duplikati; neobična klasifikaciona oznaka (426); nejasan rok; rok koji teče od događaja; „trajno operativno"; isti naziv u više grupa; pravopis roka. List „Sve kategorije" prikazuje kako je pročitana svaka stavka. |
| Važeća Lista | Doneta **10.03.2022.** (pečat na prvoj strani overenog PDF-a; „2023” u imenu fajla `Lista-kategorija 10.03.2023.docx` je greška). Saglasnost Državnog arhiva Srbije **br. 02-375/2 od 18.03.2022.** (pečat na poslednjoj strani); po čl. 4 važi od dana saglasnosti. 454 kategorije u 23 grupe, 33 sporne stavke (izveštaj: `aRhiva-docs/Lista kategorija - sporne stavke za odluku.xlsx`). **Uvezena u IMS_ERP 08.12.2026.** kao aktivna verzija „Lista kategorija od 10.03.2022.”, sa brojem i datumom saglasnosti (rubrika 7 arhivske knjige). |
| Nova Lista (nacrt) | Pripremljena 08.12.2026. za novu saglasnost (plan, O-30), u `aRhiva-docs/`: radna verzija (žuto — predlog za odluku, zeleno — nova kategorija), verzija za slanje i `Lista kategorija - pregled izmena 2026.xlsx` (svaka izmena sa obrazloženjem i preslikavanje starih rednih brojeva u nove). 429 stavki: spojeni duplikati i prelomljeni redovi, ispravke kucanja i pravopisa roka (tehničke); jedan rok za ulazne i izlazne račune — 10 godina, uz e-fakture (Zakon o PDV čl. 47, Zakon o elektronskom fakturisanju čl. 15 st. 2) i drugi protivrečni rokovi (za odluku); četiri kategorije za elektronsko poslovanje (elektronski delovodnik, akt o elektronskim dokumentima, zapisnici o digitalizaciji, dnevnik radnji i metapodaci). Struktura i klasifikacione oznake su ostale kao u odobrenoj Listi. Nacrt se pravi skriptama `nova_lista.py` i `napravi_docx.js` iz iste fascikle; posle odluke arhivske službe ponovo se pravi verzija za slanje. Obe verzije se uvoze istom komandom. |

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

## 6. Firme: šifarnik partnera [P]

Arhiva **nema svoj adresar** (odlučeno 08.12.2026.): firme za „Prijem dokumenta/Firma”, „Slanje dokumenta/Firma” i
slanje uzimaju se iz centralnog šifarnika partnera (`ugovori.Partner`, modul Ugovori — isti koriste Nabavka,
Potraživanja i Menice). Servis `arhiva/services/partneri.py`.

- Upis u delovodniku čuva naziv firme kao **tekst**, kao Kancelarko; može se upisati i naziv kog nema u šifarniku
  (uvezeni upisi su ćirilicom). Broj OJ u „Prijemu” nije firma.
- Predlozi pri zavođenju, izmeni i slanju: aktivni partneri; svaka reč upita mora da se nađe u nazivu (latinicom sa
  kvačicama ili bez, ili ćirilicom), ili je početak PIB-a ili matičnog broja; prvo nazivi koji počinju upitom. Uz naziv
  se vide mesto i PIB.
- E-adresa za slanje je e-adresa partnera sa istim nazivom.
- **Arhiva u šifarnik partnera ne upisuje** — novog partnera i e-adresu unosi Pravna služba u Ugovorima. Arhivista ima
  prečicu „Partneri” u meniju Arhive i pravo samo da čita spisak i detalj partnera.
- Raniji adresar Arhive (`arhiva_korespondent`, 5.454 naziva prepisana iz delovodnika, bez ručno unetih podataka)
  briše migracija `0006_bez_adresara`.

## 7. Arhivska knjiga [P]

Faza K3 (faza 6a iz plana). Modeli `UpisArhivskeKnjige`, `Lokacija`, `Stvaralac`, `BrojacArhivskeKnjige`; servis
`arhiva/services/arhivska_knjiga.py` (ekrani samo prikazuju). Upisuje se **kategorija materijala, ne pojedinačni
dokument**; ista kategorija ima dva reda kada postoji i na papiru i u elektronskom obliku.

| Pravilo | Kako radi |
|---|---|
| Rubrike | Redni broj · Datum upisa · Godina nastanka · Sadržaj · Klasifikaciona oznaka · Rok čuvanja · Broj saglasnosti na listu kategorija · Količina dokumentarnog materijala · Prostorije i police/uređaji za skladištenje sa lokacijom · Broj i datum zapisnika · Primedba. Tekst svih 11 rubrika daje jedna funkcija (`rubrike()`), pa su ekran, štampa, Excel i PDF isti. |
| Redni broj | Jedna knjiga za sve godine: broj se **nastavlja iz godine u godinu** (pravilnik čl. 43). Daje ga samo servis, preko zaključanog brojača (`select_for_update`), bez `MAX()+1`; jedinstvenost broja je druga linija zaštite. Broj se ne menja i upis se ne briše. |
| Nastavak ranije knjige | U Podešavanjima se upisuje poslednji redni broj ranije knjige (papir ili Kancelarko); prvi upis u aplikaciji dobija sledeći. Raniji upisi se mogu prepisati sa svojim brojem (samo do tog broja, svaki jednom), bez pomeranja niza. Broj ranije knjige se više ne menja kada aplikacija da prvi broj, i ne sme biti manji od već prepisanih. |
| Kategorija iz Liste | Nije obavezna. Kada je izabrana, prazne rubrike 5–7 popunjava iz Liste: klasifikaciona oznaka grupe, rok kako piše u Listi (i rok u godinama ili „trajno”), broj i datum saglasnosti aktivne verzije Liste. Arhivar ih može promeniti. |
| Papir | Rubrika 8: broj jedinica i jedinica (registrator, fascikla, kutija, knjiga, svežanj), npr. „12 registratora”; dužni metri samo dodatno (O-29). Rubrika 9: prostorija i polica iz Lokacija i/ili tekst („kutije 1–12”). Obavezni su broj jedinica i lokacija. |
| Elektronski | Rubrika 8: format i memorijski kapacitet u MB (i broj dokumenata, nije obavezan), npr. „PDF, XML, 350,5 MB, 4120 dok.”. Rubrika 9: uređaj (lokalni server, rezervni disk, spoljni sistem kao SEF). Obavezni su format, MB i uređaj (Pravilnik o obrascu arhivske knjige, Sl. glasnik 34/22). |
| Zapisnik | Rubrika 10 se upisuje izmenom upisa, posle uništenja (izlučivanja) ili predaje arhivu: vrsta, broj i datum zajedno. |
| Statusi (filteri) | **Spremni za izlučivanje**: rok u godinama istekao — poslednja godina nastanka + rok < tekuća godina (materijal iz 2014. sa rokom 10 godina spreman je od 2025.), bez zapisnika. **Treba poslati arhivu**: trajni materijal posle 30 godina od nastanka (čl. 52), bez zapisnika. **Poslato arhivu** i **Uništeno**: po vrsti zapisnika. Filteri samo pokazuju; o izlučivanju odlučuje arhivar. |
| Prepis | Filter „Godina nastanka” bira upise čiji period obuhvata godinu; „PDF prepis” daje A4 položeno: zaglavlje stvaraoca, „PREPIS ARHIVSKE KNJIGE ZA GGGG. GODINU”, „Dostavlja se: <nadležni arhiv>”, 11 numerisanih rubrika (zaglavlje se ponavlja na svakoj strani), mesto, datum, M.P. i ovlašćeno lice. Font je Arial iz Windowsa (latinica i ćirilica); drugi se zadaje sa `ARHIVA_PDF_FONT` i `ARHIVA_PDF_FONT_BOLD`. Excel ima red sa nazivima i red sa brojevima 11 rubrika. |

**Nije urađeno (čeka odgovore):** uvoz ranijih upisa iz Kancelarka — arhivska knjiga je tamo prazna (K-6), pa se za
sada upisuje samo poslednji raniji broj, a raniji upisi se po potrebi prepisuju ručno; format za eArhiv (O-17);
podsetnik `podsetnik_arhivske_knjige` (01.03. i 15.04.) — zamenjuje ga okvir sa rokom na ekranu; veza sa arhivskim
jedinicama i predmetima (faza 6).

## 8. Potpisivanje i slanje [P]

Faza K4, prvi korak iz plana (odeljak 1.00, odluka 4): **preuzmi – potpiši – vrati**. Modeli `ZahtevZaPotpis` i
`Otprema`; servisi `arhiva/services/potpis.py` i `arhiva/services/otprema.py`.

| Pravilo | Kako radi |
|---|---|
| Na potpis | Arhivar u detalju upisa bira PDF iz fajlova upisa i potpisnika (bilo koji aktivan korisnik), uz poruku. Isti fajl ne može dvaput da čeka istog potpisnika. Samo u otvorenoj knjizi i za upis koji nije storniran. Zahtev koji čeka arhivar može da povuče. |
| Potpis | Potpisnik u „Za potpisivanje” preuzme PDF, potpiše ga svojim kvalifikovanim potpisom **van aplikacije** (program uz karticu i čitač) i vrati potpisani PDF. Ili ga vrati bez potpisa, uz razlog. Potpisani fajl postaje novi fajl upisa (uz isti akt); **original ostaje**. |
| Provera potpisa | Fajl bez potpisa se ne prima. Aplikacija čita potpise iz PDF-a: ko je potpisao i kada, da li je fajl menjan posle poslednjeg potpisa (`/ByteRange` pokriva ceo fajl) i da li je potpisan isti dokument (potpisani PDF počinje bajtovima poslatog). Ishod i detalji se čuvaju uz zahtev i u istoriji. Fajl menjan posle potpisa ili drugi dokument prima se uz upozorenje. **Kriptografska ispravnost potpisa i važenje sertifikata se ne proveravaju** — za to treba biblioteka (npr. pyHanko) i spisak sertifikacionih tela; to je naredni korak. |
| Slanje e-poštom | Iz aplikacije, sa izabranim fajlovima (najviše `ARHIVA_MAX_EPOSTA`, 20 MB), na jednu ili više e-adresa. **Isključeno** dok se ne podesi nalog za slanje (`EMAIL_*`, saglasnost Uprave): uključuje se sa `ARHIVA_SLANJE_EPOSTOM=1`, pošiljalac je `ARHIVA_EMAIL_POSILJALAC` (inače `DEFAULT_FROM_EMAIL`). Neuspelo slanje se beleži sa greškom („Nije poslato”) i vidi u detalju i istoriji. Kada je uključeno, potpisnik dobija i e-poštu da dokument čeka potpis. |
| Ostali načini | E-pošta van aplikacije, pošta i lična dostava se samo beleže: primalac, adresa, datum, fajlovi, ko. Povratnica (P-3) ostaje na papiru. |
| Partner | Primalac i e-adresa se predlažu iz šifarnika partnera (odeljak 6). Aplikacija ne upisuje e-adresu u šifarnik. |
| Istorija | Poslato na potpis, potpisan (sa ishodom provere), vraćen bez potpisa, povučen, slanje (i neuspelo) — ko i kada. |

**Otvoreno:** e-Poštar sa dokazom o prijemu i da li je potpis u Kancelarku kvalifikovan (K-1, K-2); odobravanje pre
potpisa („Dokumenti za odobravanje”, K-1); potpis jednim klikom (udaljeni kvalifikovani potpis, plan 5.2).

## 9. Šta još ne postoji

Štampa prijemnog štambilja,
dostavne knjige i potvrda prijema, Moji predmeti, završetak predmeta sa obaveznom
kategorijom, povratnica (P-3), veze sa dokumentima drugih modula, prelazak brojača zahteva iz Kadrova na arhivu,
elektronska overa, izlučivanje i ekran za zaključenje knjige. Redosled je u planu (odeljak 1.00, faze K1–K4).

---

## 10. Fajlovi

| Šta | Gde |
|---|---|
| Modeli | `arhiva/models.py`: `VerzijaListe`, `GrupaKategorija`, `Kategorija`, `EvidencionaKnjiga`, `BrojacKnjige`, `Predmet`, `Akt`, `Prilog`, `IstorijaUpisa`, `Lokacija`, `Stvaralac`, `BrojacArhivskeKnjige`, `UpisArhivskeKnjige`, `ZahtevZaPotpis`, `Otprema` (tabele `arhiva_*`) |
| Broj, podbroj, storno, zaključenje | `arhiva/services/delovodnik.py` |
| Uvoz iz Kancelarka i izvoz u istom obliku | `arhiva/services/kancelarko.py`, komanda `import_delovodnik_kancelarko` |
| Fajlovi upisa (provera, snimanje, isti fajl) | `arhiva/services/prilozi.py`; model `Prilog`, skladište `SkladisteArhive` |
| Firme iz šifarnika partnera (predlozi, e-adresa) | `arhiva/services/partneri.py` |
| Arhivska knjiga: broj, pravila papir/el., rubrike, filteri, Excel i PDF prepis | `arhiva/services/arhivska_knjiga.py` |
| Potpisivanje i provera potpisa | `arhiva/services/potpis.py` |
| Slanje (e-pošta, zabeleška) | `arhiva/services/otprema.py` |
| Pretraga nezavisna od pisma | `arhiva/pretraga.py` |
| Lista: čitanje, provera, uvoz, izveštaj | `arhiva/services/lista.py`, komanda `import_lista_kategorija` |
| Obuhvat | `arhiva/access.py` |
| Ekrani | `arhiva/views.py`, `arhiva/templates/arhiva/`, meni `templates/sidebar_arhiva.html` |
| Testovi | `arhiva/tests.py` |
