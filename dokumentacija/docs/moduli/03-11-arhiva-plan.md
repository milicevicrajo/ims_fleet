# 3.11a. Arhiva — plan implementacije (važeći plan)

Kancelarijsko i arhivsko poslovanje, elektronska overa i čuvanje.

Datum: 01.10.2026. Dopunjeno 05.10.2026. internim pravilnikom o arhivskom poslovanju (odeljak 4.5), 07.10.2026.
prezentacijama o e-arhiviranju (odeljak 4.7) i 11.10.2026. odlukama za faze 0–2 (O-1, O-4, O-5, O-6, O-11, O-20, O-21, O-22, O-23, O-26; Kancelarko).
**Revidirano 26.11.2026. (odeljak 1.0): prvo arhivska knjiga, elektronski delovodnik se pomera na 01.01.2028.**
**Revidirano 08.12.2026. (odeljak 1.00, predlog): delovodnik se vodi u Kancelarku — Arhiva ga zamenjuje po uzoru na
Kancelarko, uz uvoz delovodnika 2025. i 2026. Gde se ne slaže sa odeljkom 1.0, važi 1.00.**
Status: **VAŽEĆI PLAN modula Arhiva** (od 11.10.2026.) — jedini plan po kom se radi. Faza 1 (šifarnik i
delovodnik) je urađena u kodu, ali nije u upotrebi; od 26.11.2026. radi se faza 6a (arhivska knjiga), a ostale
faze čekaju odluke iz odeljka 1. **Gde se rokovi u ostatku dokumenta ne slažu sa odeljkom 1.0, važi odeljak 1.0.**
Za koga: Uprava i kadrovska/arhivska služba (odluke u odeljcima 0, 1, 3, 5 i 14), programeri (odeljci 6–13).

Ovaj dokument spaja i zamenjuje dva radna plana iz foldera `aRhiva-docs`:

- „Plan implementacije modula Arhiva" od 23.09.2026, koji pokriva pisarnicu, delovodnik, arhivu i izlučivanje;
- „Elektronska overa i pouzdano elektronsko čuvanje" od 01.10.2026.

Zamenjuje i Word verzije `Plan implementacije modula Arhiva.docx` i `… - nova verzija.docx` od 01.10.2026,
koje su uklonjene 11.10.2026. (ostaju u git istoriji).

| Izvor | Šta iz njega uzimamo |
|---|---|
| `IU 03 Kancelarijsko i arhivsko poslovanje i2.doc` | Postupak pisarnice i evidencione knjige (Prilozi 1–5) |
| **Pravilnik o načinu evidentiranja, klasifikovanja, arhiviranja i čuvanja arhivske građe i dokumentarnog materijala** (br. 20-16153 od 07.12.2021, prečišćen tekst sa izmenom od 24.02.2023) | **Važeći interni akt** — pravila pisarnice, delovodnika, arhive, izlučivanja i predaje (odeljak 4.5). Zamenio je Pravilnik o kancelarijskom i arhivskom poslovanju iz decembra 2005, na koji se IU 03 još poziva. |
| `Lista-kategorija 10.03.2023.doc` (+ overeni PDF) | 454 kategorije sa klasifikacionom oznakom i rokom čuvanja — šifarnik modula. Doneta je **10.03.2022.** („2023” u imenu fajla je greška), saglasnost Državnog arhiva Srbije br. 02-375/2 od 18.03.2022. Uvezena 08.12.2026. |
| `Delovodnik 2024.xlsx` | 15.056 upisa, 27 kolona — **primer** kako se delovodnik stvarno vodi (nije izvoz iz programa; programa za delovodnik nema) |
| Program **Kancelarko** (Paragraf), dopuna 11.10.2026. | Danas se u njemu priprema ono što se do 30. aprila potpisuje i šalje Državnom arhivu. **Aplikacija treba da ga zameni u potpunosti** (O-31). |
| Mejl o toku (Olivera) | Ceo tok u 14 koraka i 3 segmenta — okvir plana |
| Propisi (odeljak 3) | Zahtevi za elektronsku overu, formate, metapodatke i čuvanje |
| `podaci/dokumenti/arhiva/e-Arhiviranje Oktobar 2026.pptx` (Olga Zorić, „Elektronsko arhiviranje”, 77 slajdova) | Obaveze stvaraoca po Zakonu o arhivskoj građi, obrazac arhivske knjige (11 rubrika), Uredba 116/23, formati, interni akti (odeljak 4.7) |
| `podaci/dokumenti/arhiva/eArhiviranje Vojkan Окт2026.pptx` (Vojkan Stanković, 92 slajda) | Obaveze prema eArhiv-u do aprila 2027, praktični postupci, mišljenje MIT od 25.12.2023. Deo je promocija komercijalnog softvera; na naslovnom slajdu piše „Jul 2021”, a sadržaj je dopunjavan (odeljak 4.7) |
| Kod aplikacije | Dokumenti koji već postoje i koje arhiva **linkuje** (odeljak 8) |

---

## 0. Ukratko

**Cilj:** jedan modul pokriva ceo životni vek akta, od prijema u pisarnici do izlučivanja ili predaje nadležnom
arhivu. Dokumenti se mogu **elektronski overiti, i to masovno**, i čuvati tako da zadrže dokaznu snagu tokom celog
roka čuvanja.

```
SEGMENT A — Tekuće poslovanje      1. Pisarnica → 2. Delovodnik → 3. Moji predmeti → 4. Završetak predmeta
SEGMENT B — Prelazak u arhivu      5. Predaja arhivi → 6. Prijem → 7. Arhivske jedinice → 8. Arhivska knjiga → 9. Lokacija
SEGMENT C — Praćenje i izlučivanje 10. Reversi → 11. Rokovi → 12. Izlučivanje → 13. Predaja nadležnom arhivu → 14. Izveštaji
KROZ SVE — Elektronski dokument    priprema (PDF/A) → overa pečatom → vremenski žig → PAdES-B-LTA → obnova → čuvanje
```

**Ključne odluke koje predlažemo:**

1. **Delovodni broj daje samo arhiva, na postojeći način** (odluka 05.10.2026.): jedan niz osnovnih brojeva za
   ceo Institut po godini, uz oznaku OJ (`43-15238`, podbroj `43-15238/2`). Brojač zahteva u Kadrovima prelazi na arhivu.
2. **Masovnu overu radi server, kvalifikovanim elektronskim pečatom Instituta.** Pečat je kod kvalifikovanog pružaoca
   (udaljeni pečat) ili na kvalifikovanom tokenu u našem serveru, što se odlučuje posle ponuda. Akti koji po zakonu
   traže lični potpis direktora potpisuju se **udaljenim kvalifikovanim potpisom**, jednim odobrenjem za ceo paket.
   Kartice po računarima se ne koriste.
3. **Svaki overen dokument je PDF/A sa PAdES-B-LTA potpisom i kvalifikovanim vremenskim žigom.** Aplikacija sama
   obnavlja žig pre isteka.
4. **Sve se čuva na lokalnom Windows serveru Instituta** (odluka 05.10.2026.): skenovi, overeni dokumenti i dnevnik,
   po Pravilniku o pouzdanom elektronskom čuvanju. **Kvalifikovani pružalac usluge čuvanja se ne koristi.** Zato
   **papirni original uvek ostaje u arhivi** i ne uništava se posle digitalizacije (ZEDEIUP čl. 63 st. 4, interni
   pravilnik čl. 48 st. 3). Pečat i vremenski žig i dalje daje kvalifikovani pružalac — to je usluga overe, ne čuvanja.
   Spoljna (van zgrade) rezervna kopija je **obavezna mera**; otvoreno je samo gde i kako (O-25, izmenjeno 07.10.2026.
   — vidi 4.7).
7. **Arhivska knjiga se izdvaja u malu fazu pre aprila 2027** (faza 6a, dodato 07.10.2026.): prepis za 2026. ide
   Državnom arhivu Srbije do 30.04.2027, moguće preko eArhiv-a (O-17). IMS podleže obavezama javnog sektora
   (O-26, 11.10.2026.). Danas to radi program Kancelarko, a aplikacija treba da ga zameni u potpunosti (O-31).
5. **Elektronski delovodnik od 01.01.2027.** Delovodnik se danas ne vodi u programu, pa se ništa ne zamenjuje
   niti uvozi; dotadašnji način vođenja traje do 31.12.2026, a pre toga traje probni rad.
6. **Kancelarijsko i arhivsko poslovanje vodi se elektronski, kroz aplikaciju, uz elektronski potpis i pečat.**
   Papir ostaje samo tamo gde ga traži zakon ili gde akt stiže na papiru. **Gde se interni pravilnik ne slaže sa
   elektronskim radom, menja se pravilnik**, a ne sistem (predlog izmena u odeljku 4.6).

Šta treba pribaviti i odlučiti pre početka i pre svake faze dato je u odeljku 1.

---

## 1. Pre početka: šta pribaviti i šta odlučiti

### 1.00 Revizija 08.12.2026. — po uzoru na Kancelarko, uvoz delovodnika (predlog)

**Ovaj odeljak ima prednost nad odeljkom 1.0 i ostatkom dokumenta.** Odluke koje traži su na kraju odeljka.

**Izvori:** šest snimaka ekrana Kancelarka i dva izvoza delovodnika (`podaci/arhiva/`, lokalno, nisu u git-u) i
javne strane Paragrafa. **Javnog uputstva za Kancelarko nema** — Paragraf nudi samo plaćenu obuku i prezentaciju, pa
se raspored ekrana uzima sa snimaka.

#### Šta smo videli 08.12.2026.

- **Delovodnik se vodi u Kancelarku** (e-Delovodnik → Knjige dokumenata): knjiga „ДЕЛОВОДНИК 2026” sa automatskim
  dodeljivanjem brojeva (sledeći broj 14875) i „Delovodnik 2025”. **O-2 i tačka 7 u 1.2 bili su pogrešni**: program
  za delovodnik postoji, a `Delovodnik 2024.xlsx` je verovatno bio izvoz iz njega.
- Arhivska služba koristi **samo knjigu dokumenata, potpisivanje i slanje** (08.12.2026.). Ostale stavke menija se ne
  koriste.
- **Arhivska knjiga u Kancelarku je prazna** („Nema pronađenih unosa”). Odluka 3 iz 1.0 (uvoz ranijih upisa arhivske
  knjige iz Kancelarka) zato verovatno nema šta da uveze — pitanje K-6.
- U podešavanjima knjige uključena su polja OJ, „Prijem dokumenta/Firma”, „Slanje dokumenta/Firma” i „Klasifikaciona
  oznaka”; podrazumevana klasifikacija „Ne koristi”; e-arhiviranje i provera el. potpisa nisu uključeni; e-adresa za
  zavođenje nije napravljena.

Izvoz `delovodnik_info.xlsx` (7 kolona: Nazivi glavnih fajlova, Broj Podbroj, Predmet, Datum zavođenja u knjigu
dokumenata, Slanje dokumenta/Firma, Prijem dokumenta/Firma, Organizaciona Jedinica):

| | 2025 | 2026 (do 08.12.) |
|---|---|---|
| Upisa / brojevi | 16.243 / 1–16.243, bez praznina | 14.874 / 1–14.874, bez praznina |
| Period | 08.01.–30.12.2025. | 05.01.–08.12.2026. |
| Popunjeno „Prijem” / „Slanje” | 8.771 / 7.277 | 8.384 / 6.309 |
| Oba polja / nijedno | 203 / 398 | 211 / 392 |
| „Prijem” je broj OJ (interni akt) | 555 | 495 |
| OJ: najčešće | 41, 43, 44, 82, 42, 20, 81, 70 | 41, 43, 82, 44, 42, 20, 81, 70 |
| OJ: nepravilno ili prazno | 26 (`43+44`, `41/43`, `43Ц` …), prazno 11 | 24 (`41/43`, `43ПЦ`, `70ЕУР` …), prazno 5 |
| Ostalo | jedan prazan red (broj 5361) | — |

Šta iz toga sledi:

- **Broj je jedan niz po knjizi (godini), OJ je posebna kolona** — isto što i O-1 (`43-14875` = OJ + broj).
  Podbroj se ne koristi; „Nazivi glavnih fajlova” su u svakom redu isti kao predmet, pa se fajlovi verovatno ne prilažu.
- **Smer se ne upisuje:** popunjen „Prijem” znači ulazni akt, popunjeno „Slanje” izlazni. Postoje i oba i nijedno.
- Klasifikacija, rok čuvanja i razvod se ne vode u delovodniku.
- **Podaci su ćirilicom** (latinica u 15 i 58 redova); pretraga mora da nađe upis i kad se kuca latinicom.

#### Cilj

Arhiva u IMS ERP **zamenjuje Kancelarko u onome što se koristi**: knjige dokumenata (delovodnik), potpisivanje, slanje i
arhivska knjiga. Ekrani **liče na Kancelarko**: isti nazivi menija, kolona i dugmadi i isti raspored. Filteri, tema i
linkovi za preuzimanje ostaju po pravilima aplikacije (AGENTS, zamke 15–17). Ostalo iz Kancelarka se ne pravi.

#### Meni

| Kancelarko | Arhiva u IMS ERP | Napomena |
|---|---|---|
| Knjige dokumenata (+) | **Knjige dokumenata** (+ nova knjiga) | delovodnik; svaka godina je knjiga |
| Arhivska knjiga | **Arhivska knjiga** | zakonska obaveza, prepis do 30.04. |
| Dokumenti za potpisivanje | **Za potpisivanje** | koristi se |
| Dokumenti za odobravanje | uz potpisivanje, samo ako se koristi (K-1) | — |
| Dokumenti (+) | — | fajlovi su na upisu (glavni fajl i prilozi) |
| Adresar | **Partneri** — šifarnik partnera iz Ugovora (prečica u meniju) | Arhiva nema svoj adresar (odlučeno 08.12.2026.) |
| Lista kategorija dokumentarnog materijala | **Lista kategorija** (postoji) | za arhivsku knjigu |
| Fizičke lokacije | **Lokacije**, u podešavanjima | rubrika 9 arhivske knjige |
| Interna organizacija | — | registar organizacije već postoji |
| Pretraga | pretraga u knjizi i kroz sve knjige | latinica i ćirilica |
| Email zavođenje, Zavodni pečat | kasnije, ako zatreba (K-7) | danas se ne koriste |
| Kalendar, Oglasna tabla, Blagajna, Favoriti, Linkovi, Kontakt, Uputstva | ne prave se | ne koriste se |

Postojeća stavka „Pisarnica” prelazi u ekran „Zavedi dokument”.

#### Ekrani

1. **Knjige dokumenata** — spisak: naziv (npr. „Delovodnik 2026”), godina, broj upisa, sledeći broj, status (otvorena,
   zaključena, uvezena iz Kancelarka).
2. **Pregled knjige dokumenata** — kao u Kancelarku: naslov knjige; okvir „Uključeno je automatsko dodeljivanje
   brojeva. Sledeći broj: N”; dugmad „Zavedi dokument u knjigu dokumenata”, „Izvoz u Excel”, „Štampa”,
   „Podešavanja”; kolone **Broj – Podbroj | Predmet | Datum zavođenja u knjigu dokumenata | Organizaciona jedinica |
   Prijem dokumenta/Firma | Slanje dokumenta/Firma | Akcije**; 10/25/50/100 po strani; filteri: datum od–do, OJ,
   firma, ima fajl, čeka potpis, poslato. Izvoz u Excel ima iste kolone kao `delovodnik_info.xlsx`.
3. **Zavedi dokument** — Predmet, Datum zavođenja (danas), OJ (iz registra), Prijem dokumenta/Firma ili Slanje
   dokumenta/Firma (predlozi iz šifarnika partnera, može i tekst), Klasifikaciona oznaka (nije obavezna), glavni fajl i prilozi. Broj daje
   aplikacija (`zavedi()`, bez `MAX()+1`). Posle upisa forma ostaje otvorena za sledeći (oko 60 upisa dnevno).
4. **Detalj upisa** — podaci, fajlovi, podbroj (odgovor na isti predmet), istorija (ko, kada, šta); dugmad „Pošalji
   na potpis”, „Pošalji”, „Storniraj”.
5. **Za potpisivanje** — dokumenti koji čekaju potpis prijavljenog korisnika i istorija potpisanih.
6. **Arhivska knjiga** — kolone kao u Kancelarku, 11 rubrika obrasca: **Redni broj | Datum upisa | Godina nastanka |
   Sadržaj | Klasifikaciona oznaka | Rok čuvanja | Broj saglasnosti na listu kategorija | Količina dokumentarnog
   materijala | Prostorije i police/uređaji za skladištenje sa lokacijom | Broj i datum zapisnika | Primedba**;
   filteri „spremni za izlučivanje”, „treba poslati arhivu”, „poslato arhivu”, „uništeno”; Štampaj, Izvoz (Excel, PDF
   prepis). Upisuju se kategorije, ne pojedinačni dokumenti; redni broj se nastavlja iz godine u godinu.
7. **Adresar** — ne pravi se (odlučeno 08.12.2026.): firme se biraju iz šifarnika partnera u Ugovorima.

#### Podaci — izmene postojećeg kostura

| Šta | Promena |
|---|---|
| `Predmet` (upis) | dva polja kao u Kancelarku: `prijem_firma` i `slanje_firma` (tekst, predlozi iz šifarnika partnera), umesto jednog korespondenta; `smer` se izvodi iz njih; `oj_tekst` kako je upisano; `glavna_oj` nije obavezna za uvezene upise; `izvor` (aplikacija / Kancelarko); `pretraga` (latinica, mala slova, za pretragu nezavisnu od pisma) |
| `EvidencionaKnjiga` | uvezena knjiga je `istorijska` (samo čitanje) — polje postoji |
| Fajlovi | `Prilog` (glavni ili prilog, originalni naziv, SHA-256) u skladištu van `MEDIA_ROOT`, kao u Dokumentaciji SM |
| Firme | šifarnik partnera `ugovori.Partner` (Arhiva nema svoj adresar, 08.12.2026.) |
| Potpis | `ZahtevZaPotpis`: fajl, potpisnik, status, potpisani fajl, ishod provere potpisa, vreme |
| Slanje | `Otprema`: način (e-pošta, pošta, lično), primalac, adresa, vreme, ko je poslao, ishod |
| Arhivska knjiga | `UpisArhivskeKnjige`, `Lokacija` (već u planu, 7.3) |

#### Uvoz delovodnika iz Kancelarka

Komanda `import_delovodnik_kancelarko <xlsx> [--dry-run] [--izvestaj <xlsx>]`:

- knjiga se određuje po godini iz datuma; 2025. se uvozi kao zaključena, 2026. kao uvezena i **ponovo se uvozi** do
  prelaska;
- upis se prepoznaje po broju: ponovni uvoz dopunjuje i menja, **ništa ne briše**; tekst ostaje kako je upisan
  (ćirilica);
- OJ: broj centra se vezuje za registar organizacije; nepravilne vrednosti (`41/43`, `43ПЦ`, `2090`, prazno) ostaju kao
  tekst, bez veze, i idu u izveštaj;
- „Prijem” sa brojem OJ uvozi se kao interni akt;
- prazan red (2025, broj 5361) uvozi se kao prazan upis, da niz ostane ceo;
- izveštaj: broj upisa, praznine u nizu, nepravilne OJ, oba ili nijedno polje firme;
- **provera:** izvoz iz aplikacije za istu knjigu daje iste redove i vrednosti kao izvoz iz Kancelarka.

Fajlova u izvozu nema. Ako se u Kancelarku ipak prilažu, preuzimaju se posebno (K-3).

#### Potpisivanje i slanje — predlog prvog koraka

- **Potpis:** potpisnik preuzme PDF, potpiše ga svojim kvalifikovanim potpisom van aplikacije (program uz karticu i
  čitač) i vrati potpisani PDF; aplikacija proverava potpis i čuva oba fajla. Ne traži nabavku ni program na računarima.
  Potpis jednim klikom (udaljeni kvalifikovani potpis, odeljak 5.2) je kasniji korak, uz nabavku.
- **Slanje:** e-poštom iz aplikacije, sa potpisanim PDF-om, na e-adresu partnera iz šifarnika partnera; upisuju se vreme i ko je poslao.
  Aplikacija danas ne šalje e-poštu (`EMAIL_*` nije podešeno), pa treba nalog za slanje. Pošta i lična dostava se samo
  beleže (P-3 ostaje na papiru).
- Paragraf slanje i potpisivanje radi kroz **e-Poštar** (razmena dokumenata sa dokazom o prijemu); da li se on koristi
  i da li je potpis u njemu kvalifikovan — K-1 i K-2. Ako se koristi dokaz o prijemu, to je najveća razlika prema
  predlogu.

