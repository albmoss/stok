# Stok: opis rozwiązania

## Problem i dla kogo

Aplikacja powstała dla właścicieli i kierowników małych oraz średnich sklepów stacjonarnych (spożywczych, wielobranżowych, dom i ogród). Na co dzień nie mają czasu skakać między kilkoma narzędziami: stany są w programie magazynowym, sprzedaż w raportach z kasy, faktury w mailu albo w KSeF-ie, a zamówienia do hurtowni i dokumenty dla księgowości ogarnia się ręcznie.

Stok zbiera te rzeczy w jednym panelu operacyjnym. Porządkuje magazyn, sprzedaż, dostawy i codzienną biurokrację (komunikację z KSeF, sprawdzanie kontrahentów na Białej Liście VAT, eksport dla księgowości i połączenie z kasą POS), oszczędza czas i buduje wspólną bazę sklepu, pod którą można podpinać kolejne integracje oraz narzędzia AI.

## Przyjęte założenia

- Jedna komenda uruchomienia (`uv run stok`), bez zakładania kont i bez dodatkowej infrastruktury.
- Pełna użyteczność w trybie bez klucza API, z opcjonalnym dodaniem własnego klucza do dodatkowych funkcji AI.
- Syntetyczne dane o realnej skali na starcie (dwa przykładowe sklepy: 520 i 1050 produktów oraz przykładowe pliki eksportu), bez prawdziwych danych osobowych.
- Użytkownik zatwierdza każdą zmianę stanu magazynowego, zarówno po imporcie niekompletnego pliku, jak i przy odbiorze dostawy.

## Jak działa aplikacja u podstaw

```mermaid
flowchart LR
    RAW["Rozproszone dane (pliki ERP, kasa POS, faktury)"] --> CLEAN["Uporządkowanie i weryfikacja danych"]
    CLEAN --> DB[("Wspólna baza sklepu (magazyn, sprzedaż, faktury)")]
    DB --> UI["Panel operacyjny (dashboard dla właściciela)"]
    DB <--> EXT["Biurokracja i integracje (KSeF, Biała Lista VAT, księgowość, POS)"]
    DB <--> NEXT["Dalsze rozszerzenia (asystent AI na danych, automatyczny mail i SMS)"]
```

Całość opiera się na jednym przepływie. Rozproszone dane ze sklepu (eksporty z programów handlowych, raporty z kas, faktury) przechodzą przez warstwę porządkowania i poprawiania braków, po czym trafiają do jednej wspólnej bazy sklepu. Z tej bazy korzysta panel operacyjny oraz moduły od biurokracji i integracji (KSeF, weryfikacja VAT, eksport księgowy, kasa POS). Taka konstrukcja pozwala bez przepisywania całości dopinać kolejne elementy, takie jak asystent AI działający na danych sklepu czy automatyczna wysyłka zamówień.

## Jak to wygląda

Pulpit: braki pogrupowane po dostawcach, dostawy w drodze i utarg z kas.

![Pulpit](docs/pulpit.png)

Import eksportu z PC-Market: kodowanie cp1250, wiersz nad tabelą i podsumowanie są wykrywane, kolumny dopasowane, a produkty bez kategorii dostają propozycję przed zapisem.

![Import](docs/import.png)

Zamówienie do dostawcy z wczytanych braków. Przy każdej pozycji widać stan, średnią sprzedaż i czas dostawy, z których wyszła ilość.

![Zamówienie](docs/zamowienie.png)

## Tryb bez klucza i opcjonalne AI

```mermaid
flowchart TD
    IN["Nowy produkt bez kategorii lub zdjęcie faktury"] --> KEY{"Czy podano klucz API?"}
    KEY -->|Nie| LOCAL["Tryb lokalny (reguły słownikowe, ręczne wpisanie lub symulacja)"]
    KEY -->|Tak| LLM["Model AI (propozycja kategorii lub odczyt faktury)"]
    LLM --> CHECK["Sprawdzenie przez kod i akceptacja użytkownika"]
    LOCAL --> SAVE["Zapis w bazie sklepu"]
    CHECK --> SAVE
```

Bez klucza API działają wszystkie główne ekrany panelu, importy, biurokracja oraz lokalna kategoryzacja po regułach. Po dodaniu własnego klucza w Ustawieniach model pomaga przy nieznanych produktach i odczycie zdjęć lub PDF faktur, a wynik zawsze przechodzi przez weryfikację w kodzie i akceptację człowieka.

## Co można podłączyć dalej

Największym rozwinięciem po tym etapie jest wbudowany asystent (agent AI), z którym przedsiębiorca pisze albo rozmawia, a agent wykonuje codzienne operacje bezpośrednio na bazie sklepu w panelu. Kolejne naturalne kroki to automatyczna wysyłka zamówień mailem i SMS-em oraz konta z rolami użytkowników (właściciel, kasjer, magazynier).
