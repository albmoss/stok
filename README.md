# Stok

## TL;DR

- Lokalny panel (dashboard) dla małych i średnich sklepów stacjonarnych: magazyn, sprzedaż z kas, dostawy, faktury i zamówienia do hurtowni w jednym miejscu.
- Wczytuje nieuporządkowane eksporty (PC-Market, Subiekt, raporty z kas, JPK_MAG, KSeF) i przed zapisem pokazuje wiersze do poprawy.
- Podpowiada, co i ile zamówić u którego dostawcy, i pokazuje, skąd wzięła się każda liczba.
- Startuje komendą `uv run stok`, bez kont i kluczy API. Klucz do modelu językowego jest opcjonalny, a kod sprawdza każdą jego odpowiedź.
- 40 testów, dwa przykładowe sklepy (520 i 1050 produktów), prezentacja w [`opis_rozwiazania.md`](opis_rozwiazania.md), zapisy sesji z agentami w [`sesje_agentow/`](sesje_agentow/).

![Pulpit sklepu](docs/pulpit.png)

## Jaki problem rozwiązuje i dla kogo

Dla właścicieli i kierowników małych sklepów (spożywczych, wielobranżowych, dom i ogród), którzy nie mają czasu codziennie skakać między programem magazynowym, raportami z kasy, fakturami, KSeF-em, księgowością i ręcznymi zamówieniami.

Stok zbiera te codzienne rzeczy w jednym miejscu. Porządkuje magazyn, sprzedaż, dostawy i biurokrację (KSeF, Biała Lista VAT, eksport dla księgowości), oszczędza czas i tworzy wspólną bazę sklepu, pod którą łatwo podpinać kolejne narzędzia AI.

## Jak uruchomić

Potrzebny jest `uv` (Python 3.12 lub nowszy). Aplikacja nie wymaga zakładania kont ani kluczy API.

```bash
uv run stok
```

Panel działa pod adresem `http://127.0.0.1:8000`. Przy pierwszym starcie ładują się dwa syntetyczne sklepy (spożywczy z 520 produktami oraz dom i ogród z 1050), a w `data/samples/` leżą przykładowe pliki eksportu do przetestowania importu (CSV z PC-Market, JSON z Subiekta, `.epp`, raport kasowy, `JPK_MAG`, faktura KSeF).

Domyślnie wszystko działa lokalnie bez klucza API (wzór konfiguracji jest w `.env.example`). Po wklejeniu własnego klucza w Ustawieniach dochodzą dwie opcje: przypisywanie kategorii nieznanym produktom oraz odczyt faktur ze zdjęcia lub PDF. Wynik modelu jest sprawdzany przez kod i pokazany użytkownikowi przed zapisaniem.

Testy:

```bash
uv run pytest
```

40 testów sprawdza miejsca, w których najłatwiej o błąd: zmiany stanów i przyjęcia dostaw, import niekompletnych plików, kategoryzację, wyszukiwanie oraz obsługę KSeF, Białej Listy VAT, eksportu księgowego i kasy POS.

## Najważniejsze decyzje, alternatywy i zmiany w trakcie pracy

Dane siedzą w jednym lokalnym pliku SQLite (`data/stok.db`), bo aplikacja ma startować jedną komendą bez osobnego serwera bazy, a stany magazynowe muszą zmieniać się w transakcjach, czego zwykłe pliki JSON nie zapewnią.

Backend jest w Pythonie (FastAPI), a frontend w czystym HTML, CSS i JavaScript, żeby nie potrzebować Node.js ani osobnego budowania.

Każda zmiana w bazie zapisuje w tej samej transakcji zdarzenie do osobnej tabeli. Na razie to dziennik zmian, a później z tej kolejki będą korzystać integracje (mail, SMS, asystent AI). Rozważałem Redisa albo RabbitMQ, ale dla jednego sklepu to dodatkowa usługa do postawienia bez realnego zysku.

Kategorie nadaje najpierw kod: zapisane reguły, skróty z programów ERP i słownik polskich nazw. Model językowy dostaje tylko produkty, których reguły nie rozpoznały, a kod odrzuca jego odpowiedź, jeśli kategoria jest spoza listy albo przeczy nazwie (np. jedzenie w chemii, karma dla zwierząt w spożywce).