#### Faze (zamenjuju redosled iz 1.0)

| Faza | Šta | Gotovo kada |
|---|---|---|
| K1 | Izmene modela, uvoz 2025. i 2026., Knjige dokumenata i Pregled knjige (samo čitanje), izvoz u Excel | izvoz iz aplikacije je isti kao izvoz iz Kancelarka — **gotovo 08.12.2026.: 2025. i 2026. uvezeni u IMS_ERP, izvoz isti kao iz Kancelarka** (3.11, odeljak 5) |
| K2 | Zavođenje: Zavedi dokument, firme iz šifarnika partnera, fajlovi, štampa, podbroj, storno, prava (O-11) | probni rad na probnoj knjizi — **kod gotov 08.12.2026.** (3.11, odeljci 1, 2 i 6); probni rad čeka |
| K3 | Arhivska knjiga (faza 6a iz 1.0) | prepis za 2026. pripremljen pre 30.04.2027. — **kod gotov 08.12.2026.** (3.11, odeljak 7): 11 rubrika, lokacije, stvaralac, štampa, Excel, PDF prepis; uvoz ranijih upisa čeka K-6 |
| K4 | Potpisivanje i slanje | probni rad sa potpisnikom — **kod gotov 08.12.2026.** (3.11, odeljak 8): preuzmi – potpiši – vrati sa proverom potpisa (bez kriptografske), slanje e-poštom (isključeno do naloga) i zabeleška o slanju |
| Prelazak | poslednji uvoz tekuće godine iz Kancelarka, zatim zavođenje u aplikaciji od sledećeg broja | služba zavodi samo u aplikaciji |

**Zašto prelazak ne mora da čeka 01.01.2028.:** odluka 2 iz 1.0 pomerila je delovodnik da se knjiga ne bi delila
usred godine. Uz uvoz tekuće godine knjiga se ne deli — aplikacija nastavlja Kancelarkov niz. Kancelarko ostaje za
čitanje i kao rezerva dok aplikacija jednom ne pošalje prepis (U7).

#### Šta treba odlučiti

| # | Odluka | Predlog |
|---|---|---|
| 1 | Ponovo otvoriti O-2: uvoz delovodnika 2025. i 2026. i zamena Kancelarka za delovodnik | da |
| 2 | Datum prelaska | posle K2 i K4, jer se delovodnik, potpis i slanje koriste zajedno; cilj 01.04.2027. |
| 3 | Redosled | K3 (arhivska knjiga) pre K4, zbog roka 30.04.2027. |
| 4 | Potpis u prvom koraku | preuzmi – potpiši – vrati; udaljeni potpis kasnije |
| 5 | Nalog za slanje e-pošte iz aplikacije | IT, uz saglasnost Uprave |

#### Pitanja za arhivsku službu

| # | Pitanje |
|---|---|
| K-1 | Potpisivanje: koje dokumente, ko potpisuje, čime (kartica i čitač, telefon, „potpis mišem”); da li pre potpisa postoji odobravanje („Dokumenti za odobravanje”) |
| K-2 | Slanje: e-Poštar sa dokazom o prijemu ili obična e-pošta; kome se najčešće šalje; da li primalac preuzima dokument kroz Kancelarko |
| K-3 | Da li se uz upis prilaže fajl (izvoz kaže da ne); ako da, kako ih izvesti |
| K-4 | Podbroj se ne koristi — kako se odgovor vezuje za primljeni akt |
| K-5 | Klasifikaciona oznaka je uključena u podešavanjima — da li se ikad upisuje |
| K-6 | Arhivska knjiga je u Kancelarku prazna — gde se vodi i kako je poslat prepis za 2025. |
| K-7 | Ima li u Kancelarku drugih knjiga (rešenja, interni akti, ranije godine); izvoz za 2024. |
| K-8 | Ko radi u Kancelarku i ko šta sme („Privilegije knjige dokumenata”); do kada važi licenca |

### 1.0 Revizija 26.11.2026. — prvo arhivska knjiga

**Ovaj odeljak ima prednost nad rokovima u ostatku dokumenta.**

**Stanje na 26.11.2026.**

- Od 12.10.2026. nije ništa rađeno ni odlučivano. Dokumenti sa pitanjima (A–F za arhivsku službu, U1–U7 za upravu)
  **nisu poslati**, pa nema nijednog odgovora.
- Faza 1 postoji u kodu, ali nije u upotrebi: u bazi nema uvezene Liste kategorija, nijedne knjige i nijednog upisa
  (provereno 26.11.2026.). Probni rad nije počeo.
- Prošli su rokovi 31.10. (A, B, D; ponude za pečat i žig; skladište) i 15.11. (C, E; nacrt izmene pravilnika; uvoz
  Liste). Rokovi 30.11. (rešenja iz tačke 12b, ovlašćeni arhivar U5, ugovor za pečat) neće biti ispunjeni.
- Izvorni fajlovi iz fascikle `aRhiva-docs` (Lista kategorija, overeni PDF, izveštaj o spornim stavkama) ponovo su
  pronađeni 08.12.2026. u `Desktop/Docs/aRhiva-docs/`. Lista je uvezena u IMS_ERP sa saglasnošću (B1 rešeno: br.
  02-375/2 od 18.03.2022, pročitano sa pečata na overenom PDF-u).
- **U arhivskoj službi rade Fedota i Miloš** (podatak od 26.11.2026.); njima idu pitanja A1–A8 i B1. Da li baš oni
  rade u Kancelarku i ko je poslao prepis za 2025. — potvrditi sa njima. Arhivska knjiga se vodi **u papirnim
  knjigama i u Kancelarku**; moguće je da Kancelarko služi samo za slanje prepisa (nepotvrđeno). Ako su raniji upisi
  samo na papiru, „uvoz ranijih upisa” (odluka 3) znači prekucavanje, pa se obim odlučuje kad se vidi šta je u
  Kancelarku. Trag iz knjiženja: Paragraf Lex doo Novi Sad fakturiše krajem decembra na
  šifru posla `821001` Pravni i kadrovski poslovi (centar 82) — 69.190,00 din (28.12.2024.) i 70.290,00 din
  (28.12.2025, faktura 2525146-10), uz 8.280,00 din (25.12.2025, faktura 2525038-10). Iz knjiženja se ne vidi koja
  stavka je Kancelarko, a koja pravna baza; to piše u specifikaciji fakture. Naredna faktura se očekuje krajem
  decembra 2026.

**Odluke 26.11.2026.**

1. **Radi se samo arhivska knjiga (faza 6a).** Cilj: arhivska knjiga za 2026. upisana u aplikaciji i prepis poslat
   Državnom arhivu Srbije do 30.04.2027.
2. **Elektronski delovodnik se pomera na 01.01.2028.**, po pravilu iz odeljka 15 (odluke kasne posle 31.10; knjiga se
   ne deli usred godine). Za godinu dana se pomeraju faze 2 i 9, probni rad (jesen 2027.) i izmena pravilnika,
   korak 1 (doneti do 20.12.2027.). Faze 3–5 (overa, digitalizacija) ne počinju pre delovodnika; nabavka pečata i žiga
   nije pokrenuta.
3. **Arhivska knjiga u aplikaciji je cela knjiga:** svi raniji upisi se uvoze iz Kancelarka, a redni broj se
   nastavlja. Faza 6a zato dobija **uvoz ranijih upisa**, ne samo preuzimanje poslednjeg rednog broja. Razlog: u
   stare redove se kasnije upisuju izlučivanje i predaja (rubrike 10 i 11), pa Kancelarko ne može da se ugasi dok
   knjiga stoji na dva mesta.

**Redosled rada — arhivska knjiga** (rokovi su predlog)

| # | Šta | Ko | Rok | Zavisi od |
|---|---|---|---|---|
| 1 | Poslati pitanja A1–A8 i B1 Fedoti i Milošu (arhivska služba); potvrditi da oni rade u Kancelarku, na kom računaru i šta je plaćeno (specifikacije faktura Paragraf Lex) | IT | 02.12.2026. | — |
| 2 | Uvid u Kancelarko: izvoz cele arhivske knjige, snimci ekrana, primerak prepisa poslatog 2026. za 2025. sa propratnim dopisom, poslednji redni broj, kojim putem se šalje i ko potpisuje (A1–A5) | IT sa arhivskom službom | 09.12.2026. | 1 |
| 3 | ~~Lista kategorija i **broj i datum saglasnosti** Državnog arhiva (B1)~~ — **rešeno 08.12.2026.:** Lista od 10.03.2022, saglasnost br. 02-375/2 od 18.03.2022. | — | ✔ | — |
| 4 | Pitanje Državnom arhivu: da li prepis za 2026. ide preko eArhiv-a, u kom formatu, kako se dobija pristup i da li se učitava Lista (O-17, A6). Ovlašćenog arhivara određuje direktor (U5). | Arhivska služba, direktor | upit 11.12.2026; pristup 31.01.2027. | 2 |
| 5 | ~~Uvoz Liste u šifarnik, **cele, kako je odobrena**~~ — **urađeno 08.12.2026.** (aktivna verzija, 454 kategorije, 14 duplikata se ne nudi). Sporne stavke B2–B9 ne zadržavaju arhivsku knjigu: arhivar bira stavku pri upisu, a „preporučene” stavke trebaju tek delovodniku. Nacrt nove Liste za novu saglasnost — O-30. | IT | ✔ | 3 |
| 6 | Faza 6a u aplikaciji: `UpisArhivskeKnjige`, `Stvaralac`, ručni unos, **uvoz ranijih upisa**, izvoz po obrascu AK (Excel i PDF) | IT | 31.01.2027. | 2, 5 |
| 7 | Format za eArhiv, ako ga Državni arhiv traži | IT | 28.02.2027. | 4 |
| 8 | Upis materijala nastalog u 2026: papirni upisuje arhivar; za elektronski IT daje broj dokumenata i MB po kategoriji (SEF fakture, dokumenti iz aplikacije) | Arhivar, IT | 15.03.2027. | 6 |
| 9 | Uporedni prepis: aplikacija prema Kancelarku. Ako nije isti, 2026. se šalje iz Kancelarka. | Arhivar, IT | 31.03.2027. | 8 |
| 10 | Slanje prepisa Državnom arhivu Srbije | Arhivar; potpisuje ovlašćeno lice | 30.04.2027. | 9 |

**Uporedo, pre slanja prepisa:** rešenje o odgovornom stručnom licu (tačka 12b); izmena čl. 43 i 44 internog
pravilnika (arhivska knjiga se vodi u aplikaciji, 11 rubrika obrasca AK, Državni arhiv Srbije, dužni metri — O-29),
kao mala zasebna izmena; odluka da se Kancelarko ne otkazuje dok aplikacija jednom uspešno ne pošalje prepis (U7).

**Šta ova revizija ne odlaže.** Akti koje Zakon o arhivskoj građi traži nezavisno od aplikacije (tačke 12b, 12c,
12d, 17a, 17d) imaju svoje rokove, koji prolaze. Uprava treba da zna da su otvoreni.

**Šta od poslatih pitanja ostaje sada:** A1–A8 i B1. Ostalo (B2–B9, C, D, E, U3 korak 1) ide uz delovodnik, u 2027.

### 1.1 Kako čitati ovaj odeljak

Implementacija **ne čeka da sve bude rešeno**. Svaka faza traži samo deo odluka i dokumenata. Ono što nije potrebno
za tekuću fazu ne sme da je zaustavi. Zato su stavke grupisane po tome **pre koje faze** moraju biti spremne.

- **Vrsta** kaže šta se traži: *odluka* (neko mora da odluči i to zapiše), *dokument* (treba ga pribaviti ili
  pripremiti), *nabavka* (ugovor sa spoljnim pružaocem) ili *tehničko* (posao IT-a).
- **Ko** je predlog nosioca. Konačno zaduženje određuje Uprava.
- **Rok** je izveden iz datuma prelaska **01.01.2027**. Faze 1 i 2 i probni rad moraju da stanu u oktobar–decembar,
  pa su stavke za fazu 1 najhitnije.
- Oznake O-1 … O-30 su pitanja iz odeljka 14. Tamo je objašnjeno zašto je svako važno.

Kod može da počne odmah, bez ijedne odluke, sa delom koji od odluka ne zavisi: kostur aplikacije, šifarnik
kategorija sa uvozom i izveštajem o spornim stavkama, i brojač sa formatom iz podešavanja.

### 1.1a Šta je ostalo za faze 0, 1 i 2 (stanje 11.10.2026.)

Pitanja su poslata u dva dokumenta: **`dokumentacija/Arhiva - pitanja za arhivu.docx`** (arhivska služba, oznake A–F)
i **`dokumentacija/Arhiva - pitanja i izmene za upravu.docx`** (pravna služba, direktor, Olivera; oznake U).

**Odlučeno 05.10. i 11.10.2026.:** broj `{centar}-{redni broj}` bez klasifikacione oznake (O-1); popis akata,
poverljivi delovodnik i faks se ne vode (O-20, O-21, O-5); u modulu rade dve osobe, pristup dodeljuje administrator
aplikacije; elektronska potvrda prijema važi, a služba po želji vodi i papir (O-4); otprema poštom (P-3, knjiga
ekspedovane pošte) ostaje na papiru; el. pošta se ne štampa (O-22); rok čuvanja teče od nastanka dokumenta (O-6);
delovodnik menja samo arhivar (O-11); IMS podleže obavezama javnog sektora (O-26); Pravilnik o el. dokumentima ne
postoji i treba ga doneti (O-23); skenovi su u fascikli unutar aplikacije (tačka 6); Kancelarko se zamenjuje (O-31).

| Faza | Šta je ostalo | Ko | Pitanje | Rok |
|---|---|---|---|---|
| 0 | **Kancelarko**: šta tačno radi, šta se šalje Državnom arhivu, kako, ko potpisuje, licenca, izvoz arhivske knjige i poslednji redni broj (O-31, O-17) | Arhivska služba | A1–A7 | 31.10.2026. |
| 0 | **Lista kategorija**: broj saglasnosti; koju od dve iste stavke nudimo (14 parova); rok za račune; oznaka 426; rokovi od događaja; „trajno operativno”; personalni dosije (O-7) | Arhivska služba | B1–B9 | 31.10.2026. |
| 0 | **Rok čuvanja od nastanka dokumenta** — kako se računa za predmet sa više akata i za stavke sa događajem (O-6) | Arhivska služba; pisana potvrda direktora | C1–C3, U2 | 15.11.2026. |
| 0 | **Izmena internog pravilnika, korak 1**, uz ispravke nedoslednosti (12a, O-24) | Pravna služba; donosi generalni direktor | U3 | nacrt 15.11, doneto 20.12.2026. |
| 0 | Rešenje o odgovornom licu i o komisiji za popis (12b); plan mera zaštite (12c); obuka i provera (12d); izmena IU 03 (12) | Direktor, Olivera, arhivska služba | U4 | 30.11–31.12.2026. |
| 0 | Pravilnik o el. dokumentima — **ne postoji**, mora se doneti (O-23, 17a) | Pravna služba | U4 | 31.01.2027. |
| 0 | Ovlašćeni arhivar sa pristupom eArhiv-u (O-17, O-26) | Direktor | U5 | 30.11.2026. |
| 0 | Kopija van zgrade: gde (predlog: oblak) i da li to dozvoljava Zakon čl. 13 (O-25) | Uprava, pravna služba, IT | U6 | pre prvog skena |
| 1 | Uvoz Liste sa izborom preporučenih stavki (posle B1–B6) | IT | — | 15.11.2026. |
| 1 | Uloga arhivara: samo ona ima upis, storno, podbroj i zaključenje (O-11) | IT | D1 | pre probnog rada |
| 1 | Početak probnog rada; izlazni akti i automatski brojevi iz Kadrova | Arhivska služba | D2–D5 | 31.10.2026. |
| 2 | Ko bira kategoriju pri završetku predmeta (čl. 25 vs O-11) | Arhivska služba | D6 | 15.11.2026. |
| 2 | Dostavne knjige, primaoci po centru, knjiga računa, el. pošta, štambilj i nalepnica, P-3 iz aplikacije | Arhivska služba | E1–E7 | 15.11.2026. |
| 2 | `Kategorija.pocetak_roka`: podrazumevano „od nastanka dokumenta” umesto „od završetka predmeta” (migracija) | IT | — | faza 2 |

### 1.2 Odmah — pre faze 1 (pisarnica i delovodnik)

| # | Stavka | Vrsta | Ko | Rok | Zašto baš sada |
|---|---|---|---|---|---|
| 1 | ~~Format delovodnog broja~~ (O-1) — **odlučeno 05.10.2026.: ide postojeći način brojanja.** Jedan niz osnovnih brojeva za ceo Institut po godini, uz oznaku OJ (`43-15238`, podbroj `43-15238/2`); nema posebnog niza po OJ. To je podrazumevani format u aplikaciji. | odluka | — | ✔ | — |
| 2 | ~~Zamena sadašnjeg programa~~ (O-2) — **zatvoreno 05.10.2026.: programa za delovodnik nema**, `Delovodnik 2024.xlsx` je bio samo primer. Ništa se ne zamenjuje i ne uvozi; elektronski delovodnik počinje 01.01.2027. od broja 1. | odluka | — | ✔ | — |
| 3 | ~~Ko radi u modulu~~ — **zatvoreno 11.10.2026.:** u pisarnici rade dve osobe; pristup im dodeljuje administrator aplikacije, ne čeka se spisak. | — | — | ✔ | — |
| 4 | ~~Pravilnik o kancelarijskom i arhivskom poslovanju Instituta~~ (O-3) — **pribavljen 05.10.2026.** Važi pravilnik iz 2023 (odeljak 4.5); verzija iz 2005 je zamenjena. | dokument | — | ✔ | IU 03 treba uskladiti sa pravilnikom iz 2023 (tačka 12) |
| 4a | ~~Odluke iz pravilnika koje utiču na fazu 1~~ — **odlučeno 11.10.2026.:** popis akata se ne vodi, svaki akt se zavodi u delovodnik pod svojim brojem (O-20); poverljivi i strogo poverljivi delovodnik se ne vode (O-21); broj je samo `{centar}-{redni broj}`, bez klasifikacione oznake (dopuna O-1). | odluka | — | ✔ | — |
| 5 | **Sporne stavke Liste kategorija** (O-7): Lista je **odobrena od Državnog arhiva** i ne menja se; arhivar samo bira koju od dve iste stavke aplikacija nudi, rok za račune, oznaka 426, događaj od kog teče rok, „trajno operativno” (izmenjeno 11.10.2026.; spisak u dokumentu za arhivu, B1–B9) | dokument | Arhivista | 31.10.2026. | Uvozi se u šifarnik u fazi 1. Ispravke same Liste idu u njenu sledeću verziju (O-30). |
| 5a | ~~Status IMS-a kao korisnika javnih sredstava~~ (O-26) — **odlučeno 11.10.2026.: IMS podleže** obavezama javnog sektora (JBKJS 81541). Pisano odobrenje Državnog arhiva za uništenje je zakonska obaveza; predaja ide kako traži Državni arhiv (5b). | odluka | — | ✔ | — |
| 5b | **Slanje Državnom arhivu do 30.04 i eArhiv** (O-17, O-31): danas to radi program Kancelarko — „nešto se potpiše i pošalje” (11.10.2026.). Utvrditi šta se tačno šalje, kojim putem, ko potpisuje i ko ima pristup eArhiv-u (pitanja A1–A7); ovlašćeni arhivar sa pristupom (U5) | odluka, dokument | Arhivska služba, direktor | odgovori 31.10.2026; predaja do 30.04.2027. | Faza 6a mora da proizvede isto što danas daje Kancelarko |
| 6 | **Skladište na lokalnom Windows serveru** — **odlučeno 11.10.2026.: fascikla unutar direktorijuma aplikacije** (van `MEDIA_ROOT`, ne servira se kao `/media/`, isporuka koda je ne sme brisati), sa rezervnom kopijom na **drugom disku ili uređaju** u Institutu; kopija van zgrade je obavezna mera, a gde — još nije odlučeno, predlog je oblak (O-25, U6) | tehničko | IT | 31.10.2026. | Pisarnica skenira od prvog dana probnog rada |
| 7 | ~~Izvozi delovodnika za 2025. i 2026.~~ — **nisu potrebni** (O-2): nema programa iz kog bi se izvozilo, a nova godina 2027. počinje novim nizom. Za probni rad pisarnica upisuje deo pošte i u aplikaciju, uporedo sa sadašnjim načinom vođenja. | — | — | ✔ | — |

