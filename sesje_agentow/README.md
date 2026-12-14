# Zapisy sesji z agentami

Całą pracę prowadziłem w T3 Code. Są tu dwa zapisy:

- [01_budowa_panelu_stok.md](01_budowa_panelu_stok.md) (7.2 MB): budowa aplikacji. Wątek główny prowadził Gemini 4 Neon w Antigravity i zlecał zadania subagentom: Claude Opus 5.5 przez Kiro, kolejnym instancjom Neona, GPT-6 Luna przez Codex do przeglądu kodu oraz Gemini 4 Hydrogen do audytów przed publikacją. Wszystko jest w jednym pliku, najpierw wątek główny, potem każdy subagent po kolei. Na górze jest spis treści, a przy każdym zleceniu link do zapisu tego subagenta.
- [02_przygotowanie_materialow_do_rekrutacji.md](02_przygotowanie_materialow_do_rekrutacji.md) (0.2 MB): osobny czat, w którym pisałem README i prezentację na podstawie PDF-a z zadaniem.

GitHub nie wyświetla plików większych niż około 2 MB, więc pierwszy plik najlepiej otworzyć jako [surowy tekst](https://raw.githubusercontent.com/albmoss/stok/main/sesje_agentow/01_budowa_panelu_stok.md) albo pobrać i otworzyć w edytorze Markdown.

Zapisy wyeksportowałem skryptem z lokalnej bazy T3 Code: moje wiadomości, odpowiedzi agentów, ich rozumowanie, polecenia, wywołania narzędzi z wynikami i diffy plików, w kolejności chronologicznej. Co zmieniłem względem oryginału:

- ścieżki z nazwą użytkownika zamienione na `~`, a klucze, tokeny, adresy e-mail i IP na znaczniki `[UKRYTY_KLUCZ]`, `[EMAIL]`, `[IP]`,
- wyniki odczytu moich prywatnych notatek, globalnych instrukcji i plików z innych moich projektów zastąpione krótką adnotacją,
- pola dłuższe niż 40 000 znaków (głównie wygenerowane dane i duże diffy) ucięte z adnotacją,
- nagłówki wewnątrz wiadomości przesunięte o poziom niżej, żeby nie psuły spisu treści,
- załączone zrzuty ekranu są wymienione z nazwy, bez samych plików.

Pominąłem ostatnią sesję, w której agent eksportował te zapisy i porządkował repozytorium, bo jest w niej dużo szczegółów mojego lokalnego środowiska. Godziny są w UTC.