Propozycje zamówień liczą się z prostej średniej sprzedaży z ostatnich 7 i 30 dni (z większą wagą dla ostatniego tygodnia), z uwzględnieniem czasu dostawy, towaru już zamówionego i krótszego zapasu dla świeżych produktów. Bez modelu prognostycznego, bo właściciel ma rozumieć wynik i móc go poprawić, a obok każdej pozycji panel pokazuje, skąd wzięła się liczba.

Projekt zaczął się od prostego widoku jednego sklepu. W trakcie pracy doszły rzeczy, które wyszły przy testowaniu na większej liczbie produktów: kilka sklepów naraz, wielu dostawców dla jednego produktu, ręczne potwierdzanie realnej ilości przy odbiorze dostawy (PZ), poprawianie błędnych wierszy przy imporcie oraz obsługa biurokracji (KSeF, Biała Lista VAT, księgowość, POS).

## Gdzie agent się pomylił i jak to wyszło

Pracowałem w T3 Code. Główny agent (Gemini 4 Neon) rozdzielał zadania na subagentów, część backendu i frontendu pisał Claude Opus 5.5 przez Kiro. Kod sprawdzały potem inne modele na czystym kontekście (GPT-6 Luna przez Codex i Gemini 4 Hydrogen), a ja przeklikiwałem panel na żywo.

- Pierwsze warianty interfejsu wyglądały jak typowy szablon AI: kafelki z liczbami i ściany tabel. Druga runda (po trzy warianty od dwóch różnych modeli) też nie pasowała, bo każdy wariant miał układ dwóch paneli i kilkadziesiąt produktów, a prawdziwy sklep ma ich setki albo tysiące. Zmieniłem kolejność pracy: najpierw realistyczna baza (520 i 1050 produktów) i backend, potem interfejs pod te dane.
- Agent nie założył repozytorium na starcie, choć było to w poleceniu. Zauważyłem po około godzinie, stąd pierwszy commit jest duży.
- Przy imporcie pliku bez kodów SKU automatycznie nadany kod mógł trafić na istniejący produkt i nadpisać jego stan i ceny. Znalazł to przegląd kodu w Codex. Poprawka ma test `test_auto_generated_sku_never_overwrites_existing_product_on_merge`.
- Aplikacja przy starcie zawsze czytała domyślny `.env` i ignorowała ustawioną ścieżkę `STOK_ENV_PATH`. Wyszło przy automatycznym przeklikaniu panelu w przeglądarce bez okna.
- Przed publikacją repo dwa niezależne audyty znalazły: webhook kasy przyjmował paragony bez tokenu, gdy nagłówek był pusty; po wystawieniu panelu w sieci lokalnej endpointy administracyjne działały bez uwierzytelnienia; zapis zamówienia i wczytanie XML z KSeF wywoływały nieistniejące funkcje; podgląd importu pokazywał w tabeli słowo `false`. Wszystko poprawione w commicie `7b7005d`.
- Przy robieniu zrzutów ekranu do prezentacji zauważyłem, że zakładka „Pozycje zamówienia” pokazywała 0 po wczytaniu braków od dostawcy. Licznik odświeżał się dopiero po przełączeniu zakładki.

## Czego nie zrobiono i co dalej

Główny kolejny krok to własny asystent (agent AI), z którym przedsiębiorca może pisać albo rozmawiać. Taki agent pracowałby bezpośrednio na bazie sklepu w panelu: obsługiwałby codzienne rzeczy za właściciela, sprawdzał braki, przygotowywał zamówienia i podsumowania.

Poza asystentem brakuje jeszcze automatycznej wysyłki zamówień mailem i SMS-em (teraz panel generuje gotową treść) oraz kont i ról użytkowników (właściciel, kasjer, magazynier).

## Prezentacja i zapisy sesji

- Prezentacja rozwiązania (krótki dokument z diagramami i zrzutami): [opis_rozwiazania.md](opis_rozwiazania.md).
- Zapisy sesji z agentami: [sesje_agentow/](sesje_agentow/).