### 1.3 Do kraja godine — pre faze 2 (tok predmeta) i pre prelaska

| # | Stavka | Vrsta | Ko | Rok | Zašto |
|---|---|---|---|---|---|
| 8 | ~~Elektronska potvrda prijema~~ (O-4) — **odlučeno 11.10.2026.: može**; služba po svom izboru i dalje vodi i papirnu dostavnu knjigu. **Otprema poštom (P-3, knjiga ekspedovane pošte) ostaje na papiru.** | odluka | — | ✔ | Šta tačno aplikacija štampa: pitanja E1–E2 |
| 9 | ~~Faks~~ (O-5) — **zatvoreno 11.10.2026.: faks se ne koristi**, knjiga faks poruka se ne vodi. | odluka | — | ✔ | — |
| 10 | **Pravilo za početak roka čuvanja** (O-6) — **odlučeno 11.10.2026.: od nastanka dokumenta**. Ostaje pisana potvrda direktora (U2) i odgovori arhive za predmet sa više akata i stavke sa događajem (C1–C3) | odluka | Direktor, arhivista | 15.11.2026. | To je formula. Iz nje se računa datum izlučivanja. |
| 11 | ~~Brisanje zapisa zavedenih u delovodnik~~ (O-11) — **odlučeno 11.10.2026.: delovodnik ne sme niko da dira osim arhivara.** Zapis zaveden u delovodnik ne može se obrisati u drugom modulu dok ga arhivar ne stornira. | odluka | — | ✔ | Menja druge module u fazi 4 |
| 12 | **Obuka i izmena IU 03** (novi prilozi su ekrani i štampe iz sistema; poziv na pravilnik iz 2023 umesto 2005) | dokument | Arhivska služba | 20.12.2026. | Uslov za prelazak 01.01.2027. |
| 12a | **Izmena internog pravilnika, korak 1 — elektronski delovodnik i tok predmeta** (odeljak 4.6, tabela A): el. evidencije, el. potvrda prijema, el. pošta bez štampe, el. štambilj, razvod i rokovnik u aplikaciji, ispravke nedoslednosti; spisak član po član u dokumentu za upravu (U3) | dokument | Pravna služba, arhivska služba; donosi generalni direktor | nacrt 15.11.2026, doneto 20.12.2026. | Stupa na snagu pre prelaska 01.01.2027 (8. dan od objave na oglasnoj tabli, kao izmena iz 2023) |
| 12b | **Rešenje o odgovornom stručnom licu** za zaštitu arhivske građe i dokumentarnog materijala i **rešenje o komisiji za popis** dokumentarnog materijala za otpis (dodato 07.10.2026.) | dokument | Generalni direktor | 30.11.2026. | Zakon čl. 9 i 14; kazne do 2.000.000 din za pravno lice. Tačka 3 daje samo imena, a traži se formalni akt. |
| 12c | **Plan mera zaštite** arhivske građe i dokumentarnog materijala za slučaj katastrofa i vanrednih situacija (Zakon čl. 21) | dokument | Arhivska služba, IT, služba BZR | 31.12.2026. | Zakonska obaveza koje plan nije imao. Vezan za kopiju van zgrade (O-25). |
| 12d | **Obuka i provera stručne osposobljenosti** zaposlenih koji upravljaju dokumentima (Zakon čl. 9), uz evidenciju ko je obučen | dokument | Arhivska služba | 20.12.2026. | Šire od tačke 12: traži se i provera, ne samo obuka |
| 12e | **Arhivska knjiga za 2026.**: popis materijala nastalog u 2026. po 11 rubrika obrasca AK, sa količinom i lokacijom i za el. materijal | dokument | Arhivista | upis do 30.04.2027. | Unosi se u fazi 6a (odeljak 12); prepis ide nadležnom arhivu do 30.04.2027 (tačka 5b) |

### 1.4 Pokrenuti sada, potrebno pre elektronske overe (faze 3 i 4)

Nabavka i pravila traju, pa ove stavke treba pokrenuti odmah, iako se overa razvija tek posle delovodnika.

| # | Stavka | Vrsta | Ko | Rok | Zašto |
|---|---|---|---|---|---|
| 13 | **Zahtev za ponudu:** kvalifikovani elektronski pečat Instituta (udaljeni ili na tokenu za server) i kvalifikovani vremenski žig, uz **testni nalog** | nabavka | Nabavka, IT | ponude 31.10.2026, ugovor 30.11.2026. | Bez testnog naloga potpisni servis ne može da se razvija. Bez ugovora nema overe. |
| 14 | **Budžet** za pečat i žig, po komadu ili paušalno (O-18) | odluka | Uprava | uz ponude | Odlučuje između udaljenog pečata i tokena |
| 15 | **Odluka o ovlašćenim licima** za overu istovetnosti i za korišćenje pečata | odluka | Direktor | 30.11.2026. | Zakon traži ovlašćeno lice (ZEDEIUP čl. 11) |
| 16 | **Koji akti traže lični potpis direktora**, a gde je dovoljan pečat (O-15) | odluka | Pravna služba | 30.11.2026. | Određuje da li treba i udaljeni lični potpis |
| 17 | **Interna pravila za pouzdano elektronsko čuvanje** (dopuna IU 03) i **procena rizika** | dokument | Arhivska služba, IT, pravna služba | 31.12.2026. | Pravilnik čl. 2 i 8. Mora postojati pre prvog overenog dokumenta. |
| 17a | **Pravilnik o načinu evidentiranja, zaštite i korišćenja elektronskih dokumenata Instituta** (O-23) — interni pravilnik čl. 3 se poziva na njega, a **on ne postoji** (11.10.2026.). Mora se doneti; može se spojiti sa izmenom korak 2 (17b). | dokument | Pravna služba, arhivska služba | 31.01.2027. | Obavezan opšti akt po Zakonu čl. 14. Pre faza 3–5. |
| 17c | **U interna pravila (tačka 17) upisati:** trenutak od kog počinje pouzdano el. čuvanje i obavezu da se dokument potpisan kvalifikovanim potpisom ili pečatom **pripremi za čuvanje pre isteka sertifikata potpisnika** (dodato 07.10.2026.) | dokument | Arhivska služba, pravna služba | 31.12.2026. | Mišljenje Ministarstva informisanja i telekomunikacija od 25.12.2023. (Vojkan, sl. 50–51): oba pitanja uređuje interni akt. Odnosi se na slučaj C (SEF, el. potpisani ugovori). |
| 17d | **Akt o bezbednosti IKT sistema i odluka o licu odgovornom za informacionu bezbednost** — bez obzira na ishod O-19 | dokument | Uprava, IT | 31.12.2026. | Navedeni među internim aktima za el. arhiviranje (Olga, sl. 60); Uredba 116/23 čl. 9 traži mere zaštite za softver u kome se arhivira |
| 17b | **Izmena internog pravilnika, korak 2 — elektronski potpis, pečat, overa i čuvanje** (odeljak 4.6, tabela B), zajedno sa tačkama 15, 17 i 17a | dokument | Pravna služba, arhivska služba, IT; donosi generalni direktor | 31.01.2027. | Pre prvog overenog dokumenta (faza 4) |
| 18 | **Vođenje sistema za čuvanje po pravilima ISO/IEC 27001** (O-12), bez obaveznog sertifikata | odluka | Uprava, IT | 31.12.2026. | **Obavezno**, jer se sve čuva na lokalnom serveru (Pravilnik čl. 8); pružalac kao zamena ne postoji |
| 19 | **Preduslovi u aplikaciji** (odeljak 11): `DEBUG`, zaštita `/media/`, lozinke van repozitorijuma, probno vraćanje iz kopije | tehničko | IT | pre faze 4 | Pre prvog dokumenta sa pravnom snagom |
| 20 | **SEF e-fakture** (O-16): arhiviramo ih sami ili se oslanjamo na SEF | odluka | Finansije | 31.01.2027. | Potrebno za povezivanje SEF faktura. Prema prezentaciji (Vojkan, sl. 20), SEF čuva fakture privatnog sektora 10 godina — **proveriti**. |
| 20a | **SEF: čuvati izvorni UBL XML**, ne samo PDF (dodato 07.10.2026.). Danas se čuva samo PDF prikaz (`finansije/sef_models.py`, polje `pdf`); UBL se čita, ali se ne čuva. | tehničko | IT | pre faze 4 (SEF) | Izvorni el. dokument je UBL; binarni format je pogodan za dugoročno čuvanje ako nije nastao konverzijom (Uredba 86/2018 čl. 13) |

### 1.5 Tokom 2027.

| # | Stavka | Vrsta | Ko | Rok | Pre faze |
|---|---|---|---|---|---|
| 21 | **Obim skeniranja** (O-8, O-14): svaki ulazni akt ili samo neke vrste; da li i zatečena arhiva | odluka | Uprava, arhivska služba | 31.01.2027. | 5 |
| 21a | **Mišljenje nadležnog arhiva pre digitalizacije** (Zakon čl. 9: mišljenje se pribavlja pre mera kao što su digitalizacija, mikrofilmovanje, preseljenje, adaptacija prostorija) — dodato 07.10.2026. | dokument | Arhivista | zahtev 31.12.2026. | 5 (uslov za početak skeniranja sa overom) |
| 22 | ~~**eArhiv** (O-17): da li je IMS obveznik, rok 31.03.2027.~~ — **izmenjeno 07.10.2026.: rok „odmah”, premešteno u 1.2 (tačka 5b)** — vidi 4.7 | — | — | — | — |
| 23 | ~~Uništenje papira posle digitalizacije~~ (O-13) — **zatvoreno 05.10.2026.:** papir se ne uništava, jer se čuva lokalno, bez kvalifikovanog pružaoca | — | — | ✔ | — |
| 24 | ~~Kvalifikovani pružalac čuvanja~~ — **ne koristi se** (sve na lokalnom serveru) | — | — | ✔ | — |
| 24a | **Spoljna rezervna kopija** (O-25): kopija van zgrade je **obavezna mera** (izmenjeno 07.10.2026. — vidi 4.7); odlučuje se samo gde i kako (drugi objekat, iznajmljen prostor, oblak) i koliko često. Preporuka iz prezentacije je najmanje jednom u 24 h, na geografski drugoj lokaciji — to je preporuka, ne propis. | odluka | Uprava, IT | 31.03.2027. | 7 |
| 25 | **Komisija za izlučivanje** (O-10); nadležni arhiv je Državni arhiv Srbije, a njegovo pisano odobrenje za uništenje je zakonska obaveza (O-26, 11.10.2026.). Rešenje o komisiji za popis donosi se ranije (tačka 12b). | odluka | Direktor | 30.06.2027. | 8 |

### 1.6 Nezavisno od arhive: Zakon o informacionoj bezbednosti (O-19)

Zakon o informacionoj bezbednosti iz 2025. u čl. 6 navodi **naučnoistraživačke institucije** kao operatore važnih
IKT sistema. Ako je Institut registrovan kao naučnoistraživačka institucija, i ako ispunjava kriterijume veličine
koje Vlada tek treba da propiše, obaveze važe za ceo IT Instituta, a ne samo za arhivu:

- upis u registar operatora;
- odgovorno lice za informacionu bezbednost;
- mere upravljanja rizikom;
- prijava incidenta u roku od 24 časa.

Prema objavljenom sažetku zakona, rok za procenu rizika je 30.04.2027, što treba proveriti u tekstu zakona.
Procena rizika i mere iz tačaka 17 i 18 mogu da posluže za oba propisa. Nosilac je Uprava sa IT-om.

**Dopuna 07.10.2026.:** akt o bezbednosti IKT sistema i lice odgovorno za informacionu bezbednost donose se **bez
obzira na ishod O-19** (tačka 17d), jer se traže i za elektronsko arhiviranje (Uredba 116/23 čl. 9, odeljak 4.7).

---

## 2. Principi

1. **Arhiva ne duplira dokumente koji već postoje u aplikaciji.** Rešenje, ugovor, predmet nabavke ili disciplinski
   postupak ostaju u svom modulu. Arhiva čuva upis u delovodnik i **vezu** ka tom zapisu, uz snimak osnovnih podataka.
2. **Delovodni broj daje samo arhiva**, a ostali moduli ga traže preko servisa.
3. **Lista kategorija je šifarnik, a ne tekst.** Svaki predmet dobija kategoriju, iz nje klasifikacionu oznaku i rok
   čuvanja, a iz roka čuvanja datum izlučivanja.
4. **Brojevi se nikad ne brišu i ne koriste ponovo.** Pogrešan upis se stornira uz napomenu.
5. **Overu radi samo potpisni servis**, nikad korisnički računar. Svaka upotreba pečata se beleži.
6. **Ništa se ne overava bez provere.** Sken prolazi kontrolu drugog lica pre nego što uđe u paket overe.
7. **Aplikacija ne briše overene dokumente.** Uklanjaju se samo kroz izlučivanje, uz saglasnost nadležnog arhiva.
8. **Elektronski rad je pravilo, papir izuzetak.** Evidencije, potvrde prijema, razvod, rokovnik, zapisnici i
   arhivska knjiga vode se u aplikaciji; prijava korisnika i dnevnik zamenjuju potpis u knjizi, a kvalifikovani
   el. potpis ili pečat zamenjuje svojeručni potpis i otisak pečata. Interni pravilnik se tome prilagođava (4.6).

Važe i pravila sistema (AGENTS.md): ništa se ne upisuje u nasleđene `dbo.*` objekte, ništa ne ide u modul
`naplata`, a formula za rok čuvanja traži pisanu potvrdu.

---

## 3. Šta propisi traže

| Propis | Odredba | Šta znači za nas |
|---|---|---|
| Zakon o el. dokumentu, el. identifikaciji i uslugama od poverenja (ZEDEIUP) | čl. 10 | Sken papirnog dokumenta je **kopija**, ne original. |
| ZEDEIUP | čl. 11 | Digitalizovani akt ima dokaznu snagu originala kada **istovetnost sa originalom** potvrdi ovlašćeno lice kvalifikovanim el. potpisom ili pečatom. To je „overa“. |
| ZEDEIUP | čl. 51, 53 | Kvalifikovani el. pečat daje pretpostavku celovitosti i porekla. Kvalifikovani vremenski žig daje pretpostavku tačnog vremena. |
| ZEDEIUP | čl. 62 | Pouzdano el. čuvanje: tokom celog čuvanja mora se moći dokazati validnost potpisa. |
| ZEDEIUP | čl. 63 st. 4 | Ako se dokument čuva **u okviru kvalifikovane usluge el. čuvanja**, a period usluge pokriva propisani rok, **izvorni dokument može biti uništen**, osim ako nije drugačije propisano. |
| Pravilnik o uslovima i tehnološkim rešenjima za pouzdano el. čuvanje | čl. 1, 2 | Važi za **svakoga ko vrši pouzdano čuvanje** (rukovalac čuvanja), ne samo za kvalifikovane pružaoce. Čuvanje se vrši po **internim pravilima**. |
| Pravilnik | čl. 4 | Formati: **PAdES (ETSI EN 319 142)**, XAdES, CAdES ili ASiC-S. Nivo **B-LTA**. |
| Pravilnik | čl. 5 | Pri početku čuvanja: vremenski žig, provera potpisa, prikupljanje podataka o validnosti (lanac, opoziv), žig na heš. |
| Pravilnik | čl. 7 | **Obavezna ponovna dopuna** pre isteka sertifikata poslednjeg žiga ili slabljenja algoritama. |
| Pravilnik | čl. 8 | Informacioni sistem za čuvanje vodi se **u skladu sa ISO/IEC 27001**. **Sertifikat se ne traži.** Visok nivo zaštite. Mere su opisane u internim pravilima. |
| Uredba o uslovima za pripremu dokumenata za pouzdano el. čuvanje | čl. 5–7 | Digitalizacija, konverzija ili provera. **Kontrola kvaliteta ne sme zavisiti od jedne osobe ni jedne komponente.** |
| Ista Uredba | čl. 10, 12, 13 | Kvalifikovani potpis ili pečat + žig pri pripremi. **Dnevnik radnji.** Formati: **PDF/A (ISO 19005)**, TIFF, JPEG, PNG, JPEG2000, PDF/E. |
| Uredba o tehničko-tehnološkim zahtevima za čuvanje arhivske građe | čl. 5 | **15 obaveznih metapodataka** (odeljak 7.5). Arhivska knjiga u el. obliku. |
| Zakon o arhivskoj građi i arhivskoj delatnosti | čl. 6 | Arhivska građa se čuva **trajno u obliku u kom je nastala**. Papirni original materijala bez trajnog roka sme se uništiti. |
| Isti zakon | čl. 13 | **El. arhivska građa pre predaje nadležnom arhivu može se privremeno dati na čuvanje samo državnom organu ili kvalifikovanom pružaocu el. čuvanja.** |
| Isti zakon | čl. 9, 14, 16, 17–18 | Arhivska knjiga i prepis do 30. aprila. Lista kategorija uz saglasnost. Izlučivanje samo uz pismenu saglasnost. Predaja posle 30 godina. Kazne do 2.000.000 din. **Dopuna 07.10.2026.:** po prezentaciji (Olga, sl. 54, 57) pisano odobrenje za uništenje (čl. 16) traži se samo od javnog sektora, ne od privrednih subjekata — **IMS podleže (O-26, 11.10.2026.)**, pa odobrenje važi i po zakonu i po internom pravilniku (čl. 51). |
| Isti zakon (iz prezentacija, 07.10.2026.) | čl. 9 | Odgovorno stručno lice; **mišljenje nadležnog arhiva pre** digitalizacije, mikrofilmovanja, preseljenja, adaptacije; izdvajanje bezvrednog materijala u roku od godinu dana od isteka roka; stručni nadzor arhiva; obaveštenje arhivu o promenama u roku od 30 dana; **obuka i provera stručne osposobljenosti**. Kazne za odgovorno lice 5.000–150.000 din. |
| Isti zakon | čl. 14 | Tri opšta akta: o evidentiranju, klasifikovanju, arhiviranju i čuvanju; Lista kategorija; **o evidentiranju, zaštiti i korišćenju el. dokumenata** (O-23) |
| Isti zakon | čl. 21 | **Plan mera zaštite** za slučaj katastrofa i vanrednih situacija (tačka 12c) |
| Pravilnik o obrascu arhivske knjige (34/22) | — | Obrazac „AK” sa **11 rubrika**. Za el. materijal: u „količinu” ide **format i memorijski kapacitet**, u „prostorije/uređaje” **vrsta uređaja i lokacija**. Jedna knjiga za papir i el. materijal (faza 6a). |
| Uredba o tehničko-tehnološkim zahtevima (116/23) | čl. 2 st. 3 | Materijal **bez trajnog roka**: kvalifikovani potpis ili pečat; prema prezentaciji vremenski žig nije obavezan (Olga, sl. 33) |
| Ista Uredba | dužnosti stvaraoca (Olga, sl. 40–42) | Podaci o **stvaraocu** u softveru (MB, naziv, sedište, OJ, ovlašćeno lice); 15 metapodataka sa propisanim vrednostima statusa; **vernost i tačnost metapodataka potvrđuje se kvalifikovanim potpisom ili pečatom**. Lista, zahtev za uništenje i predaja trajnog materijala šalju se u eArhiv preko portala eUprava — IMS podleže (O-26); kako se danas šalje: O-17, O-31. Broj člana **proveriti**. |
| ZEDEIUP | čl. 12 | **Odštampani primerak el. dokumenta** ima snagu originala ako je štampan pod nadzorom ovlašćenog lica i potvrđen svojeručnim potpisom, uz naznaku da je reč o odštampanom primerku |
| ZEDEIUP | čl. 14 | Svaki primljeni el. dokument je poseban dokument, osim ako je primljen istovetan dokument i primalac je to znao ili morao znati |
| ZEDEIUP | čl. 61 | Priprema za čuvanje: dopune, zabeleške i podaci o radnjama **čuvaju se odvojeno od izvornog dokumenta**; za rok duži od 5 godina — format za dugoročno čuvanje |
| Uredba o pripremi dokumenata (86/2018) | čl. 13 | Formati: PDF/A, **UTF-8** (čist tekst), TIFF, JPEG, PNG, JPEG2000, **SVG**, PDF/E; **binarni format** (npr. UBL XML) ako nije nastao digitalizacijom ili konverzijom |
| Mišljenje Ministarstva informisanja i telekomunikacija od 25.12.2023. (Vojkan, sl. 49–52) | — | **Interni akt određuje trenutak početka pouzdanog čuvanja**; dokument potpisan kvalifikovanim potpisom priprema se **pre isteka sertifikata potpisnika**; žig sme da glasi na stvaraoca ili na isporučioca softvera |
| Zakon o informacionoj bezbednosti (2025) | čl. 6 | Naučnoistraživačke institucije su operatori **važnih IKT sistema**. Obaveze važe za ceo IT Instituta (odeljak 1.6). |
| **Interni pravilnik o arhivskom poslovanju (2023)** | čl. 14, 4 | Delovodnik se sme voditi elektronski; arhivska knjiga i u el. obliku. |
| Interni pravilnik | čl. 48 st. 3 | Papir **bez trajnog roka** sme se uništiti pre isteka roka **tek posle digitalizacije i samo uz kvalifikovanu uslugu el. čuvanja**. Sopstveni server za to nije dovoljan (O-13). |
| Interni pravilnik | čl. 51–53 | Izlučivanje i predaja idu **Državnom arhivu Srbije**; predaja posle 30 godina, svake pete godine. |

