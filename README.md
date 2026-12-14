# Stok

Lokalny panel operacyjny (dashboard) dla małych i średnich sklepów stacjonarnych.

## Jaki problem rozwiązuje i dla kogo

Dla właścicieli i kierowników małych sklepów (spożywczych, wielobranżowych, dom i ogród), którzy nie mają czasu codziennie skakać między programem magazynowym, raportami z kasy, fakturami, KSeF-em, księgowością i ręcznymi zamówieniami.

Stok zbiera te codzienne rzeczy w jednym miejscu. Porządkuje magazyn, sprzedaż, dostawy i biurokrację (KSeF, Biała Lista VAT, eksport dla księgowości), oszczędza czas i tworzy wspólną bazę sklepu, pod którą łatwo podpinać kolejne narzędzia AI.

## Jak uruchomić

Wymagany jest Python 3.12+ oraz `uv`. Aplikacja nie wymaga zakładania kont ani kluczy API.

```bash
uv run stok
```

Panel działa pod adresem `http://127.0.0.1:8000`. Przy pierwszym starcie ładują się dwa syntetyczne sklepy (spożywczy 520 produktów oraz dom i ogród 1050 produktów), a w `data/samples/` leżą przykładowe pliki eksportu do przetestowania importu (CSV z PC-Market, JSON z Subiekta, `.epp`, raport kasowy, `JPK_MAG`, faktura `KSeF`).

Domyślnie wszystko działa lokalnie bez klucza API (wzór konfiguracji jest w `.env.example`). Wklejenie własnego klucza w Ustawieniach odblokowuje dwie dodatkowe opcje: przypisywanie kategorii nieznanym produktom oraz odczyt faktur ze zdjęcia lub PDF. Wynik modelu jest sprawdzany przez kod i pokazany użytkownikowi przed zapisaniem.

Testy:

```bash
uv run pytest
```

Ponad 30 testów sprawdza najbardziej wrażliwe miejsca: zmiany stanów i przyjęcia dostaw, import niekompletnych plików, kategoryzację, wyszukiwanie oraz obsługę KSeF, Białej Listy VAT, eksportu księgowego i kasy POS.

## Najważniejsze decyzje, alternatywy i zmiany w trakcie pracy

Dane siedzą w jednym lokalnym pliku SQLite (`data/stok.db`), żeby aplikacja startowała jedną komendą bez stawiania osobnego serwera bazy, a jednocześnie pilnowała spójności stanów lepiej niż zwykłe pliki JSON.

Backend jest w Pythonie (FastAPI), a frontend w czystym HTML, CSS i JavaScript, żeby uniknąć Node.js i osobnego budowania.

Propozycje zamówień liczą się z prostej średniej sprzedaży z ostatnich 7 i 30 dni (z większą wagą dla ostatniego tygodnia), z uwzględnieniem czasu dostawy, towaru już zamówionego i krótszego zapasu dla świeżych produktów. Obok każdej pozycji panel pokazuje, skąd wzięła się ta liczba.

Projekt zaczął się od prostego widoku jednego sklepu. W trakcie pracy doszły kolejne rzeczy wynikające z testowania na większej liczbie produktów: kilka sklepów naraz, wielu dostawców dla jednego produktu, ręczne potwierdzanie realnej ilości przy odbiorze dostawy (PZ), poprawianie błędnych wierszy przy imporcie oraz obsługa biurokracji (KSeF, Biała Lista VAT, księgowość, POS).

## Gdzie agent się pomylił i jak to wyszło

Przy zapisywaniu ustawień aplikacja potrafiła ignorować ścieżkę do pliku `.env`, a przy ponownym imporcie plików bez kodów SKU automatyczne numery wchodziły w konflikt i nadpisywały wcześniejsze produkty. Wyszło to podczas ręcznego testowania i zostało zabezpieczone testami.

Pierwsze wersje interfejsu były też przeładowane i rozjeżdżały się z backendem (brakowało np. prostego przycisku przyjęcia towaru prosto przy fakturze, a przy ukrytych elementach pojawiały się błędne etykiety). Po przeklikaniu panelu na żywo trzeba było uprościć ekrany i dopasować frontend do backendu.

## Czego nie zrobiono i co dalej

Główny kolejny krok to własny asystent (agent AI), z którym przedsiębiorca może pisać albo rozmawiać. Taki agent pracowałby bezpośrednio na bazie sklepu w panelu: obsługiwałby codzienne rzeczy za właściciela, sprawdzał braki, przygotowywał zamówienia i podsumowania.

Poza asystentem AI brakuje jeszcze automatycznej wysyłki zamówień mailem i SMS-em (teraz panel generuje gotową treść) oraz kont i ról użytkowników (właściciel, kasjer, magazynier).

## Prezentacja rozwiązania

Krótki opis założeń i działania aplikacji z diagramami: [opis_rozwiazania.md](opis_rozwiazania.md).