**Posledice za arhitekturu:**

- **Sopstveni server je dozvoljen**, pa se sve čuva na lokalnom Windows serveru (odluka 05.10.2026.), uz interna
  pravila i vođenje sistema po pravilima ISO/IEC 27001 (odeljak 5.4).
- **Trajna građa:** papirni original je arhivska građa i ostaje u arhivi do predaje Državnom arhivu Srbije; sken na
  serveru je radna kopija. Čl. 13 Zakona o arhivskoj građi ograničava samo **davanje** el. građe drugome na čuvanje
  (samo državnom organu ili kvalifikovanom pružaocu) — mi je ne dajemo nikome, nego čuvamo sami do predaje.
  **Proveriti sa pravnom službom** za akte koji nastaju samo elektronski, a imaju trajan rok.
- **Uništenje papira** posle digitalizacije dozvoljeno je samo uz kvalifikovanu uslugu čuvanja (ZEDEIUP čl. 63 st. 4,
  interni pravilnik čl. 48 st. 3). Pošto je ne koristimo, **papir se ne uništava** (O-13 zatvoreno).

> Tekstovi propisa čitani su sa paragraf.rs. Brojeve članova treba proveriti u važećoj verziji pre nego što uđu u
> interna pravila.

---

## 4. Zatečeno stanje

### 4.1 Evidencione knjige po IU 03

| Knjiga | Rubrike (uputstvo ili obrazac) | U sistemu |
|---|---|---|
| **Delovodnik** (Prilog 1) | osnovni broj / prenos, predmet, podbroj, datum prijema, pošiljalac, broj i datum akta pošiljaoca, OJ, razvod (datum, oznaka) | Osnovna tabela. „Prenos“ je veza ka predmetu iz prethodne godine. |
| **Dostavna knjiga** (Prilog 2) | datum zavođenja, delovodni broj, pošiljalac, primalac, datum razvođenja, potpis primaoca | Elektronska potvrda prijema (korisnik i vreme); služba po izboru vodi i papir (O-4, 11.10.2026.). Knjige po OJ, uz dve posebne: za direktora, i za finansijskog direktora i direktora opštih poslova. |
| **Prijemna knjiga P-3 PTT** (Prilog 3) | redni broj, prijemni broj, primalac, odredišna pošta, vrednost, masa, otkupnina, poštarina | **Ostaje na papiru** (11.10.2026.). Aplikacija beleži otpremu uz akt; da li štampa list P-3 — pitanje E2. |
| **Knjiga ulaznih faktura** (Prilog 4) | od koga, datum i broj fakture, iznos, rok plaćanja, plaćeno … | **Izveštaj** nad podacima Nabavke i Finansija (EUF, SEF). Pisarnica dopisuje samo datum prijema i delovodni broj za papirne fakture. |
| **Knjiga faks poruka** (Prilog 5) | redni broj, OJ, faks, firma, broj strana | **Ne vodi se** — faks se ne koristi (O-5, 11.10.2026.) |

Knjige se vode za kalendarsku godinu. **Zaključenje** je akcija u sistemu: broj akata, korisnik, vreme i službena
zabeleška. Posle nje je knjiga samo za čitanje.

**Neslaganje u IU 03:** slika uz Prilog 2 je obrazac otpreme (datum otpreme, broj preporuke, poštarina), a ne
dostavna knjiga iz tačke 4.1.2. Sistem ima obe evidencije, a uputstvo treba ispraviti.

### 4.2 Delovodnik danas (primer: `Delovodnik 2024.xlsx`)

Delovodnik se danas ne vodi u programu; tabela za 2024. je primer kako izgleda vođenje. Program **Kancelarko** se
koristi za ono što se do 30. aprila šalje Državnom arhivu (O-31, 11.10.2026.). Iz tabele:

- **15.056 upisa** godišnje, oko 60 po radnom danu, najviše 149 u danu. **Unos mora biti brz.**
- Stvarno se popunjavaju samo: broj, predmet, datum, OJ i jedno od polja „Prijem/Firma“ (ulazni akt) ili
  „Slanje/Firma“ (izlazni akt).
- **Razvod, kategorija, klasifikaciona oznaka, rok čuvanja i predaja arhivi su prazni u svih 15.056 redova.** Bez
  kategorije nema roka, a bez roka nema izlučivanja. Novi modul **traži kategoriju** najkasnije pri završetku predmeta.
- OJ je broj centra (41, 43, 44, 82, 42, 20 …), uz nepravilne vrednosti (`43+44`, `41MD S`, `20/44`, `43HI`) i 17
  praznih. U novom sistemu OJ se bira iz registra organizacije.
- Broj je jedan niz za ceo Institut, a OJ je posebna kolona. **Taj način brojanja ostaje** (O-1, 05.10.2026.).

### 4.3 Brojevi u aplikaciji danas

- **Kadrovi → Zahtevi** imaju sopstveni brojač (`BrojacZahteva`) i broj `{centar}-{redni broj u godini}`, npr.
  `43-17`. **Rešenje** dobija podbroj zahteva (`43-17/1`). Ovo je već oblik delovodnog broja (oznaka OJ + broj iz
  jednog niza), pa arhiva preuzima brojač, a format se ne menja. Od 01.01.2027. zahtevi dobijaju broj iz delovodnika.
- `PutniNalog` dobija broj kao `MAX()+1`. Arhiva to ne preuzima (odeljak 8), ali se ne ugleda na taj obrazac.
- Disciplinski postupak nema broj.

### 4.4 Lista kategorija — pre uvoza

| # | Zapažanje | Posledica |
|---|---|---|
| 1 | Klasifikaciona oznaka stoji samo u zaglavlju grupe. Ista oznaka važi za više grupa (**20**, **82**). | Model ima **Grupu** kao zaseban nivo. |
| 2 | Ponovljene stavke: 75 = 96, 79 = 99, 80 = 100, 13 ≈ 138/139, 16 ≈ 10 | Uvoze se kako jesu, sa oznakom duplikata. Arhivista bira „preporučenu“. |
| 3 | **Protivrečni rokovi:** računi 10 godina (194, 195) i 5 godina (209, 210, 294, 295) | Odluka pre uvoza. Institut je obveznik PDV-a, pa verovatno 10 godina. |
| 4 | Rokovi nisu samo „N godina“: *trajno*, *trajno operativno*, *od isteka zakupa*, *po okončanju*, *nakon prestanka važenja* … | Rok = broj godina (ili trajno) + **događaj od kog teče** |
| 5 | Oznaka **426** ne liči na ostale | Proveriti |
| 6 | Lista važi uz saglasnost Državnog arhiva | Šifarnik ima verziju, datum važenja i broj saglasnosti. Stare stavke se ne brišu. |
| 7 | Za overu svaka kategorija treba oznaku *dozvoljen el. original* (akt sme da nastane i postoji samo elektronski) | Jedno polje u šifarniku, popunjava arhivista uz pravnu proveru. Oznake „trajno → pružalac” i „papir se sme uništiti” otpadaju (sve lokalno, papir se ne uništava). |
| 8 | Lista može imati i kolonu **vrsta nosača zapisa** (papir / el.), Olga, sl. 50 (dodato 07.10.2026.) | Poželjno uz novu verziju Liste (O-30) |
| 9 | Klasifikacione oznake su oznake OJ (20, 41, 43 …), ne grupe 0–9 iz Uredbe o klasifikaciji 14/2023 | Uredba važi za organe uprave i imaoce javnih ovlašćenja; da li i za IMS — O-26, O-30 |

---

### 4.5 Interni pravilnik o arhivskom poslovanju (2023) — poređenje sa planom

Pribavljen 05.10.2026. (O-3). Dva PDF-a „Pravilnik o kancelarijskom i arhivskom poslovanju” su isti fajl, akt
Upravnog odbora od 05.12.2005, i **zamenjeni su**. Važi pravilnik br. 20-16153 od 07.12.2021, sa izmenom od
24.02.2023 (doneo generalni direktor, po Zakonu o arhivskoj građi iz 2020).

**Šta pravilnik potvrđuje u planu:** elektronski delovodnik i el. arhivska knjiga (čl. 14, 4); osnovni broj i
podbroj, „prenos” iz prethodne godine (čl. 15, 17); zaključenje delovodnika 31.12 sa službenom zabeleškom (čl. 16);
obrađivač pri završetku upisuje rok čuvanja iz Liste (čl. 25) — u planu **obavezna kategorija**; pomoćne evidencije
(interna dostavna knjiga, dostavna knjiga za poštu, knjiga računa, čl. 14 i 21); Lista uz saglasnost arhiva i popis
za izlučivanje (čl. 47, 51).

**Šta pravilnik traži, a plan do sada nije imao** (dopunjeno u odeljcima 7, 9, 10 i 14):

| # | Obaveza | Član | U planu |
|---|---|---|---|
| 1 | **Popis akata**: za masovne akte iste vrste (uverenja, potvrde, **rešenja o godišnjim odmorima**, radni nalozi, bolovanja) na početku godine se rezervišu prvi osnovni brojevi i vodi „popis akata”; na kraju godine se u delovodnik upisuje ukupan broj. Akt iz popisa sa posebnim postupkom ide u delovodnik pod osnovnim brojem. | 18 | **Ne vodi se** (O-20, 11.10.2026.): svaki akt, i masovni, zavodi se u delovodnik pod svojim osnovnim brojem. Zahtevi i rešenja iz Kadrova dobijaju broj kao do sada (odeljak 6.4). |
| 2 | **Poverljivi i strogo poverljivi delovodnik**, vodi se kao običan; poverljivu poštu otvara Sekretarijat | 7, 19 | **Ne vode se** (O-21, 11.10.2026.) |
| 3 | **Razvod** u rubrici 9: „a/a” + rok čuvanja; „R” (u čl. 15 „P”) + datum; ustupljeno OJ; „izvorno” + organ. **Rokovnik predmeta** — predmeti sa rokom, po datumu roka | 15, 26, 28 | `Predmet.razvod_oznaka` (4 vrste), `rok_datum`, `ustupljeno_oj`, `izvorno_organ`; ekran „Rokovnik” |
| 4 | **Prijemni štambilj**: primljeno, OJ, broj, broj priloga (i listova), vrednost (takse/novac) | 11 | `broj_priloga`, `broj_listova`, `vrednost`; štampa nalepnice |
| 5 | Pošta primljena **elektronski se štampa** i zavodi u papiru | 6 st. 3 | **Ne štampa se** (O-22, 11.10.2026.); **menja se pravilnik** (4.6, A2): el. pošta se zavodi elektronski, sa izvornim fajlom. |
| 6 | **Omot predmeta**: broj, godina, OJ, kratak sadržaj, popis priloga | 23 | Štampa omota sa detalja predmeta |
| 7 | Službeni dopis nosi broj **„sa klasifikacionim znakom”** | 22 | **Ne** (dopuna O-1, 11.10.2026.): broj je samo `{centar}-{redni broj}`, bez klasifikacione oznake |
| 8 | Oznake OJ su **trocifreni brojevi 100–831**, po Pravilniku o organizaciji | 12 | OJ iz registra; u rubriku OJ ide trocifrena oznaka. Prefiks centra u broju (`43-15238`) je naš izbor, ne pravilnik (O-1) |
| 9 | Rokovi pisarnice: zavođenje istog dana, najkasnije sledećeg radnog dana **pod datumom prijema**; dostava u rad isti ili sledeći dan; otprema do 13 h isti dan | 13, 20, 29 | `datum_prijema` odvojen od `zavedeno_at`; upozorenja u `proveri_rokove` |
| 10 | **Arhiva pisarnice najviše 2 godine od zavođenja**, zatim zapisnički u arhivski depo. **Revers** najduže do kraja naredne godine, u 3 primerka | 33, 38, 40 | Pravila u `proveri_rokove` i u reversu; štampa reversa u 3 primerka |
| 11 | **Arhivska knjiga**: redni broj se nastavlja iz godine u godinu; rok čuvanja; broj i datum zapisnika (uništenje ili predaja); upis do aprila naredne godine. **Prepis do 30. aprila** sa količinom u **dužnim metrima** | 43, 44 | `UpisArhivskeKnjige.zapisnik_broj/datum`, `rok_cuvanja`; `ArhivskaJedinica.duzni_metri`; podsetnik za 30.04. Danas to radi Kancelarko (O-31). Obrazac AK traži broj jedinica, a za el. materijal format i MB — dužni metri samo dodatno (O-29, 07.10.2026.) |
| 12 | **Izlučivanje** u roku od godinu dana od isteka roka; popis sa 6 kolona (i dužni metri); zahtev Državnom arhivu Srbije; obaveštenje o uništenju | 51 | Već u planu; dodati rok i dužne metre |
| 13 | **Predaja posle 30 godina, svake pete godine**; zapisnik u 5 primeraka sa propisanim podacima | 52, 53 | `PredajaNadleznomArhivu`: polja zapisnika i štampa |
| 14 | Obaveštavanje arhiva o statusnim promenama u roku od 30 dana | 54 | Van sistema |

**Nedoslednosti u samom pravilniku** (za izmenu, O-24): oznaka roka je „P” u čl. 15, a „R” u čl. 26; prepis
arhivske knjige ide „nadležnom Istorijskom arhivu” (čl. 44), a izlučivanje i predaja Državnom arhivu Srbije
(čl. 51–53); čl. 37 ima praznu tačku 5.

### 4.6 Predlog izmena internog pravilnika za elektronski rad

Cilj je da se poslovanje vodi kroz aplikaciju i elektronski potpisuje, a da pravilnik to izričito dozvoli. Pravilnik
donosi generalni direktor (čl. 43 Statuta), a izmene se donose na isti način (čl. 55); izmena iz 2023. stupila je na
snagu osmog dana od objave na oglasnoj tabli. Lista kategorija se ne menja izmenom pravilnika (traži saglasnost
arhiva, čl. 47), ali se **donosi nova verzija Liste** i šalje na saglasnost — možda preko eArhiv-a (izmenjeno
07.10.2026. — vidi 4.7 i O-30).
**Proveriti sa pravnom službom** da li izmena pravilnika traži mišljenje nadležnog arhiva.

Izmene idu u **dva koraka**, da prelazak 01.01.2027. ne čeka nabavku pečata i žiga.

**A — korak 1, do 01.01.2027: elektronski delovodnik i tok predmeta** (tačka 12a)

| # | Član | Sada | Predlog |
|---|---|---|---|
| A1 | 3, 14 | Delovodnik „odnosno elektronski delovodnik” | Sve evidencije (delovodnik, dostavne i otpremne knjige, knjiga računa, rokovnik, arhivska knjiga) **vode se u aplikaciji IMS ERP**; papirne knjige se ne vode. Štampa iz aplikacije je izvod. |
| A2 | 6 st. 3 | El. primljeni dopis se štampa i zavodi u papiru | El. primljen akt (e-pošta, SEF, portal) zavodi se **elektronski, sa izvornim fajlom**; štampa nije obavezna. |
| A3 | 6, 21 | Potvrda prijema potpisom u dostavnoj knjizi; lična pošta uz potpis primaoca | Prijem se potvrđuje **u aplikaciji** (korisnik i vreme). Papirna dostavna knjiga je dozvoljena uporedo (O-4, odlučeno 11.10.2026.). |
| A4 | 10, 11 | Otisak prijemnog štambilja na aktu | Podaci štambilja (datum, OJ, broj, prilozi, listovi, vrednost) upisuju se u aplikaciju; na papirni akt se lepi **nalepnica iz aplikacije**. El. otisak štambilja se **ne ugrađuje u sadržaj skena**, nego se vodi kao zaseban sloj ili samo kao metapodatak, a overava se čist sken (izmenjeno 07.10.2026. — ZEDEIUP čl. 61; vidi 4.7 i O-28). |
| A5 | 15 | Upis „čitkim rukopisom” u rubrike 1–9 | Rubrike su polja u aplikaciji; broj dodeljuje aplikacija. |
| A6 | 15, 26 | „P” i „R” za rok | Jedna oznaka: **„R”** + datum. |
| A7 | 16 | Zabeleška o zaključenju overena pečatom i potpisana | Zaključenje u aplikaciji (korisnik, vreme, broj upisa); zabeleška se **overava el. pečatom** kada pečat postoji (korak 2), do tada štampa i potpis. |
| A8 | 18 | Popis akata u obliku knjige | Popis akata se **ne vodi**; svaki akt se zavodi u delovodnik pod svojim brojem (O-20, 11.10.2026.). Čl. 18 se briše ili navodi da se ne primenjuje. |
| A9 | 23, 24, 25 | Papirni omot; predmet se vraća preko interne dostavne knjige; obrađivač na dopisu upisuje „a/a”, rok i potpisuje | **Elektronski predmet** u aplikaciji; papirni omot samo za papirne priloge. Završetak predmeta u aplikaciji: izbor kategorije i rok iz Liste; prijava obrađivača zamenjuje potpis. |
| A10 | 28 | Rokovnik od fascikala | Rokovnik u aplikaciji (spisak po datumu roka, podsetnik). |
| A11 | 29, 32 | Pečat „ekspedovano” na kopiji; knjiga ekspedovane pošte | **Ostaje na papiru** (11.10.2026.): knjiga ekspedovane pošte, P-3 i kontrolnik poštarine. U aplikaciji se uz akt beleži datum otpreme. |
| A12 | 33, 38, 40 | Zapisnička predaja u depo; revers u 3 primerka | Zapisnik i revers u aplikaciji sa potvrdom korisnika; papir samo ako ga traži druga strana. |
| A13 | 44 | Prepis arhivske knjige „nadležnom Istorijskom arhivu” | Prepis je **izvod iz aplikacije** i šalje se **Državnom arhivu Srbije** (O-24; danas preko Kancelarka, O-31). |
| A14 | 2, 4, 37, 44, 51, 56 | Nedoslednosti | Popuniti ili brisati tačku 5 u čl. 37; svuda Državni arhiv Srbije umesto „nadležni Istorijski arhiv”; čl. 56 se poziva na uputstva iz 1981. |
| A15 | 12 | Oznake OJ su trocifreni brojevi 100–831 | Oznaka OJ u broju je **šifra centra iz registra organizacije** (`43-15238`), kako se stvarno radi (O-1). |
| A16 | 15, 16, 25 | Delovodnik vodi „lice koje vodi delovodnik”; obrađivač upisuje rok | **Delovodnik unosi i menja samo arhivar** (O-11, 11.10.2026.); brojeve dokumentima iz aplikacije (npr. zahtevi u Kadrovima) dodeljuje sistem iz istog niza. |
| A17 | 25, 43 | — | **Rok čuvanja teče od dana nastanka dokumenta**, osim kad Lista određuje drugi događaj (O-6, 11.10.2026.). |
| A18 | 18, 19, 22 | Popis akata; poverljivi delovodnik; broj sa klasifikacionim znakom | Brisati ili navesti da se ne primenjuju (O-20, O-21, O-1, 11.10.2026.). Poverljiva pošta se zavodi u delovodnik sa ograničenim pristupom (U3). |

**B — korak 2, pre prve elektronske overe: potpis, pečat, overa i čuvanje** (tačka 17b; spaja se ili usklađuje sa
pravilnikom o el. dokumentima, O-23)

| # | Tema | Predlog odredbe |
|---|---|---|
| B1 | El. potpis i pečat (čl. 3, 22) | Akt Instituta može biti **elektronski dokument** potpisan kvalifikovanim el. potpisom ovlašćenog lica ili overen **kvalifikovanim el. pečatom Instituta**; tada se ne štampa i nema otisak pečata. Koje akte potpisuje direktor lično, a koje pečat (O-15). |
| B2 | Ovlašćena lica | Ko overava istovetnost (ZEDEIUP čl. 11), ko pokreće paket overe, ko koristi pečat; svaka upotreba se beleži (tačka 15). |
| B3 | Digitalizacija | Sken papirnog akta je kopija dok ga **drugo lice ne proveri** i ovlašćeno lice ne overi; tada ima dokaznu snagu originala. Postupak, oprema i formati (PDF/A) po Uredbi. |
| B4 | Formati i potpis | PDF/A, PAdES-B-LTA, kvalifikovani vremenski žig; aplikacija obnavlja žig pre isteka. |
| B5 | Čuvanje | Svi el. dokumenti čuvaju se na **lokalnom serveru Instituta** po **internim pravilima** (procena rizika, pristup, rezervne kopije **uključujući kopiju van zgrade** i probno vraćanje, incidenti, dnevnik; ISO/IEC 27001 bez sertifikata), do isteka roka ili predaje Državnom arhivu Srbije. |
| B6 | Papir posle digitalizacije | **Papirni original se čuva** do isteka roka iz Liste; digitalizacija ne skraćuje čuvanje papira. Postojeći čl. 48 st. 3 ostaje, ali se ne primenjuje dok se ne koristi kvalifikovano čuvanje. |
| B7 | Metapodaci i dnevnik | 15 obaveznih metapodataka, **overeni pečatom zajedno sa dokumentom**; podaci o stvaraocu; dnevnik radnji se ne menja i ne briše. |
| B8 | Početak čuvanja (dodato 07.10.2026.) | Pouzdano čuvanje počinje u trenutku koji odredi pravilnik (npr. završetak predmeta ili prijem el. potpisanog dokumenta); dokument potpisan kvalifikovanim potpisom priprema se **pre isteka sertifikata potpisnika** (tačka 17c). |
| B9 | Štampa el. dokumenta (dodato 07.10.2026.) | Ko sme da odštampa el. dokument sa snagom originala i kako se potvrđuje (ZEDEIUP čl. 12: nadzor ovlašćenog lica, svojeručni potpis, naznaka „odštampani primerak el. dokumenta”). |

### 4.7 Dopune posle prezentacija e-Arhiviranje (07.10.2026.)

**Izvori.** Dve prezentacije iz foldera `podaci/dokumenti/arhiva` (lokalno, nije u git-u):

- **Olga Zorić, „Elektronsko arhiviranje”** (ciklus „Digitalna transformacija…”, 77 slajdova): pravni okvir, obaveze
  stvaraoca po Zakonu o arhivskoj građi, obrazac arhivske knjige, Uredba 116/23, ZEDEIUP čl. 61–63, formati, interni
  akti, česta pitanja.
- **Vojkan Stanković, „eArhiviranje – postupanja i realna rešenja”** (92 slajda): obaveze prema eArhiv-u do aprila
  2027, pouzdano čuvanje u praksi, mišljenje MIT od 25.12.2023, e-delovodnik. **Deo prezentacije je promocija
  komercijalnog softvera** (snimci ekrana „NGO / ngoffice.rs”), a na naslovnom slajdu piše „Jul 2021”, iako sadržaj
  pominje 2026. i 2027. Praktične preporuke odatle (npr. kopija na 24 h) nisu propis.

Brojevi slajdova su navedeni uz svaku stavku. Navodi koji nisu potvrđeni u tekstu propisa označeni su sa „proveriti”.

**Šta je uneto u plan**

| # | Dopuna | Prioritet | Izvor | Gde u planu |
|---|---|---|---|---|
| 1 | Obaveze prema eArhiv-u do aprila 2027: zahtev za pristup, Lista na odobrenje, arhivska knjiga za 2026. | obavezno, ako se odnosi na IMS (O-17, O-26) | Vojkan sl. 8; Olga sl. 39, 43, 44 | 1.2 tačka 5b, O-17 |
| 2 | Status IMS-a kao korisnika javnih sredstava (JBKJS 81541) | odluka odmah | — (podatak sa e-faktura NIS-a) | 1.2 tačka 5a, O-26 |
| 3 | Mala faza **6a — Arhivska knjiga** (11 rubrika, izvoz) pre aprila 2027 | obavezno (prepis do 30.04) | Olga sl. 19, 24–29, 72–73; Vojkan sl. 8, 21–22 | 1.3 tačka 12e, 7.3, 12 |
| 4 | Mišljenje nadležnog arhiva pre digitalizacije | obavezno | Olga sl. 19 | 1.5 tačka 21a, faza 5 |
| 5 | Plan mera zaštite za vanredne situacije (čl. 21) | obavezno | Olga sl. 49 | 1.3 tačka 12c |
| 6 | Rešenje o odgovornom licu, rešenje o komisiji za popis | obavezno | Olga sl. 18, 60 | 1.3 tačka 12b |
| 7 | Akt o bezbednosti IKT sistema i lice za informacionu bezbednost, nezavisno od O-19 | obavezno | Olga sl. 45, 60 | 1.4 tačka 17d, 1.6 |
| 8 | Obuka i provera stručne osposobljenosti | obavezno | Olga sl. 20 | 1.3 tačka 12d |
| 9 | Rok pripreme pre isteka sertifikata potpisnika; interni akt određuje početak čuvanja | obavezno (interna pravila) | Vojkan sl. 50–51 | 1.4 tačka 17c, 4.6 B8, 5.1, 7.5, 10 |
| 10 | Metapodaci overeni pečatom; podaci o stvaraocu (MB, naziv, sedište, OJ, ovlašćeno lice) | obavezno | Olga sl. 40–41 | 7.5 |
| 11 | Mapiranje statusa predmeta i dokumenta na propisane vrednosti | važno | Olga sl. 41 | 7.5 |
| 12 | SEF: čuvati izvorni UBL XML | važno | Vojkan sl. 19–22, 48; Olga sl. 76 | 1.4 tačka 20a, 6.6, 8 |
| 13 | Formati: UTF-8, XML/UBL (binarni), SVG | važno | Olga sl. 75–76; Vojkan sl. 48 | 3, 6.6, 6.8 |
| 14 | Popis za izlučivanje sa rednim brojem iz arhivske knjige i Liste | važno | Olga sl. 55 | 7.4 |
| 15 | Uz predaju nadležnom arhivu ide i izvoz delovodnika i drugih osnovnih evidencija | važno | Olga sl. 56 | 7.4 |
| 16 | Štampa el. dokumenta sa snagom originala (ZEDEIUP čl. 12) | važno | Vojkan sl. 54–56 | 4.6 B9, 9 |
| 17 | Kopija van zgrade postaje obavezna mera (O-25) | važno | Vojkan sl. 88 (preporuka, ne propis) | 0, 1.5, 5.4, 6.8 |
| 18 | Upozorenje na duplikat primljenog dokumenta po SHA-256 (ZEDEIUP čl. 14) | poželjno | Olga sl. 69 | 9 |
| 19 | Potvrda o prijemu podneska za stranku (štampa ili e-pošta) | poželjno | Olga sl. 6; Vojkan sl. 75 | 9 |
| 20 | Overa po roku čuvanja: bez trajnog roka dovoljan pečat, žig nije obavezan | poželjno (ušteda, O-18) | Olga sl. 33; Vojkan sl. 30 | 5.1 |
| 21 | Uloga ili izvoz za stručni nadzor nadležnog arhiva | poželjno | Olga sl. 20 | 6.9 |
| 22 | Uslovi arhivskog depoa (Pravilnik 111/2021: suva prostorija, protivpožarna zaštita, nadzor, pristup samo arhivaru) | poželjno (organizaciono) | Olga sl. 48 | 7.1 (`Lokacija`) |
| 23 | ~~Klasifikaciona oznaka na izlaznom aktu, bez promene osnovnog broja (O-1)~~ — **ne uvodi se** (11.10.2026.) | — | Vojkan sl. 75; interni pravilnik čl. 22 | 6.4 |
| 24 | Kolona „vrsta nosača” u Listi; nova verzija Liste na saglasnost | poželjno / zavisi od O-26 | Olga sl. 50; Vojkan sl. 6 | 4.4, O-30 |

**Protivrečnosti i šta treba odlučiti**

| # | Tema | Šta kažu izvori | Stav plana | Šta odlučiti |
|---|---|---|---|---|
| P1 | Original posle skeniranja | Vojkan (sl. 47): digitalizovan akt po čl. 11 ima snagu originala, pa se original „može baciti”, osim kada poseban zakon traži drugačije. Olga (sl. 23): original bez trajnog roka sme se uništiti pre roka **samo uz kvalifikovanu uslugu el. čuvanja**. | Papir se ne uništava (O-13 zatvoreno; ZEDEIUP čl. 63 st. 4; interni pravilnik čl. 48 st. 3) — isto kao Olga, strože tumačenje | Ništa; stav ostaje |
| P2 | Odobrenje arhiva za uništenje | Olga (sl. 54, 57): pisano odobrenje (čl. 16) traži se samo od javnog sektora; za el. materijal zahtev ide u eArhiv (sl. 43) | Izlučivanje uz saglasnost Državnog arhiva Srbije (princip 7, interni pravilnik čl. 51) | **Rešeno 11.10.2026.: IMS podleže (O-26)**, saglasnost je zakonska |
| P3 | Pečat na već potpisanim dokumentima (slučaj C) | Olga (sl. 74): pečat ili potpis ovlašćenog lica „bez obzira” na to da li dokument već ima kvalifikovani potpis. Vojkan (sl. 29): validacija, žig, ponovni potpis pre isteka postojećeg. | Ne overava se ponovo; proverava se potpis i dodaju žig i podaci do LTA (ZEDEIUP čl. 62 st. 1) | O-27, pravna služba |
| P4 | El. otisak štambilja na skenu | ZEDEIUP čl. 61 (Olga sl. 35): zabeleške se čuvaju odvojeno od izvornika; Vojkan (sl. 69): metapodaci ne smeju da naruše sadržaj dokumenta | Bilo je: „na sken se ugrađuje el. otisak” (4.6 A4) — **izmenjeno 07.10.2026.** | O-28: zaseban sloj ili samo metapodatak |
| P5 | Format delovodnog broja | Vojkan (sl. 75): broj iz Liste, `KK/TT/XXXXXX` | `{centar}-{broj}` (O-1 odlučeno 05.10.2026.) | Ništa; Uredba o kancelarijskom poslovanju važi za organe uprave. Klasifikaciona oznaka se ne dodaje ni na izlazni akt (dopuna O-1, 11.10.2026.). |
| P6 | Količina u arhivskoj knjizi | Obrazac AK (Olga sl. 25–27): broj jedinica (fascikla, kutija, registrator), za el. materijal format i MB | Dužni metri (interni pravilnik čl. 44) | O-29: AK po obrascu, dužni metri samo dodatno za prepis i izlučivanje |
| P7 | eArhiv za privatni sektor | Olga je nedosledna: sl. 39, 43, 44 — „stvaralac i imalac” šalje Listu i zahteve u eArhiv; sl. 71 — privatni sektor ne koristi eArhiv. Verovatno je reč o eArhiv-u kao kanalu za predaju, a ne kao skladištu — **proveriti**. | O-17, rok bio 31.03.2027 | IMS podleže (O-26); kako se danas šalje — O-17, O-31 |

---

## 5. Odluke o tehnologiji overe i čuvanja

### 5.1 Tri slučaja overe

| # | Slučaj | Primer | Kako se overava |
|---|---|---|---|
| A | **Digitalizacija papira** | ulazna pošta, stari ugovori, kadrovski dosijei | Kontrola drugog lica, pa **pečat Instituta** (potvrda istovetnosti, čl. 11) |
| B | **Dokumenti koje pravi aplikacija** | zahtevi i rešenja, radne liste sa evidencijom prolaza, opomene, zapisnici | **Pečat Instituta.** Ako akt traži potpis direktora, **udaljeni lični potpis** za ceo paket. |
| C | **Dokumenti koji stižu potpisani** | SEF e-fakture (izvorni UBL), ugovori koje je partner potpisao | Ne overavaju se ponovo. **Proverava se** potpis, pa se dodaju žig i podaci do nivoa LTA. **Rok: pre isteka sertifikata potpisnika** (tačka 17c). Da li treba i pečat Instituta — O-27 (dopuna 07.10.2026.). |

Za slučaj A nam treba masovna overa: 500 skenova mora da ide **jednim pokretanjem**, bez PIN-a za svaki dokument.

**Overa po roku čuvanja (poželjno, dopuna 07.10.2026.).** Za materijal **bez trajnog roka** Uredba 116/23 čl. 2 st. 3
traži kvalifikovani potpis ili pečat, a prema prezentaciji (Olga, sl. 33) vremenski žig tada nije obavezan. Plan
zadržava PAdES-B-LTA za sve (pravno sigurnije, jedan postupak), ali ako budžet za žigove (O-18) bude problem, za
kategorije bez trajnog roka i sa rokom do 5 godina može se razmotriti overa bez periodične obnove žiga. **Proveriti** sa
pravnom službom pre odluke (ZEDEIUP čl. 61 t. 4 pominje žig pri pripremi).

### 5.2 Načini potpisivanja

| Način | Masovno | Za | Protiv | Odluka |
|---|---|---|---|---|
| **Udaljeni kvalifikovani pečat** (ključ u HSM-u pružaoca, server šalje heševe preko API-ja) | Da, paketno | Nema hardvera kod nas. Pružalac odgovara za kvalifikovani uređaj. Skalira se. | Trošak po potpisu ili paketu. Zavisnost od mreže. API se razlikuje od pružaoca do pružaoca. | **Preporuka** |
| **Pečat na kvalifikovanom tokenu ili HSM-u u našem serveru** (PKCS#11) | Da | Bez troška po potpisu. Radi i bez spoljne usluge. | Uređaj na serveru. PIN u konfiguraciji traži jake mere. Jedna tačka otkaza. | Rezerva, ako je udaljeni pečat preskup |
| **Udaljeni kvalifikovani lični potpis** (npr. direktor, jedno odobrenje za paket) | Da, ako pružalac podržava paket | Bez kartice. Potpis sa telefona. | Proveriti paketno odobravanje. | Za akte koji traže lični potpis (O-15) |

### 5.3 Pružaoci u Srbiji (registar Ministarstva informisanja i telekomunikacija)

| Usluga | Registrovani pružaoci |
|---|---|
| Sertifikat za **el. pečat** | Pošta Srbije, E-Smart Systems (ESS QCA) |
| **Udaljeni el. pečat** | PKS CA, Kancelarija za IT i eUpravu, Paperless, Telekom Srbija |
| **Udaljeni el. potpis** | PKS CA, Halcom, Kancelarija za IT i eUpravu, Paperless, Telekom Srbija |
| **Kvalifikovani vremenski žig** | Pošta Srbije, PKS CA, Kancelarija za IT i eUpravu, Inception, Telekom Srbija |
| **Kvalifikovano el. čuvanje** | Inception, Pošta Srbije, Paperless, Iron Mountain — **ne koristi se** (sve na lokalnom serveru, 05.10.2026.) |
| Validacija | PKS CA, Inception, Telekom Srbija |

Izbor pružaoca ide kroz nabavku (odeljak 1.4, tačka 13). Ovo je samo spisak registrovanih.

### 5.4 Gde se šta čuva

**Odluka 05.10.2026.: sve se čuva na lokalnom Windows serveru Instituta.** Overavamo sami (pečat i žig su usluga
pružaoca), a čuvamo kod sebe. Kvalifikovani pružalac čuvanja se ne koristi.

| Vrsta | Gde | Napomena |
|---|---|---|
| Overeni dokumenti (PAdES-B-LTA) | **Lokalni server** | Pouzdano čuvanje po Pravilniku, po internim pravilima. Papirni original ostaje. |
| Radni skenovi bez overe | Lokalni server, fascikla unutar direktorijuma aplikacije (11.10.2026.) | Pomoćna kopija, bez pravne snage originala |
| Arhivska građa (trajno) | **Papir u arhivi**; sken, ako postoji, na lokalnom serveru | Original se predaje Državnom arhivu Srbije (Zakon o arhivskoj građi čl. 6) |
| Dnevnik radnji i metapodaci | Baza aplikacije na lokalnom serveru | Dnevnik se samo dopisuje |
| Rezervna kopija | **Drugi disk ili uređaj u Institutu** i **kopija van zgrade** — obavezna mera; gde i kako odlučuje O-25 (izmenjeno 07.10.2026. — vidi 4.7) | Dok ne postoji kopija van zgrade, požar ili krađa servera mogu da unište i original i kopiju el. dokumenta; papir ostaje. Vezano za plan mera zaštite (tačka 12c). |

**Šta to znači:** papir se ne uništava posle digitalizacije (O-13 zatvoreno), a čuvanje mora da se vodi po
internim pravilima (O-12 postaje obavezno).

**Šta „po pravilima ISO/IEC 27001" znači u praksi.** Sertifikat se ne traži i niko se ne plaća. Traži se da se
sistem za čuvanje vodi onako kako bi se vodio svaki ozbiljan arhivski sistem, i da to bude **zapisano u internim
pravilima**:

- **procena rizika**: šta može da se desi podacima (kvar diska, brisanje, napad, istek žiga) i šta preduzimamo;
- **pristup**: ko sme šta da vidi i radi, i kako se to proverava;
- **rezervne kopije** i **probno vraćanje** u redovnim razmacima;
- **postupak za incidente**: šta se radi kada se nešto desi, ko odlučuje i ko se obaveštava;
- **dnevnik radnji**: ko je šta radio sa kojim dokumentom.

Tehnički deo ovih mera je već u arhitekturi (odeljak 6.8). Papirni deo su interna pravila i procena rizika
(odeljak 1.4, tačke 17 i 18).

---

## 6. Arhitektura

### 6.1 Celina

```
 ┌──────────────── IMS ERP (Django) — aplikacija `arhiva` ─────────────────────────────┐
 │  Pisarnica · Delovodnik · Moji predmeti · Arhiva · Izlučivanje · Izveštaji           │
 │        │                                                                             │
 │        ▼                                                                             │
 │  Priprema elektronskog dokumenta                                                     │
 │   • digitalizacija: sken → PDF/A + OCR → KONTROLA DRUGOG LICA                        │
 │   • konverzija: štampe iz aplikacije, DOCX/XLSX → PDF/A                              │
 │   • provera: dokument koji je stigao potpisan                                        │
 │   • 15 metapodataka                                                                  │
 │        │                                                                             │
 │        ▼                                                                             │
 │  PAKET OVERE ── „Overi N dokumenata" ──► Celery red `potpis`                         │
 │  Rokovi: obnova žiga, provera integriteta, rok čuvanja, izlučivanje, predaja         │
 │  Nepromenljiv dnevnik radnji                                                         │
 └──────────────┬──────────────────────────────────────────────┬────────────────────────┘
                ▼                                              ▼
 ┌─ Potpisni servis (worker `potpis`) ──────────┐   ┌─ Skladište elektronske arhive ───────┐
 │  pyHanko: PAdES B-B → B-T → B-LT → B-LTA     │   │  lokalni Windows server, ne /media/  │
 │  validacija, OCSP/CRL, document timestamp    │   │  aplikacija ne briše, SHA-256,       │
 │  potpis: API udaljenog pečata ili PKCS#11    │   │  provera heševa, kopija na drugom    │
 └───────┬──────────────────────┬───────────────┘   │  disku, probno vraćanje (O-25)       │
         │ heš → potpis         │ heš → žig         └──────────────────────────────────────┘
         ▼                      ▼
 ┌─ Kvalifikovani pružalac (samo overa) ─────┐
 │  udaljeni pečat / lični potpis (HSM)      │     Čuvanje: SAMO lokalni Windows server Instituta
 │  vremenski žig (RFC 3161)                 │     (odluka 05.10.2026.; spoljna kopija — O-25)
 └───────────────────────────────────────────┘
```

### 6.2 Nova Django aplikacija `arhiva`

Prati obrazac ostalih modula: `views/` prikazuje, a `services/` računa.

```
arhiva/
  models/
    sifarnici.py      VerzijaListe, GrupaKategorija, Kategorija, VrstaAkta, Lokacija, Stvaralac
    knjige.py         EvidencionaKnjiga, BrojacKnjige, Predmet, Akt, Prilog, VezaDokumenta
    tok.py            Dostava, Otprema, Zaduzenje
    arhiva.py         PredajaArhivi, ArhivskaJedinica, UpisArhivskeKnjige, Revers
    izlucivanje.py    Izlucivanje, StavkaIzlucivanja, PredajaNadleznomArhivu
    elektronski.py    ElektronskiDokument, KontrolaDigitalizacije, PaketOvere, Overa,
                      ObnovaIntegriteta, PredajaPruzaocu, DnevnikArhive
  services/
    delovodnik.py     zavedi(), dodaj_podbroj(), storniraj(), zakljuci_knjigu(), prenesi_u_novu_godinu()
    rokovi.py         izracunaj_istek_cuvanja(), kandidati_za_izlucivanje()
    veze.py           povezi(), snimak_izvora(), predlog_kategorije()
    priprema.py       u_pdfa(), ocr(), proveri_pdfa(), metapodaci()
    overa.py          napravi_paket(), overi_dokument(), validiraj(), obnovi_zig()
    potpis/           klijent udaljenog pečata, PKCS#11, TSA — iza jednog interfejsa
    cuvanje.py        upisi_u_skladiste(), proveri_hes(), predaj_pruzaocu()
    izlucivanje.py    predlog_liste(), potvrdi_saglasnost(), zavrsi_unistenje()
    predaja.py        zapisnik_predaje(), prijem_u_arhivu()
  registry.py         tipovi dokumenata iz drugih modula koji se mogu arhivirati
  adapters/           po jedan fajl po izvornom modulu: hr.py, pravna.py, ugovori.py, nabavka.py, finansije.py, …
  templatetags/arhiva_tags.py   {% arhiva_panel objekat %}
  views/ templates/arhiva/ forms.py urls.py (app_name = "arhiva") tasks.py
  management/commands/  import_lista_kategorija.py, import_delovodnik_xlsx.py
  tests/
templates/sidebar_arhiva.html
```

Uklapanje: `INSTALLED_APPS`, `path("arhiva/", include("arhiva.urls"))`, kodovi dozvola preko
`sync_permission_codes`, bočni meni (`sidebar_map`, `switch_app`, `header.html`). Sve tabele su nove (`arhiva_*`).

### 6.3 Kako arhiva linkuje postojeće dokumente

```
VezaDokumenta
  akt                  FK → arhiva.Akt
  content_type, object_id (CharField 64), izvor = GenericForeignKey
  -- snimak pri povezivanju, da arhiva ostane čitljiva i ako se izvor promeni ili obriše --
  oznaka, naslov, datum_dokumenta, partner_naziv, zaposleni_naziv, oj_kod, url
  izvor_dostupan (noćna provera), povezao, povezano_at
```

Adapter za svaki izvorni model (`arhiva/adapters/<app>.py`) zna da:

- vrati snimak (`snimak()`);
- predloži kategoriju (`predlog_kategorije()`), koju arhivista potvrđuje;
- vrati postojeće fajlove **bez kopiranja** (`prilozi()`);
- **napravi PDF za overu** iz postojeće štampe ili snimka (`pdf_za_overu()`, slučaj B);
- upiše delovodni broj nazad u izvor (`upisi_broj()`).

Izvorni moduli ostaju skoro netaknuti: jedina izmena je `{% arhiva_panel objekat %}` u šablonu detalja. Panel
prikazuje delovodni broj, status u arhivi i status overe, uz dugmad „Zavedi“, „Poveži“ i „Overi“.

### 6.4 Dodela delovodnog broja

- Za svaku knjigu i godinu postoji jedan red brojača, a `zavedi()` ga zaključava sa `select_for_update()`.
  **Ne koristi se `MAX()+1`.** Druga linija zaštite je unique ograničenje na (knjiga, godina, osnovni broj, podbroj).
- Format dolazi iz postavke i ostaje `{oj}-{osnovni broj}` i `/{podbroj}`, kao danas u Kadrovima (O-1 odlučeno
  05.10.2026.: postojeći način brojanja). Jedan brojač po knjizi i godini, ne po OJ. Predlog iz prezentacije da broj
  nosi vrstu i tip iz Liste (`KK/TT/XXXXXX`) se ne prihvata (4.7, P5); klasifikaciona oznaka se **ne prikazuje** ni na
  izlaznom aktu (dopuna O-1, 11.10.2026.).
- **Prelazak brojača zahteva:** `hr.services.zahtevi.dodeli_broj()` počinje da poziva `arhiva.services.delovodnik.zavedi()`.
  Brojevi i format ostaju isti. `BrojacZahteva` se jednom preslika u brojač delovodnika, pa ostaje samo za čitanje.
  Rešenje i dalje dobija podbroj zahteva.
- **Popis akata (pravilnik čl. 18, O-20):** ne vodi se (11.10.2026.). Svi akti, i masovni (npr. rešenja o godišnjem
  odmoru), zavode se odmah, svaki pod svojim osnovnim brojem.

### 6.5 Potpisni servis

- **pyHanko** (Python, MIT licenca): PAdES do B-LTA, document timestamp, validacija sa LTV podacima, PKCS#11 i
  potpisivanje kada potpis stiže spolja (heš se šalje pružaocu, potpis se ugrađuje u PDF). Ostaje u postojećem
  Python okruženju.
- **EU DSS** (Java, LGPL) samo ako zatreba ASiC/XAdES ili formalni ETSI izveštaj validacije. Tada radi kao poseban
  REST servis.
- **Poseban Celery red `potpis` i poseban worker** (NSSM servis `IMS_Fleet_Celery_Potpis`). Postojeći worker radi sa
  `-P solo` i opslužuje i Selenium (AGENTS.md §7). Bez posebnog workera overa bi čekala sat vremena ili bi blokirala
  preuzimanje goriva.
- **Nastavljivo:** svaki dokument u paketu ima svoj status. Ponovno pokretanje nastavlja gde je stalo. Dvostruka overa
  se odbija.
- **Tajne** (API ključ pružaoca, PIN tokena) su u `.env`, kao SEF ključ. Upotreba pečata ide samo iz potpisnog
  servisa, sa posebnim servisnim nalogom, i svaka se beleži.

### 6.6 Priprema dokumenta

| Ulaz | Obrada | Alat |
|---|---|---|
| Sken (TIFF, JPG, PDF) | PDF/A-2b sa OCR slojem | OCRmyPDF (Tesseract + Ghostscript) |
| DOCX/XLSX | PDF/A | LibreOffice u pozadinskom režimu |
| Štampa iz aplikacije (rešenje, radna lista, evidencija prolaza) | HTML → PDF/A, iz zaključanog snimka dokumenta | biblioteka za HTML→PDF (izbor u fazi 3) |
| Svaki PDF/A | provera usklađenosti pre overe | veraPDF |
| SEF e-faktura (UBL XML), drugi standardizovani XML (dodato 07.10.2026.) | **Bez konverzije**: čuva se izvorni XML kao binarni format (Uredba 86/2018 čl. 13); PDF sa SEF-a je samo prikaz | — |
| Čist tekst, vektorski crteži | UTF-8, SVG — čuvaju se kakvi jesu | — |
| PDF kao slika bez tekstualnog sloja | OCR u PDF/A (nepogodan format za pretragu, Vojkan sl. 48) | OCRmyPDF |

### 6.7 Tok jednog paketa overe

```
1. Pisarnica skenira ─► Prilog (originalni sken, SHA-256)
2. PDF/A-2b + OCR ─► provera PDF/A
3. KONTROLA DRUGOG LICA: poređenje sa papirom, „istovetno, čitljivo, potpuno"
4. Arhivista bira potvrđene dokumente ─► Paket overe (npr. 480 kom)
5. Worker `potpis`, za svaki dokument:
     heš ─► pečat ─► B-B ─► žig ─► B-T ─► OCSP/CRL ─► B-LT ─► document timestamp ─► B-LTA
     validacija ─► upis: sertifikat, vreme žiga, rok obnove
6. Izveštaj paketa: overeno N, grešaka M (ponovi), zapisnik o overi — i on se overava
7. Dokument ─► skladište na lokalnom serveru;
   papir ─► arhivska jedinica (papir se ne uništava)
```

### 6.8 Fajlovi i skladište

- Posebna putanja (`ARHIVA_STORAGE_ROOT`), ne `/media/`. **Preuzimanje samo kroz view** koji proverava dozvolu i
  obuhvat.
- SHA-256 se računa za izvornik i za overenu verziju. Originalni naziv se čuva.
- Dozvoljeni tipovi: PDF, JPG, PNG, TIFF, DOCX, XLSX, XML (UBL), TXT (UTF-8), SVG. DOCX i XLSX nisu formati za
  dugoročno čuvanje i uvek se konvertuju u PDF/A.
- Pri prijemu se SHA-256 poredi sa već primljenim prilozima; istovetan fajl daje **upozorenje na duplikat**
  (ZEDEIUP čl. 14) — poželjno, dodato 07.10.2026.
- Aplikacija nema brisanje overenih fajlova. Uklanja ih samo završeno izlučivanje.
- Skladište je na **lokalnom Windows serveru**, u **fascikli unutar direktorijuma aplikacije** (odluka 11.10.2026.;
  `ARHIVA_STORAGE_ROOT`, npr. `C:\DjangoApps\ims_erp\arhiva_skladiste`). Uslovi: nije pod `MEDIA_ROOT`, ne servira
  se direktno, u `.gitignore` je, a isporuka novog koda je ne sme brisati ni prepisati.
- Rezervna kopija: najmanje jedna kopija na **drugom disku ili uređaju** u Institutu (ne na istom disku) i **kopija van
  zgrade** (pravilo 3-2-1) — obavezna mera, gde i kako odlučuje O-25 (izmenjeno 07.10.2026.; 11.10.2026. predlog je
  oblak, uz proveru Zakona o arhivskoj građi čl. 13 — U6). Prezentacija preporučuje
  kopiju najmanje jednom u 24 h na geografski drugoj lokaciji (Vojkan, sl. 88) — preporuka, ne propis. Probno vraćanje
  svakog kvartala.
- Procena: oko 15.000 akata godišnje × oko 1 MB ≈ **15 GB godišnje** samo za novu poštu. Digitalizacija zatečene
  arhive se procenjuje posebno (O-14).

### 6.9 Pristup

- Arhiva radi **na registru organizacije od prvog dana**:
  - predlog je `PRAVA_PO_REGISTRU["arhiva"] = True`;
  - obuhvat daju odobrene dodele uloga (`organizacija.DodelaUloge`);
  - predmet se vidi po glavnoj ili dodatnoj OJ;
  - `allowed_center_codes` i `allowed_centers` se ne čitaju (AGENTS.md §9, zamka 12).
- Pisarnica, arhivista i komisija imaju obuhvat cele firme. U modulu rade dve osobe; pristup dodeljuje administrator
  aplikacije (11.10.2026.).
- **Delovodnik menja samo arhivar** (O-11, 11.10.2026.): upis, podbroj, storno i zaključenje imaju samo uloge
  arhivske službe; ostali vide predmete u svom obuhvatu. Automatsko dodeljivanje broja iz drugih modula (zahtevi u
  Kadrovima, faza 4) ide kroz `zavedi()` i nije ručna izmena.
- Zaduženi referent uvek vidi svoj predmet, kao što autor uvek vidi svoj predmet nabavke.
- Kodovi dozvola su imena ruta, kao u ostatku sistema. Uloge: `arhiva-pisarnica`, `arhiva-arhivista`,
  `arhiva-komisija`, `arhiva-administrator`, a posebno pravo je `arhiva:overa_pokreni`. Uprava automatski dobija sve.
- Poželjno (dodato 07.10.2026.): uloga `arhiva-nadzor` samo za čitanje i izvoz (delovodnik, arhivska knjiga, Lista,
  dnevnik), za stručni nadzor nadležnog arhiva (Zakon čl. 9).

---

## 7. Model podataka

### 7.1 Šifarnici

| Model | Ključna polja |
|---|---|
| `VerzijaListe` | naziv, datum donošenja, broj i datum saglasnosti, važi od, aktivna |
| `GrupaKategorija` | verzija, klasifikaciona oznaka, naziv, redosled |
| `Kategorija` | verzija, grupa, redni broj, naziv, `rok_godina` ili `trajno`, `operativno`, `pocetak_roka`, napomena, `duplikat_od`, **`el_original_dozvoljen`**, **`papir_se_unistava`**, **`cuva_pruzalac`**, aktivna; poželjno `vrsta_nosaca` (papir / el. / oba), dodato 07.10.2026. |
| `Stvaralac` (podešavanje, jedan red; dodato 07.10.2026.) | matični broj, PIB, JBKJS, naziv, sedište, ovlašćeno lice za pripremu i čuvanje; po dokumentu se dopisuju OJ i ovlašćeno lice (Uredba 116/23, Olga sl. 40) |
| `VrstaAkta` | ulazna/izlazna pošta, interna prepiska, ugovor, ulazna faktura, rešenje, odluka, zapisnik … sa podrazumevanom kategorijom i načinom overe (pečat / lični potpis) |
| `Lokacija` | stablo prostorija → regal → polica → pozicija, kapacitet; za el. materijal i **uređaj** (lokalni server, rezervni disk, kopija van zgrade, spoljni sistem kao SEF). Uslovi depoa (Pravilnik 111/2021: suva prostorija, protivpožarna zaštita, nadzor, pristup samo arhivaru) su organizaciona obaveza, ne deo aplikacije — poželjno je samo beležiti proveru uslova. |

`pocetak_roka` (događaj od kog teče rok): `NASTANAK_DOKUMENTA` (**podrazumevano od 11.10.2026.**, uvodi se u fazi 2;
u kodu faze 1 je još `ZAVRSETAK_PREDMETA`), `ZAVRSETAK_PREDMETA`, `ISTEK_UGOVORA`, `PRESTANAK_VAZENJA`,
`OKONCANJE_POSTUPKA`, `PRESTANAK_ZAKUPA`, `PRESTANAK_RADNOG_ODNOSA`, `RUCNO`.

**Pravilo za istek (formula, O-6) — odlučeno 11.10.2026.: rok teče od nastanka dokumenta.** Čeka pisanu potvrdu
direktora (U2) i odgovore arhive C1–C3:
> Rok teče od **datuma nastanka dokumenta** (`Akt.datum`). Za predmet sa više akata — od nastanka poslednjeg akta
> (predlog, pitanje C2). Kada Lista navodi drugi događaj (istek zakupa, okončanje postupka, prestanak važenja), rok
> teče od tog događaja (C3). Istek = datum početka + `rok_godina`.
> Primer: akt od 14.05.2026, rok 5 godina → istek 14.05.2031 → ulazi u popis za izlučivanje u 2031. ili najkasnije
> u roku od godinu dana od isteka (pravilnik čl. 51).
> „Trajno“ nema istek, nego rok za predaju Državnom arhivu Srbije (30 godina, čl. 52). „Trajno operativno“ — pitanje B7.

### 7.2 Segment A — pisarnica i delovodnik

| Model | Ključna polja |
|---|---|
| `EvidencionaKnjiga` | vrsta (delovodnik / dostavna / otpremna / ulazne fakture; popis akata, poverljivi delovodnik i faks se ne vode — O-20, O-21, O-5), godina, OJ, naziv, status, zaključenje (ko, kada, broj akata, zabeleška; štampa za pečat i potpis) |
| `BrojacKnjige` | knjiga, poslednji osnovni broj |
| `Predmet` | knjiga, osnovni broj, **delovodni broj**, **datum prijema** (pod njim se zavodi, čl. 13) i vreme zavođenja, naslov, smer, primljen elektronski (da/ne), vrsta akta, pošiljalac ili primalac (Partner / zaposleni / tekst, mesto), broj i datum akta pošiljaoca, **prijemni štambilj** (broj priloga, broj listova, vrednost), glavna i dodatne OJ (čvor registra + snimak koda), zaduženi referent, **kategorija** (+ snimak oznake i roka), **razvod** (datum; oznaka: a/a + rok / R + datum roka / ustupljeno OJ / izvorno + organ), `prenos_iz`, status, napomena, razlog storna |
| `Akt` | predmet, podbroj, datum, opis, smer, zaveo |
| `Prilog` | akt, fajl, originalni naziv, SHA-256, veličina, otpremio, vreme |
| `Dostava` | knjiga, akt, primalac, datum razvođenja, **potvrda prijema** (korisnik i vreme) |
| `Otprema` | akt, datum, primalac, mesto, pošta, način, broj preporuke, masa, vrednost, poštarina, list P-3 |
| `Zaduzenje` | istorija dodele referentima |

```
ZAVEDEN ─► RAZVEDEN ─► U_RADU ─► ZAVRSEN (razvod + obavezna kategorija)
        ─► PREDAT_ARHIVI ─► U_ARHIVI ─► IZLUCEN | PREDAT_NADLEZNOM_ARHIVU
Iz prvih stanja: STORNIRAN (broj ostaje, upisuje se razlog)
```

### 7.3 Segment B — arhiva

| Model | Ključna polja |
|---|---|
| `PredajaArhivi` | broj zapisnika (dobija delovodni broj), OJ, datum, predao, primio, stavke, status, nedostaci |
| `ArhivskaJedinica` | oznaka, vrsta (kutija / fascikla / registrator / el. nosač), godine, OJ, kategorija, **datum isteka** (najkasniji predmet), lokacija, status, sadržaj, **dužni metri** (prepis i izlučivanje, čl. 44 i 51), nalepnica: stvaralac (Institut IMS, naziv i oznaka OJ), godine, sadržaj, broj predmeta i redni broj iz arhivske knjige (čl. 37) |
| `UpisArhivskeKnjige` | redni broj (**nastavlja se iz godine u godinu**), datum upisa, period nastanka, klasifikaciona oznaka i vrsta materijala, sadržaj, količina (broj jedinica), **broj i datum zapisnika** (uništenje ili predaja), **rok čuvanja** iz važeće Liste, prostorija i polica, primedba. **Vodi se i u el. obliku** (Uredba čl. 5; pravilnik čl. 4). Upis do aprila naredne godine. **Dopuna 07.10.2026. (faza 6a):** `nosac` (papir / el.), `format`, `kapacitet_mb` (rubrika 8 za el. materijal), `uredjaj_lokacija` (rubrika 9 za el. materijal, npr. „lokalni server IMS”, „SEF – Ministarstvo finansija”), `broj_saglasnosti` (rubrika 7, predlog iz `VerzijaListe`), opciono `kategorija`. Ista kategorija može imati dva reda: papirni i elektronski. |

Rubrike obrasca „AK” (Pravilnik o obrascu arhivske knjige, 34/22) i polja:

| Rubrika | Polje |
|---|---|
| 1 Redni broj | `redni_broj` |
| 2 Datum upisa | `datum_upisa` |
| 3 Godina nastanka | `godina_od`, `godina_do` |
| 4 Sadržaj | `sadrzaj` |
| 5 Klasifikaciona oznaka | `klasifikaciona_oznaka` |
| 6 Rok čuvanja iz Liste | `rok_cuvanja` |
| 7 Broj saglasnosti na Listu | `broj_saglasnosti` |
| 8 Količina | `kolicina_jedinica` (papir) ili `format` + `kapacitet_mb` (el.) |
| 9 Prostorije i police / uređaji sa lokacijom | `lokacija` (papir) ili `uredjaj_lokacija` (el.) |
| 10 Broj i datum zapisnika | `zapisnik_broj`, `zapisnik_datum` |
| 11 Primedba | `primedba` |

### 7.4 Segment C — praćenje i izlučivanje

| Model | Ključna polja |
|---|---|
| `Revers` | jedinica ili predmet, zaposleni, svrha, izdato, rok vraćanja (**najkasnije kraj naredne godine**, čl. 33), vraćeno, stanje; štampa u 3 primerka (čl. 40) |
| `Izlucivanje` | godina, komisija, status (predlog → poslato → saglasnost → uništeno / odbijeno), broj saglasnosti, zapisnik o uništenju, način, izvršilac |
| `StavkaIzlucivanja` | jedinica, kategorija, godine, količina, obrazloženje, izuzeta. **Za papir posle digitalizacije: dokaz da je el. original na nivou LTA i čuva se kako traži kategorija.** Dopuna 07.10.2026.: **redni broj iz arhivske knjige** (veza na `UpisArhivskeKnjige`) i **redni broj iz Liste**, da popis ima kolone iz prezentacije (Olga sl. 55: redni broj, vrsta, godina nastanka, redni broj iz Liste, rok čuvanja, količina, redni broj iz AK). |
| `PredajaNadleznomArhivu` | jedinice sa rokom „trajno“ starije od 30 godina (svake pete godine), datum, mesto, popis po godinama, vrsti i količini, ceo fond ili deo, mišljenje o korišćenju, članovi komisije, zapisnik u 5 primeraka (čl. 52–53), potvrda. Dopuna 07.10.2026.: uz građu se predaju i **osnovne evidencije** o aktima i predmetima — izvoz delovodnika i arhivske knjige za predate godine (Olga sl. 56). |

### 7.5 Elektronski dokument i overa

| Model | Ključna polja |
|---|---|
| `ElektronskiDokument` | akt, poreklo (digitalizovan / konvertovan / izvorno el. / primljen potpisan), format, fajl, SHA-256 izvornika i overene verzije, status, `rok_obnove`; dopuna 07.10.2026.: `pocetak_cuvanja` (trenutak iz internih pravila, B8), `istek_sertifikata_potpisnika` i iz njega `rok_pripreme` (slučaj C, tačka 17c) |
| `KontrolaDigitalizacije` | dokument, skenirao (ko, kada), **proverilo drugo lice** (ko, kada, nalaz), oprema i podešavanja, oštećenja originala |
| `PaketOvere` | pokrenuo, način (pečat / lični potpis), broj dokumenata, status, vreme, brojači, zapisnik |
| `Overa` | dokument, paket, tip, potpisnik (iz sertifikata), serijski broj i izdavalac, važi do, nivo, vreme žiga, TSA, **izveštaj validacije** (JSON), rezultat |
| `ObnovaIntegriteta` | dokument, prethodni žig i njegov rok, novi žig, vreme, rezultat |
| `DnevnikArhive` | samo dodavanje. Svaki red nosi heš prethodnog, pa se izmena vidi. Beleži skeniranje, kontrolu, konverziju, overu, obnovu, pregled, preuzimanje, predaju i izlučivanje. |

**15 obaveznih metapodataka** (Uredba o arhivskoj građi, čl. 5) i odakle dolaze:

| Metapodatak | Izvor |
|---|---|
| jedinstveni identifikator | `ElektronskiDokument.pk` + UUID |
| broj predmeta | `Predmet.delovodni_broj` |
| vrsta dokumenta, opis | `VrstaAkta`, `Akt.opis` |
| izvorni oblik (papir / el.) | `ElektronskiDokument.poreklo` |
| format | PDF/A-2b … |
| datum nastanka i potpisa/pečata | `Akt.datum`, `Overa` |
| broj kvalifikovanog sertifikata | `Overa.serijski_broj` |
| rok čuvanja | `Kategorija` |
| datum arhiviranja | prijem u arhivu |
| datum žiga, rok obnove integriteta | `Overa`, `ElektronskiDokument.rok_obnove` |
| status predmeta | `Predmet.status`, preveden na propisanu vrednost (tabela ispod) |
| status dokumenta | `ElektronskiDokument.status`, preveden na propisanu vrednost (tabela ispod) |
| napomena | slobodno polje |

**Dopuna 07.10.2026. — overa metapodataka i podaci o stvaraocu.** Uredba traži da stvaralac kvalifikovanim potpisom ili
pečatom potvrdi **vernost izvornom dokumentu i tačnost metapodataka** (Olga, sl. 41 t. 7), i da u softveru evidentira
**podatke o stvaraocu**: matični broj, naziv, sedište, organizaciona jedinica, ovlašćeno lice (sl. 40; model
`Stvaralac` u 7.1). Zato se metapodaci i podaci o stvaraocu **upisuju u XMP PDF/A dokumenta pre overe**, pa ih pečat
obuhvata. Za dokumente koji se ne menjaju (slučaj C, UBL XML) overava se poseban fajl metapodataka uz dokument
(npr. ASiC-E kontejner ili zaseban PAdES/XAdES zapis) — izbor u fazi 3. Metapodaci se ne upisuju u vidljiv sadržaj
dokumenta (ZEDEIUP čl. 61; vidi i O-28).

**Mapiranje statusa na propisane vrednosti** (Olga, sl. 41; poželjno je da izvoz i eArhiv dobiju propisane nazive):

| Propisana vrednost — status predmeta | Status u aplikaciji |
|---|---|
| formiran | `ZAVEDEN` |
| u obradi | `RAZVEDEN`, `U_RADU` |
| prekinut | — (nema; dodati ako zatreba) |
| obustavljen | — (nema; dodati ako zatreba) |
| odbačen | `STORNIRAN` (**proveriti** da li storno pogrešnog upisa odgovara „odbačen”) |
| rešen | `ZAVRSEN` |
| arhiviran | `PREDAT_ARHIVI`, `U_ARHIVI` (i dalje za izvoz: `IZLUCEN`, `PREDAT_NADLEZNOM_ARHIVU`) |

| Propisana vrednost — status dokumenta | Status `ElektronskiDokument` |
|---|---|
| potpisan, odnosno pečatiran | overen jednim potpisom ili pečatom |
| potpisan i pečatiran | overen i potpisom i pečatom |
| nadograđen / obnovljen | posle `ObnovaIntegriteta` |
| uništen | posle izlučivanja |
| predat javnom arhivu | posle `PredajaNadleznomArhivu` |

---

## 8. Dokumenti koji već postoje u aplikaciji

Kategorije su **predlog** iz Liste i potvrđuje ih arhivista.

| Izvor | Broj i fajl danas | Šta radi arhiva | Overa | Predlog kategorije |
|---|---|---|---|---|
| **`hr.Zahtev` i `hr.Resenje`** | Broj iz `BrojacZahteva` (`43-17`), rešenje podbroj (`43-17/1`), zaključan snimak teksta | **Preuzima brojač** (6.4). Pri izdavanju rešenja: PDF iz snimka → overa. Paketno za grupna rešenja. | Pečat, ili lični potpis direktora (O-15) | 57 rešenja iz radnog odnosa (trajno); 62 prekovremeni (3 g.); 63 godišnji odmor (2 g.); 64 odsustvo (3 g.) |
| `hr.UgovorZaposlenog` | Broj ugovora, skeniran dokument | Link. Sken prolazi digitalizaciju i overu, ako se tako odluči. | Pečat (istovetnost) | ugovori o radu (trajno) |
| `hr.WorkTimeSheet` + evidencija prolaza | Štampa radne liste i priloga | Zbirne jedinice po mesecu i OJ. Opciono overen PDF lista + priloga. | Pečat | 59 (5 g.) |
| `pravna.DisciplinskiPostupak` | Nema broja | **Daje broj.** Akti postupka su podbrojevi. | Pečat | 45 (10 g. po okončanju); 48, 49 (trajno) |
| `pravna.Postupak` | Sudski broj | Link | — | 44 (5 g.) |
| `ugovori.Contract`, `Offer`, `BusinessRequest` | Brojevi, `file`, `ContractDocument` | Link, fajlovi bez kopiranja. Rok teče od isteka ugovora. | Slučaj C ako je potpisan el., inače digitalizacija | 310/309, 444, 35 (trajno) |
| `nabavka.ProcurementCase`, `PurchaseOrder` | `ZN-…`, broj narudžbenice | Link. Delovodni broj se dodaje uz broj predmeta. | — | 82 (10 g.), 280 (3 g.), 253 (5 g.) |
| `nabavka.ProcurementInvoice` (EUF) | Broj fakture, dobavljač | Knjiga ulaznih faktura je **izveštaj** | — | 195 (10 g.) |
| **`finansije.SefFaktura`** (ulazne i izlazne) | PDF sa SEF-a se već čuva (`finansije/sef_models.py`, polje `pdf`); **UBL XML se ne čuva** | Link. Slučaj C: provera + žig + LTA, ako se arhivira kod nas (O-16). Arhivira se **izvorni UBL XML**, PDF je samo prikaz (tačka 20a, 07.10.2026.). U arhivsku knjigu ide red „el.” sa brojem i veličinom faktura i lokacijom (lokalni server ili „SEF – Ministarstvo finansija”, zavisno od O-16). | Slučaj C | 194/195 (10 g.) |
| `potrazivanja.CollectionNotice`, `CollectionLegalCase` | Broj, štampa | Link. Opomena poštom dobija otpremu. | Pečat (opciono) | 259 (5 g.), 44 |
| `menice.Menica`, `UlaznaMenica` | Serijski broj, lokacija | Link. Postojeće polje lokacije ostaje. | — | 260 (5 g.) |
| `fleet.PutniNalog`, `VehicleTravelOrder` | Brojevi | Zbirno po godini i centru | — | 279 (3 g.), 211 (5 g.) |
| `fleet.TrafficCard`, `Policy`, `Lease` | PDF | Link | — | 236 (5 g.), 35 |

**Namerno se ne linkuje:**
- `finansije.LedgerEntry`: stavke nisu akti, glavna knjiga se čuva zbirno (kategorije 191, 192);
- `naplata.*`: modul se gasi.

**Brisanje izvora — zabrana (O-11, odlučeno 11.10.2026.):** zapis koji je zaveden u delovodnik ne može se obrisati
u svom modulu dok arhivar ne stornira upis. Posle storna `pre_delete` beleži brisanje i označava vezu „izvor
obrisan“; snimak i overeni dokument ostaju.

---

## 9. Ekrani i dozvole

| # | Ekran (ruta = kod dozvole) | Ko | Šta radi |
|---|---|---|---|
| 1 | `arhiva:pisarnica` | Arhivar (O-11) | Brzi unos ulazne, izlazne i interne pošte, tastaturom, ~30 s po upisu. Sken i razvođenje u istom koraku. Poželjno (07.10.2026.): upozorenje na duplikat priloga po SHA-256 i štampa ili e-pošta **potvrde o prijemu podneska** za stranku. |
| 2 | `arhiva:delovodnik`, `predmet_detail`, `predmet_create`, `akt_add`, `knjiga_zakljuci` | Upis, podbroj, storno i zaključenje **samo arhivar** (O-11); pregled Uprava i obuhvat | Pretraga, podbroj, storno, štampa Priloga 1, Excel, zaključenje knjige |
| 3 | `arhiva:moji_predmeti`, `dostava_potvrdi` | Svaki zaposleni | Potvrda prijema, rad na predmetu, odgovor (novi podbroj), predlog završetka |
| 4 | `arhiva:predmet_zavrsi` | Referent, rukovodilac | Razvod (a/a + rok, R + datum, ustupljeno, izvorno), **obavezna kategorija** |
| 4a | `arhiva:rokovnik` | Pisarnica, referent | **Rokovnik predmeta** (pravilnik čl. 28): predmeti sa oznakom „R” po datumu roka |
| 4b | `arhiva:predmet_omot`, `predmet_stambilj` | Pisarnica | Štampa **omota predmeta** (čl. 23) i nalepnice **prijemnog štambilja** (čl. 11) |
| 5–6 | `arhiva:predaja_create`, `arhiva:prijem` | Sekretarijat OJ, arhivista | Primopredajni zapisnik, prijem |
| 7–9 | `arhiva:jedinice`, `arhivska_knjiga`, `lokacije` | Arhivista | Kutije i fascikle (nalepnica sa QR kodom), arhivska knjiga (štampa i el. oblik), police. **Arhivska knjiga stiže ranije, u fazi 6a**: ručni unos 11 rubrika, izvoz u Excel i PDF po obrascu AK (07.10.2026.). |
| 9a | `arhiva:dokument_stampa` (dodato 07.10.2026.) | Ovlašćeno lice | Štampa el. dokumenta sa naznakom „odštampani primerak elektronskog dokumenta”, mestom za svojeručni potpis i upisom u dnevnik (ZEDEIUP čl. 12, 4.6 B9) |
| 10–11 | `arhiva:reversi`, `arhiva:rokovi` | Arhivista, Uprava | Reversi; rokovi čuvanja, **rokovi obnove žiga**, predmeti bez razvoda |
| 12–13 | `arhiva:izlucivanje`, `predaja_nadleznom` | Komisija, arhivista | Lista za izlučivanje, saglasnost, uništenje; trajna građa za predaju |
| 14 | `arhiva:izvestaji` | Uprava, arhivista | Akti po OJ i mesecu, bez kategorije, opterećenost, stanje arhive, **overeno / čeka overu / greške** |
| E1 | `arhiva:digitalizacija`, `kontrola` | Pisarnica, **drugo lice** | Prijem skenova, PDF/A, kontrola istovetnosti |
| E2 | `arhiva:overa_paketi`, `overa_pokreni`, `overa_detail` | Arhivista (samo uz pravo `overa_pokreni`) | Paket overe, napredak, greške i ponavljanje, zapisnik |
| E3 | `arhiva:dokument_proveri` | Svako ko vidi predmet | Validacija overenog dokumenta i prikaz izveštaja |
| — | `arhiva:sifarnik_*`, `prilog_download`, `dokument_download` | Administrator; prema obuhvatu | Šifarnici; zaštićeno preuzimanje |

---

## 10. Zakazani poslovi

Svaki posao se upisuje u `EXPECTED_PERIODIC_TASKS`, ima Redis zaključavanje kao ostali, a worker se restartuje posle
isporuke.

| Zadatak | Kada | Red | Šta radi |
|---|---|---|---|
| `arhiva.tasks.proveri_rokove` | svaki dan 06:30 | default | Reversi (i rok do kraja naredne godine), predmeti bez razvoda, nepotvrđene dostave, nezavedena ili nedostavljena pošta od juče, **rokovnik** (dospeli „R”), **arhiva pisarnice starija od 2 godine** (za predaju depou), istekli rokovi čuvanja i izlučivanje u roku od godinu dana |
| `arhiva.tasks.podsetnik_arhivske_knjige` | 01.03. i 15.04. | default | Upis materijala iz prethodne godine do aprila i **prepis arhivske knjige do 30.04** (pravilnik čl. 43–44); Državnom arhivu, preko eArhiv-a ako se tako traži (O-17, O-26) |
| `arhiva.tasks.proveri_veze` | svaki dan 04:30 | default | Veze čiji izvor više ne postoji |
| `arhiva.tasks.obnovi_zigove` | svaki dan | potpis | Dokumenti kojima `rok_obnove` ističe u narednih N meseci dobijaju novi žig (Pravilnik čl. 7) |
| `arhiva.tasks.pripremi_potpisane` (dodato 07.10.2026.) | svaki dan | potpis | Primljeni potpisani dokumenti (slučaj C) kojima `rok_pripreme` — istek sertifikata potpisnika — ističe u narednih N dana, a još nisu pripremljeni za čuvanje: priprema ili upozorenje (tačka 17c) |
| `arhiva.tasks.proveri_integritet` | nedeljno, u delovima | potpis | Ponovo računa SHA-256. Odstupanje je incident. |
| `arhiva.tasks.revalidiraj` | mesečno, uzorak | potpis | Validacija uzorka overenih dokumenata |
| `arhiva.tasks.podsetnik_zakljucenja` | 20.12. i 31.12. | default | Podsetnik. **Knjiga se ne zaključuje automatski.** |
| `arhiva.tasks.otvori_knjige` | 01.01. u 00:05 | default | Knjige i brojači nove godine |

Obaveštenja se prikazuju u aplikaciji, jer aplikacija nema slanje e-pošte.

---

## 11. Preduslovi u postojećoj aplikaciji

Ovo su zatečena stanja iz AGENTS.md §11. Ne rešavaju se usput, ali pre prvog dokumenta sa pravnom snagom
**moraju** biti rešena, svako kao posebna odluka:

| Stanje | Zašto smeta arhivi | Mera |
|---|---|---|
| `DEBUG = True` u produkciji | Stranice grešaka otkrivaju podatke | Isključiti, uz test produkcije |
| `/media/` dostupan bez prijave | Arhiva ide na posebno skladište, ali ostali fajlovi su i dalje otvoreni | Zaštićeno serviranje |
| Lozinke baze i `SECRET_KEY` u repozitorijumu | Pečat i API ključevi ne smeju završiti tamo | Prelazak na `.env`, rotacija |
| Nema dokumentovanog vraćanja iz kopije | Pravilnik čl. 8 traži visok nivo zaštite od gubitka | Plan rezervnih kopija i probno vraćanje |

---

## 12. Faze implementacije

Svaka faza se isporučuje posebno, sa testovima (`--settings=ims_erp.settings.testing`) i poglavljem u
`dokumentacija/docs/`. Šta mora biti spremno pre svake faze dato je u odeljku 1.

| Faza | Sadržaj | Zavisi od | Rezultat |
|---|---|---|---|
| **0 — Dogovor, pravo, nabavka** | Stavke iz odeljka 1.2 i 1.3, i pokretanje stavki iz 1.4 (ponude, ovlašćena lica, interna pravila). Preduslovi iz odeljka 11. | — | Potvrđen format broja i pravilo roka, izabrane preporučene stavke Liste, utvrđeno šta radi Kancelarko, testni nalog za pečat i žig |
| **1 — Osnova i delovodnik** (koraci 1–2) | Aplikacija `arhiva`, šifarnici, uvoz Liste, knjige, brojač, `zavedi()`, podbroj, storno, zaključenje, ekrani pisarnice i delovodnika, štampa, Excel, zaštićeno preuzimanje, dozvole i obuhvat po registru | 1.2 | Probni rad pisarnice uporedo sa sadašnjim načinom vođenja (programa nema) |
| **2 — Tok predmeta** (koraci 3–4) | Dostavne knjige, potvrda prijema, Moji predmeti, završetak sa obaveznom kategorijom i rokom, otprema i P-3, interna prepiska | 1, 1.3 | Predmet prolazi ceo tok |
| **3 — Potpisni servis** | pyHanko, red i worker `potpis`, klijent pružaoca (pečat, TSA), PAdES-B-LTA, validacija, `Overa`, `DnevnikArhive`, priprema PDF/A, veraPDF | testni nalog (1.4, tačka 13) | Overa 1 i 1.000 testnih dokumenata sa izveštajem validacije |
| **4 — Povezivanje i overa dokumenata iz aplikacije** (slučaj B) | `VezaDokumenta`, adapteri, `{% arhiva_panel %}`, **prelazak brojača zahteva na arhivu**, overa rešenja pri izdavanju i paketno. Zatim disciplinski postupci, ugovori, nabavka, SEF (slučaj C), ostalo. | 1, 3, 1.4 (ugovor, pravila, preduslovi) | Rešenja izlaze kao overen PDF sa delovodnim brojem. Najbrža vidljiva korist. |
| **5 — Digitalizacija i masovna overa** (slučaj A) | Prijem skenova, OCR, PDF/A, **kontrola drugog lica**, paket overe, zapisnik o overi, metapodaci, ekrani E1–E3 | 2, 3, O-8 i O-14; **mišljenje nadležnog arhiva pre digitalizacije** (1.5, tačka 21a, dodato 07.10.2026.) | Pisarnica overava ulaznu poštu paketno |
| **6a — Arhivska knjiga** (dodato 07.10.2026.) | `UpisArhivskeKnjige` sa 11 rubrika obrasca AK i poljima `nosac`, `format`, `kapacitet_mb`, `uredjaj_lokacija`, `broj_saglasnosti`; **ručni unos** (bez veze sa jedinicama i predmetima, koja dolazi u fazi 6); izvoz u Excel i PDF po obrascu; podaci o stvaraocu (`Stvaralac`); format za eArhiv kada se sazna (O-17); **sve što danas daje Kancelarko** (O-31), uz preuzimanje poslednjeg rednog broja arhivske knjige iz Kancelarka (redni broj se nastavlja, čl. 43) | 1 (šifarnik Liste), 1.3 tačka 12e, odgovori A1–A7 | **Arhivska knjiga za 2026. upisana i prepis poslat do 30.04.2027.** Ako aplikacija do 31.03.2027. ne proizvede isto što Kancelarko, 2026. se još jednom šalje iz Kancelarka. |
| **6 — Fizička arhiva** (koraci 5–9) | Primopredaja, prijem, jedinice sa QR nalepnicom, lokacije; **povezivanje arhivske knjige iz faze 6a** sa jedinicama i predmetima (izmenjeno 07.10.2026.: sama knjiga je izdvojena u fazu 6a) | 2, 6a | Arhiva u sistemu |
| **7 — Dugoročno čuvanje** | Obnova žigova, provera integriteta, revalidacija, izveštaj „ističe u 90 dana“, provera rezervne kopije i probno vraćanje. Sve na lokalnom serveru; pružalac čuvanja se ne koristi. | 3, 5 | Ispunjen Pravilnik čl. 5–8 za čuvanje na lokalnom serveru |
| **8 — Praćenje i izlučivanje** (koraci 10–14) | Reversi, rokovi, izlučivanje sa saglasnošću (papir se uništava samo **izlučivanjem po isteku roka**, ne posle digitalizacije), popis sa rednim brojem iz arhivske knjige i Liste, predaja nadležnom arhivu uz izvoz delovodnika, izveštaji | 6, 7, O-10, O-26 | Zatvoren ceo tok |
| **9 — Početak elektronskog delovodnika** | Knjige za 2027. otvorene od broja 1, obuka, izmena IU 03. **Nema uvoza** ranijih godina delovodnika (programa za delovodnik nema, O-2); ranije evidencije ostaju gde su. Arhivska knjiga iz Kancelarka — faza 6a. **Datum početka: 01.01.2028.** (pomereno sa 01.01.2027, revizija 26.11.2026.) | 1, 2 | Jedan delovodnik, u aplikaciji |

**Okvirni redosled, revidiran 26.11.2026. (odeljak 1.0):**
- **do 30.04.2027:** samo faza 6a, proširena uvozom ranijih upisa iz Kancelarka; u aplikaciji gotova do 31.01.2027;
- **jesen 2027:** probni rad delovodnika, faze 0, 1 i 2; izmena pravilnika, korak 1, do 20.12.2027;
- **01.01.2028:** faza 9, početak elektronskog delovodnika;
- **posle toga:** faze 3–8, redosledom iz tabele.

**Raniji redosled (do 26.11.2026, ne važi):**
- **pre 01.01.2027:** faze 0, 1, 2 i 9; uporedo 3 i prvi deo faze 4 (rešenja);
- **prvi kvartal 2027:** 5 i ostatak faze 4; **6a do 31.03.2027**, da arhivista upiše 2026. i pošalje prepis do 30.04.2027
  (dodato 07.10.2026.);
- **tokom 2027:** 6, 7 i 8, kada počne predaja završenih predmeta iz 2027.

---

## 13. Testovi

| Oblast | Obavezni testovi |
|---|---|
| Brojevi | Dva istovremena zavođenja ne dobijaju isti broj. Posle zaključenja knjige nema upisa. Storno čuva broj. Brojevi zahteva posle prelaska nastavljaju niz bez rupe i ponavljanja. |
| Pristup | Korisnik vidi samo predmete u svom obuhvatu (na registru, `override_settings`). Preuzimanje bez dozvole daje 403. |
| Tok i rokovi | Ne može se završiti bez kategorije. Istek se računa za svaku vrstu `pocetak_roka`. Predmet ne može u dve jedinice. |
| Overa | Overen dokument se validira kao PAdES-B-LTA. Izmena jednog bajta ruši validaciju i proveru heša. Paket od 1.000 dokumenata se završava i nastavlja posle prekida. Dokument bez kontrole drugog lica ne ulazi u paket. Nema dvostruke overe. Pružalac se u testovima zamenjuje lažnim klijentom; postoji i jedan ručni test sa testnim sertifikatom. |
| Čuvanje | Obnova žiga se pokreće pre isteka. Dnevnik ne može da se izmeni. Overen fajl ne može da se obriše mimo izlučivanja. Potpisan dokument kome ističe sertifikat potpisnika ulazi u pripremu ili upozorenje. Metapodaci i podaci o stvaraocu su u overenom delu (izmena metapodatka ruši validaciju). |
| Arhivska knjiga (faza 6a) | Redni broj se nastavlja iz godine u godinu. El. upis traži format, MB i uređaj; papirni broj jedinica i lokaciju. Izvoz ima 11 rubrika obrasca AK. |
| Izlučivanje | Kandidat je samo jedinica kojoj je istekao rok, koja nije „trajno“ i nije na reversu. Papir ide u uništenje samo kroz izlučivanje po isteku roka. |
| Veze | Snimak ostaje posle brisanja izvora. Postojeći testovi `hr`, `pravna`, `ugovori` i `finansije` i dalje prolaze. |

---

## 14. Otvorena pitanja

Rokovi i nosioci su u odeljku 1.

| # | Pitanje | Zašto je važno | Pre faze |
|---|---|---|---|
| O-1 | ~~Format delovodnog broja~~ — **odlučeno 05.10.2026.: ide postojeći način brojanja.** Jedan niz osnovnih brojeva za ceo Institut po godini (kao pravilnik čl. 12, 15), uz oznaku OJ (`43-15238`, podbroj `/2`), kao danas u Kadrovima; nema niza po OJ. | — | — |
| O-2 | ~~Iz kog programa je izvezen `Delovodnik 2024.xlsx`~~ — **zatvoreno 05.10.2026.:** programa za delovodnik nema, tabela je bila primer. Nema zamene ni uvoza; elektronski delovodnik počinje 01.01.2027. (Kancelarko se koristi za slanje Državnom arhivu — O-31.) | — | — |
| O-3 | ~~Treba nam Pravilnik o kancelarijskom i arhivskom poslovanju Instituta~~ — **zatvoreno 05.10.2026.** Važi pravilnik iz 2023 (odeljak 4.5); IU 03 se poziva na zamenjeni pravilnik iz 2005. | — | — |
| O-4 | ~~Elektronska potvrda prijema~~ — **odlučeno 11.10.2026.: može**, uz izmenu pravilnika (4.6, A3); služba po želji vodi i papir. Otprema poštom (P-3) ostaje na papiru. Šta aplikacija štampa: E1–E2. | — | 2 |
| O-5 | ~~Da li se faks još koristi?~~ — **zatvoreno 11.10.2026.: ne koristi se**, knjiga faks poruka se ne vodi. | — | — |
| O-6 | **Pravilo za početak roka** — **odlučeno 11.10.2026.: od nastanka dokumenta** (7.1). Otvoreno: predmet sa više akata, stavke sa događajem, „trajno operativno” (C1–C3, B7) i pisana potvrda direktora (U2) | Formula | 2 |
| O-7 | Sporne stavke Liste: računi 10 ili 5 godina, duplikati, oznaka 426. **Dopuna 11.10.2026.:** Lista je odobrena od Državnog arhiva i ne menja se; arhivar bira preporučene stavke (B1–B9). | Pre uvoza šifarnika | 1 |
| O-8 | Skenira li se **svaki** ulazni akt ili samo neke vrste? | Opterećenje pisarnice i skladišta | 5 |
| O-10 | Ko je komisija za izlučivanje? Nadležni arhiv je po pravilniku **Državni arhiv Srbije** (čl. 51–53); za prepis arhivske knjige pravilnik pominje „nadležni Istorijski arhiv” (čl. 44) — potvrditi (O-24). Da li saglasnost za uništenje traži zakon ili samo interni pravilnik — zavisi od O-26 (dopuna 07.10.2026.). | Put dokumenata za saglasnost | 8 |
| O-11 | ~~Brisanje zapisa zavedenih u delovodnik~~ — **odlučeno 11.10.2026.: delovodnik ne dira niko osim arhivara**; zapis zaveden u delovodnik ne briše se u drugom modulu dok ga arhivar ne stornira (8, 6.9). | — | 4 |
| O-12 | Da li ćemo sistem za čuvanje voditi **po pravilima ISO/IEC 27001** (interna pravila, procena rizika, pristup, kopije i probno vraćanje, incidenti, dnevnik)? **Sertifikat nije obavezan.** | Uslov za čuvanje na lokalnom serveru (Pravilnik čl. 8). **Obavezno**, jer se sve čuva lokalno (05.10.2026.). | 4 |
| O-13 | ~~Za koje kategorije sme da se uništi papir posle digitalizacije?~~ — **zatvoreno 05.10.2026.:** sve se čuva lokalno, bez kvalifikovane usluge čuvanja, pa se papir **ne uništava** (čl. 48 st. 3, ZEDEIUP čl. 63 st. 4). | — | — |
| O-14 | Da li se digitalizuje i **zatečena arhiva** ili samo nova pošta? | Skeneri, ljudi, troškovi žigova | 5 |
| O-15 | Koji akti traže **lični potpis direktora** (rešenja, odluke, ugovori), a gde je dovoljan pečat Instituta? | Obim udaljenog ličnog potpisa | 4 |
| O-16 | **SEF e-fakture**: da li ih arhiviramo sami ili se oslanjamo na čuvanje na SEF-u? | Proveriti obavezu iz Zakona o el. fakturisanju | 4 |
| O-17 | Da li je IMS obveznik **eArhiv-a** (Uredba o tehničko-tehnološkim zahtevima važi pre svega za organe javne vlasti)? **Izmenjeno 07.10.2026.: rok „odmah”** (1.2, tačka 5b). Po prezentacijama, do aprila 2027: zahtev za pristup eArhiv-u za ovlašćenog arhivara, Lista kategorija na odobrenje preko eArhiv-a, arhivska knjiga za 2026. u el. obliku (Vojkan sl. 8; Olga sl. 39). Olga (sl. 71) kaže da privatni sektor ne koristi eArhiv kao skladište — **proveriti** da li predaja Liste i AK ipak ide preko eArhiv-a (4.7, P7). **Dopuna 11.10.2026.:** IMS podleže (O-26); verovatno je to ono što danas radi Kancelarko — pitanja A3, A6 (O-31). | Ako jeste, predaja ide preko eArhiv-a, a rok je april 2027 | **odmah** (faza 6a) |
| O-18 | Budžet: pečat i žig po komadu ili paušalno | Izbor između udaljenog pečata i tokena | 3 |
| O-19 | Da li je Institut **operator važnog IKT sistema** po Zakonu o informacionoj bezbednosti (naučnoistraživačka institucija)? | Obaveze za ceo IT Instituta (odeljak 1.6) | nezavisno |
| O-20 | ~~Popis akata~~ — **zatvoreno 11.10.2026.: ne vodi se.** Svi akti se zavode odmah, svaki pod svojim osnovnim brojem `{centar}-{redni broj}`; zahtevi i rešenja Kadrova takođe. | — | — |
| O-21 | ~~Poverljivi i strogo poverljivi delovodnik~~ — **zatvoreno 11.10.2026.: ne vode se.** | — | — |
| O-22 | ~~Štampa el. primljene pošte~~ — **odlučeno 11.10.2026.: ne štampa se**; pravilnik se menja (4.6, A2). | — | — |
| O-23 | **Pravilnik o načinu evidentiranja, zaštite i korišćenja elektronskih dokumenata Instituta** (pravilnik čl. 3) — **ne postoji** (11.10.2026.); mora se doneti (Zakon čl. 14), najkasnije uz korak 2 izmene pravilnika (17b) | Uslovi za el. dokumente, overu i čuvanje | 3 |
| O-24 | Ispraviti nedoslednosti pravilnika — **popisane 11.10.2026.** član po član u dokumentu za upravu (U3): „P” ili „R” za rok (čl. 15 i 26); „nadležni Istorijski arhiv” (čl. 2, 4, 44) umesto Državnog arhiva Srbije (čl. 51–54); prazna tačka 5 u čl. 37; trocifrene oznake OJ (čl. 12) prema oznaci centra u broju; čl. 18, 19 i 22 koji se ne primenjuju; propisi iz 1981. u čl. 56; rubrike arhivske knjige (čl. 43) prema obrascu AK | Sistem prati jednu oznaku i jedan arhiv | 2 |
| O-25 | **Spoljna rezervna kopija** (van zgrade): ~~da li~~, gde i kako (drugi objekat, iznajmljen prostor, oblak) i koliko često. **Izmenjeno 07.10.2026.: kopija van zgrade je obavezna mera** (bilo je „videćemo”, 05.10.2026.). Prezentacija preporučuje najmanje jednom u 24 h, na geografski drugoj lokaciji (Vojkan sl. 88) — preporuka, ne propis. | Bez nje požar ili krađa servera uništava i el. dokumente i njihovu kopiju u zgradi; deo plana mera zaštite (čl. 21, tačka 12c) | 7 |
| O-26 | ~~Status IMS-a kao korisnika javnih sredstava~~ — **odlučeno 11.10.2026.: IMS podleže** obavezama javnog sektora (JBKJS 81541). Slanje Državnom arhivu do 30.04 je obaveza i danas se radi (Kancelarko, O-31). Uredba o klasifikaciji 14/2023 — ostaje uz O-30. | Određuje: predaju preko eArhiv-a (O-17), pisano odobrenje arhiva za uništenje (čl. 16; 4.7, P2), primenu Uredbe o klasifikaciji 14/2023 na Listu (O-30) | **odmah** |
| O-27 | **Pečat Instituta na dokumentima koji su već potpisani** (slučaj C, dodato 07.10.2026.): da li se pri pripremi za čuvanje dodaje i pečat ovlašćenog lica (Olga sl. 74: „bez obzira” na izvorni potpis), ili je dovoljno proveriti izvorni potpis i dodati žig do LTA (ZEDEIUP čl. 62 st. 1, sadašnji plan)? Pravna služba. | Broj overa i trošak (SEF ~ hiljade faktura godišnje); oblik paketa za slučaj C | 4 |
| O-28 | **El. otisak prijemnog štambilja** (dodato 07.10.2026.): zaseban sloj (anotacija van overenog sadržaja), poseban overen fajl ili samo metapodatak? U sadržaj skena se ne ugrađuje (4.6 A4 izmenjeno; ZEDEIUP čl. 61). | Istovetnost skena sa papirnim originalom i integritet overenog dokumenta | 5 |
| O-29 | **Količina u arhivskoj knjizi** (dodato 07.10.2026.): obrazac AK traži broj jedinica (fascikla, kutija, registrator), a za el. materijal format i MB; interni pravilnik čl. 44 traži dužne metre. Predlog: AK po obrascu, dužni metri samo dodatno za prepis i izlučivanje; pravilnik uskladiti uz O-24. | Polja faze 6a i izgled prepisa | 6a |
| O-31 | **Kancelarko** (dodato 11.10.2026.): šta tačno radi u njemu arhivska služba (arhivska knjiga, prepis, Lista, delovodnik?), šta se šalje Državnom arhivu do 30.04, kojim putem, ko i čime potpisuje, do kada važi licenca, može li se izvesti arhivska knjiga i koji je poslednji redni broj. Pitanja A1–A7. Cilj: aplikacija ga zamenjuje u potpunosti. | Faza 6a mora da proizvede isto; redni broj arhivske knjige se nastavlja | **odmah** (faza 6a) |
| O-30 | **Nova verzija Liste kategorija** (dodato 07.10.2026.): uz rešavanje spornih stavki (O-7) doneti novu Listu i poslati je na saglasnost — preko eArhiv-a ako se odnosi na IMS (O-17). Da li je usklađivati sa Uredbom o klasifikaciji 14/2023 (grupe 0–9) i Katalogom postupaka (O-26) i dodati kolonu „vrsta nosača”? | Saglasnost arhiva je uslov važenja rokova; Vojkan (sl. 6) preporučuje novu Listu | 6a — **nacrt pripremljen 08.12.2026.** (`aRhiva-docs/Lista kategorija - nacrt 2026 …`, pregled izmena u `.xlsx`): struktura i oznake ostaju kao u odobrenoj Listi (bez prelaska na grupe 0–9 i bez kolone „vrsta nosača”); spojeni duplikati, ispravke, računi 10 godina, 4 kategorije za elektronsko poslovanje. Čeka odluku arhivske službe o 15 predloga, zatim potpis direktora i slanje Državnom arhivu. |

(O-9 iz plana od 23.09. — da li je sken samo radna kopija — rešava ovaj plan: sken je radna kopija dok ne prođe
kontrolu i overu, a posle toga je elektronski dokument sa dokaznom snagom.)

---

## 15. Rizici

| Rizik | Mera |
|---|---|
| Unos sporiji od sadašnjeg načina vođenja (~60 upisa dnevno) | Ekran za tastaturu, podrazumevane vrednosti, probni rad |
| Kategorija se opet ne popunjava (kao 2024) | Obavezna pri završetku, predlog iz vrste akta, izveštaj „bez kategorije“ |
| Dupli delovodni brojevi | Zaključavanje brojača, unique ograničenje, test istovremenog zavođenja |
| Odluke iz odeljka 1.2 kasne, pa nema vremena za probni rad do 01.01.2027 | Kod počinje bez odluka (kostur, šifarnik, brojač iz podešavanja). Ako odluke kasne posle 31.10.2026, prelazak se pomera na 01.01.2028. Knjiga se ne deli usred godine. |
| **Overa bez stvarne provere skena** | Kontrola drugog lica kao uslov, ponovna provera uzorka, zapisnik navodi ko je proverio |
| **Istekne žig, dokument izgubi dokaznu snagu** | `rok_obnove`, dnevni posao, izveštaj „ističe u 90 dana“ |
| **Gubitak ili izmena fajlova na lokalnom serveru** | Skladište bez brisanja, SHA-256, nedeljna provera, kopija na drugom disku ili uređaju, probno vraćanje; spoljna kopija (O-25). Papirni original se čuva, pa se el. dokument u krajnjem slučaju može ponovo digitalizovati i overiti. |
| **Kompromitovan pristup pečatu** | Tajne van repozitorijuma, poseban servisni nalog, pečat samo iz potpisnog servisa, dnevnik svake upotrebe |
| Pružalac pečata ili žiga prestane sa radom ili poskupi | Standardni formati (PDF/A + PAdES) čitljivi bilo kojim alatom, kopija kod nas, ugovorni izvoz |
| Selenium ili sinhronizacije blokiraju overu | Poseban red i worker `potpis` |
| Izvorni zapis obrisan ili izmenjen | Snimak u `VezaDokumenta`, noćna provera, `pre_delete` beleženje |
| Promena Liste posle nove saglasnosti | Verzionisan šifarnik. Predmet zadržava rok iz verzije važeće pri završetku. |
| Rast skladišta | Posebna putanja, praćenje veličine, procena pre digitalizacije zatečene arhive |
| **Propušten rok 30.04.2027** za arhivsku knjigu 2026. i eventualne obaveze prema eArhiv-u (dodato 07.10.2026.) | O-17 i O-31 odmah; faza 6a do 31.03.2027; podsetnik `podsetnik_arhivske_knjige` |
| Kancelarko se ugasi pre nego što aplikacija proizvede ono što se šalje Državnom arhivu (dodato 11.10.2026.) | Licenca se ne otkazuje dok aplikacija jednom uspešno ne pošalje prepis; 2026. se po potrebi šalje još iz Kancelarka |
| **Potpisan dokument izgubi dokaznu vrednost jer je sertifikat potpisnika istekao pre pripreme** (dodato 07.10.2026.) | Rok pripreme u internim pravilima (17c), `rok_pripreme`, dnevni posao `pripremi_potpisane` |
| Kazne za nepostupanje po Zakonu o arhivskoj građi (50.000–2.000.000 din za pravno lice, 5.000–150.000 din za odgovorno lice) | Formalni akti iz tačaka 12b, 12c, 17a, 17d pre prelaska |

---

## Izvori

- [Zakon o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanju](https://www.paragraf.rs/propisi/zakon-o-elektronskom-dokumentu-elektronskoj-identifikaciji-i-uslugama-od-poverenja-u-elektronskom-poslovanju.html)
- [Pravilnik o uslovima i tehnološkim rešenjima za pouzdano elektronsko čuvanje dokumenata](https://www.paragraf.rs/propisi/pravilnik-uslovi-tehnoloska-resenja-pouzdano-elektronskog-cuvanja-dokumenata.html)
- [Uredba o uslovima za pripremu dokumenata za pouzdano elektronsko čuvanje i formatima dokumenata](https://www.paragraf.rs/propisi/uredba-uslovi-priprema-dokumenata-za-pouzdano-elektronsko-cuvanje-formati-dokumenata.html)
- [Uredba o tehničko-tehnološkim zahtevima i procedurama za čuvanje i zaštitu arhivske građe i dokumentarnog materijala u elektronskom obliku](https://www.paragraf.rs/propisi/uredba-tehnicko-tehnoloskim-zahtevima-procedurama-za-cuvanje-i-zastitu-arhivske-gradje.html)
- [Zakon o arhivskoj građi i arhivskoj delatnosti](https://www.paragraf.rs/propisi/zakon-o-arhivskoj-gradji-i-arhivskoj-delatnosti.html)
- [Zakon o informacionoj bezbednosti (2025) — publikacija PARS sa tekstom zakona](https://www.pars.rs/public/Dokumenti/Publikacije/1955/Zakon-o-informacionoj-bezbednosti-Republike-Srbije.pdf)
- [Paragraf — Šta je elektronsko arhiviranje, pitanja i odgovori](https://www.paragraf.rs/kancelarko/pitanja-odgovori-elektronsko-arhiviranje.html)
- [Registar pružalaca kvalifikovanih usluga od poverenja](https://mit.gov.rs/tekst/sr/583/registar-pruzalaca-kvalifikovanih-usluga-od-poverenja-.php)
- [TIM ERP — elektronsko arhiviranje i arhivska knjiga (primer drugog ERP-a)](https://www.tim-erp.com/ERPX_WEB/L36/helpPage.awp?P1=237)
- Olga Zorić, „Elektronsko arhiviranje” (`podaci/dokumenti/arhiva/e-Arhiviranje Oktobar 2026.pptx`) — odeljak 4.7
- Vojkan Stanković, „eArhiviranje – postupanja i realna rešenja” (`podaci/dokumenti/arhiva/eArhiviranje Vojkan Окт2026.pptx`;
  delom promocija softvera, naslovni slajd „Jul 2021”) — odeljak 4.7
