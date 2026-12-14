import csv
import io
import json
import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from . import db
from .config import SAMPLES_DIR

SAMPLE_FILES = [
    {
        "key": "pcmarket_spozywczy",
        "filename": "pcmarket_spozywczy.csv",
        "label": "PC-Market (CSV, 520 SKU, cp1250)",
        "import_kind": "catalog",
        "format": "csv",
        "description": "Eksport asortymentu spożywczego z kodami grup ERP, przecinkami dziesiętnymi i wierszem RAZEM.",
    },
    {
        "key": "subiekt_dom_ogrod",
        "filename": "subiekt_dom_ogrod.json",
        "label": "Subiekt / BaseLinker (JSON, 600 SKU)",
        "import_kind": "catalog",
        "format": "json",
        "description": "Zagnieżdżony katalog Dom i Ogród z markami, gramaturami i brakującymi kategoriami.",
    },
    {
        "key": "subiekt_gt_towary",
        "filename": "subiekt_gt_towary.epp",
        "label": "InsERT Subiekt GT (EDI++ .epp, 120 SKU)",
        "import_kind": "catalog",
        "format": "epp",
        "description": "Plik komunikacji EDI++ (.epp, Windows-1250) z sekcją TOWARY z Subiekta GT.",
    },
    {
        "key": "kasa_paragony_dzienne",
        "filename": "kasa_paragony_dzienne.csv",
        "label": "Raport kasowy POS KASA-01 (CSV, 85 pozycji)",
        "import_kind": "pos_sales",
        "format": "csv",
        "description": "Dzienne paragony z kasy Posnet z wagowymi kodami EAN 27... i jednym nieznanym kodem.",
    },
    {
        "key": "jpk_mag_przyklad",
        "filename": "jpk_mag_przyklad.xml",
        "label": "JPK_MAG (XML, PZ + WZ + RW)",
        "import_kind": "jpk_mag",
        "format": "xml",
        "description": "Struktura JPK_MAG z dokumentami przyjęcia PZ, wydania WZ i rozchodu wewnętrznego RW.",
    },
]


def sample_file_path(key: str) -> Path:
    for entry in SAMPLE_FILES:
        if entry["key"] == key:
            return SAMPLES_DIR / entry["filename"]
    raise db.NotFoundError(f"Nieznany plik przykładowy: {key}")


def _ean13(prefix12: str) -> str:
    digits = [int(c) for c in prefix12[:12]]
    s = sum(d if i % 2 == 0 else d * 3 for i, d in enumerate(digits))
    check = (10 - (s % 10)) % 10
    return f"{prefix12[:12]}{check}"


GROCERY_SUPPLIERS = [
    ("Mlekpol Dystrybucja", "7180002345", "zamowienia@mlekpol-dystr.example", "+48 22 511 40 10", 2, "Pn, Śr, Pt", "14:00", 600.0, 14, "Dostawy chłodnicze rano 06:00-08:00"),
    ("Piekarnia Rzemieślnicza Kłos", "5261142890", "biuro@piekarniaklos.example", "+48 22 612 31 04", 1, "Pn-Sb", "19:00", 250.0, 7, "Codzienna dostawa świeżego pieczywa"),
    ("Zakłady Mięsne Kresy", "5420091844", "hurt@zmkresy.example", "+48 85 740 12 88", 2, "Wt, Cz, Sb", "13:00", 700.0, 14, "Wędliny paczkowane i na wagę"),
    ("Giełda Owocowo-Warzywna Bronisze Hurt", "1180029311", "logistyka@warzywa-hurt.example", "+48 22 721 55 19", 1, "Pn, Śr, Pt", "16:00", 400.0, 7, "Świeże owoce i warzywa"),
    ("EuroCash Napoje i Wody", "7791906082", "napoje@eurodystr.example", "+48 61 658 10 20", 3, "Wt, Pt", "15:00", 900.0, 21, "Palety zgrzewek wód i napojów"),
    ("Kawa i Słodycze Hurtownia AROMA", "5272019442", "zamowienia@aroma-hurt.example", "+48 22 834 90 11", 3, "Pn, Cz", "14:30", 800.0, 21, "Kawy, herbaty i słodycze markowe"),
    ("Polskie Spichlerze Dystrybucja", "6340128831", "sprzedaz@spichlerze.example", "+48 32 251 64 12", 4, "Śr", "12:00", 750.0, 21, "Produkty sypkie, makarony, przetwory"),
    ("FrigoLine Mrożonki i Lody", "5831029918", "mrozonki@frigoline.example", "+48 58 302 19 45", 3, "Wt, Pt", "13:00", 650.0, 14, "Transport mroźniczy -18C"),
    ("Chemia Domowa i Drogeria NOVA", "9511834022", "biuro@nova-chemia.example", "+48 22 643 18 77", 4, "Cz", "15:00", 850.0, 30, "Detergenty, chemia i higiena"),
    ("ZooHurt Karmy i Akcesoria", "7251803394", "zamowienia@zoohurt.example", "+48 42 632 41 09", 4, "Wt", "14:00", 450.0, 14, "Karmy suche, mokre i żwirki"),
]

GROCERY_REPS = [
    (0, "Marek Kowalczyk", "Łaciate, Mlekovita, Maślanka", "+48 602 411 290", "m.kowalczyk@mlekpol-dystr.example", "Wtorek", "Promocje gazetkowe na nabiał"),
    (0, "Agnieszka Zielińska", "Piątnica, Bakoma, Hochland", "+48 604 812 103", "a.zielinska@mlekpol-dystr.example", "Czwartek", "Sery i jogurty premium"),
    (1, "Tomasz Nowakowski", "Pieczywo tradycyjne i wypieki", "+48 501 234 891", "t.nowakowski@piekarniaklos.example", "Poniedziałek", "Uzgodnienia zwrotów pieczywa"),
    (2, "Krzysztof Wójcik", "Tarczyński, Sokołów, Morliny", "+48 609 321 445", "k.wojcik@zmkresy.example", "Środa", "Kabanosy i wędliny pakowane"),
    (3, "Joanna Kamińska", "Owoce sezonowe i warzywa krajowe", "+48 512 440 718", "j.kaminska@warzywa-hurt.example", "Poniedziałek", "Cenniki poranne"),
    (4, "Paweł Lewandowski", "Żywiec Zdrój, Muszynianka, Tymbark", "+48 661 903 114", "p.lewandowski@eurodystr.example", "Wtorek", "Ekspozycje paletowe wód"),
    (4, "Damian Szymański", "Coca-Cola, Pepsi, Red Bull, Fanta", "+48 665 112 908", "d.szymanski@eurodystr.example", "Piątek", "Chłodziarki i napoje gazowane"),
    (5, "Katarzyna Dąbrowska", "Jacobs, Lavazza, Tchibo, Lipton", "+48 509 778 231", "k.dabrowska@aroma-hurt.example", "Czwartek", "Kawy ziarniste i herbaty"),
    (5, "Michał Kozłowski", "Wedel, Wawel, Milka, Lays", "+48 507 345 612", "m.kozlowski@aroma-hurt.example", "Wtorek", "Standy przykasowe"),
    (6, "Beata Jankowska", "Lubella, Pudliszki, Kotlin, Kamis", "+48 601 554 329", "b.jankowska@spichlerze.example", "Środa", "Produkty sypkie i przetwory"),
    (7, "Rafał Mazur", "Hortex, Frosta, Grycan, Aviko", "+48 698 201 540", "r.mazur@frigoline.example", "Piątek", "Zamrażarki i nowości mrożone"),
    (8, "Monika Krawczyk", "Persil, Ludwik, Nivea, Velvet", "+48 603 887 412", "m.krawczyk@nova-chemia.example", "Czwartek", "Chemia i drogeria"),
]

HOME_SUPPLIERS = [
    ("ElektroPro Narzędzia Dystrybucja", "5213004412", "b2b@elektropro.example", "+48 22 490 12 30", 3, "Pn, Cz", "14:00", 1500.0, 21, "Elektronarzędzia i osprzęt"),
    ("Toya & Warsztat Hurt", "8951686107", "hurt@warsztat-b2b.example", "+48 71 324 62 00", 3, "Wt, Pt", "15:00", 1000.0, 21, "Narzędzia ręczne i klucze"),
    ("GardenTech Polska", "5272298410", "zamowienia@gardentech.example", "+48 22 751 88 20", 3, "Pn, Śr", "13:00", 900.0, 14, "Systemy nawadniania i narzędzia ogrodowe"),
    ("AgroPodłoża i Nawozy Centrum", "7772341098", "biuro@agropodloza.example", "+48 61 813 44 10", 4, "Wt, Cz", "12:00", 1200.0, 14, "Dostawy paletowe ziemi i nawozów"),
    ("LumenLED Oświetlenie Hurt", "6762409182", "sprzedaz@lumenled.example", "+48 12 415 22 90", 2, "Pn, Śr, Pt", "15:00", 700.0, 21, "Żarówki LED, plafony, naświetlacze"),
    ("ElektroInstal Osprzęt", "6422890123", "zamowienia@elektroinstal.example", "+48 32 422 71 15", 3, "Wt, Pt", "14:00", 850.0, 21, "Przewody, osprzęt modułowy, rozdzielnice"),
    ("KolorMal Farby i Lakiery", "5842093317", "hurt@kolormal.example", "+48 58 661 30 40", 3, "Pn, Cz", "13:30", 1100.0, 21, "Farby wewnętrzne, fasadowe i akcesoria"),
    ("BudChem Materiały Budowlane", "7272601148", "logistyka@budchem.example", "+48 42 640 88 12", 4, "Śr", "11:00", 1600.0, 30, "Kleje, silikony, piany, zaprawy"),
    ("HydroSan Armatura i Instalacje", "9451982231", "b2b@hydrosan.example", "+48 12 658 14 70", 3, "Wt, Cz", "14:00", 950.0, 21, "Rury, zawory, baterie, syfony"),
    ("MetalZam Okucia i Mocowania", "5342190876", "sprzedaz@metalzam.example", "+48 22 729 41 18", 2, "Pn, Śr, Pt", "15:00", 600.0, 14, "Wkręty, kołki, zamki, zawiasy"),
    ("OrganiBox Przechowywanie", "7822310945", "zamowienia@organibox.example", "+48 61 622 39 10", 4, "Cz", "14:00", 800.0, 21, "Pojemniki, regały, skrzynki narzędziowe"),
    ("SezonDom Ogród i Rekreacja", "6312458901", "sezon@sezondom.example", "+48 32 331 50 90", 4, "Wt", "13:00", 1000.0, 21, "Grille, meble ogrodowe, sezon zima/lato"),
]

HOME_REPS = [
    (0, "Grzegorz Piotrowski", "Makita, Bosch Professional", "+48 601 234 901", "g.piotrowski@elektropro.example", "Poniedziałek", "Pokazy i akcje rabatowe"),
    (0, "Łukasz Grabowski", "DeWalt, Metabo, Ryobi, Karcher", "+48 605 712 330", "l.grabowski@elektropro.example", "Czwartek", "Osprzęt i akumulatory"),
    (1, "Piotr Pawłowski", "Yato, Neo Tools, Stanley", "+48 502 889 410", "p.pawlowski@warsztat-b2b.example", "Wtorek", "Regały narzędziowe"),
    (2, "Ewa Michalska", "Fiskars, Gardena, Cellfast", "+48 608 441 205", "e.michalska@gardentech.example", "Środa", "Wiosenne zatowarowanie ogrodu"),
    (3, "Andrzej Król", "Kronen, Substral, Florovit, Agrecol", "+48 662 119 840", "a.krol@agropodloza.example", "Wtorek", "Palety podłoży i nawozów"),
    (4, "Magdalena Wieczorek", "Philips, Osram, Kanlux, Ledvance", "+48 510 662 318", "m.wieczorek@lumenled.example", "Poniedziałek", "Ekspozytory LED"),
    (5, "Marcin Jabłoński", "Legrand, Schneider, Kontakt Simon, Wago", "+48 607 901 245", "m.jablonski@elektroinstal.example", "Piątek", "Osprzęt podtynkowy"),
    (6, "Karolina Wróbel", "Śnieżka, Dulux, Magnat, Vidaron", "+48 504 318 772", "k.wrobel@kolormal.example", "Czwartek", "Mieszalnik i wzorniki"),
    (7, "Artur Majewski", "Atlas, Ceresit, Soudal, Tytan", "+48 609 551 093", "a.majewski@budchem.example", "Środa", "Chemia budowlana"),
    (8, "Wojciech Olszewski", "Grohe, Ferro, Deante, Geberit", "+48 664 218 900", "w.olszewski@hydrosan.example", "Wtorek", "Armatura i instalacje"),
    (9, "Sebastian Stępień", "Gerda, Yale, Fischer, Klimas", "+48 508 774 123", "s.stepien@metalzam.example", "Piątek", "Zestawy zamocowań"),
    (10, "Natalia Jaworska", "Curver, Keter, Qbrick, Metalkas", "+48 602 991 314", "n.jaworska@organibox.example", "Czwartek", "Systemy modułowe"),
    (11, "Robert Malinowski", "Weber, Landmann, Intex, Bros", "+48 668 443 219", "r.malinowski@sezondom.example", "Wtorek", "Oferta grillowa i zimowa"),
    (1, "Bartosz Adamczyk", "Knipex, Wera, Dedra, Irwin", "+48 513 209 871", "b.adamczyk@warsztat-b2b.example", "Piątek", "Osprzęt wiertarski i tarcze"),
]

GROCERY_BLUEPRINTS = [
    (
        "Nabiał",
        "Mleko i przetwory",
        0,
        5.0,
        "C",
        10,
        [
            ("Mleko UHT", ["Łaciate", "Mlekovita", "Polmlek"], ["Mlekpol", "Mlekovita", "Polmlek"], ["1,5%", "2%", "3,2%", "bez laktozy"], ["500ml", "1L"], "szt", 12, 2.7, 3.99),
            ("Jogurt naturalny", ["Bakoma", "Piątnica", "Danone", "Zott"], ["Bakoma", "OSM Piątnica", "Danone", "Zott"], ["Klasyczny", "Gęsty", "Grecki", "Skyr"], ["150g", "330g", "400g"], "szt", 8, 2.1, 3.49),
            ("Masło ekstra", ["Łaciate", "Mlekovita", "President"], ["Mlekpol", "Mlekovita", "Lactalis"], ["82%", "83%", "Osełka"], ["200g", "300g"], "szt", 20, 5.4, 7.69),
            ("Ser żółty plastry", ["Hochland", "Mlekovita", "Sierpc"], ["Hochland", "Mlekovita", "OSM Sierpc"], ["Gouda", "Edamski", "Maasdamer", "Tylżycki"], ["135g", "150g", "250g"], "szt", 10, 4.9, 7.29),
            ("Serek wiejski", ["Piątnica", "Krasnystaw", "Mlekovita"], ["OSM Piątnica", "OSM Krasnystaw", "Mlekovita"], ["Naturalny", "Lekki", "Ze szczypiorkiem"], ["150g", "200g", "500g"], "szt", 8, 2.4, 3.79),
            ("Śmietana", ["Piątnica", "Łaciate", "Krasnystaw"], ["OSM Piątnica", "Mlekpol", "OSM Krasnystaw"], ["12%", "18%", "30%"], ["200g", "330g", "400g"], "szt", 12, 2.6, 4.19),
            ("Kefir i maślanka", ["Krasnystaw", "Mlekpol", "Bakoma"], ["OSM Krasnystaw", "Mlekpol", "Bakoma"], ["Naturalny", "Truskawkowy", "Stracciatella"], ["400g", "500ml", "1L"], "szt", 8, 2.5, 3.99),
            ("Twaróg", ["Piątnica", "Mlekovita", "Polmlek"], ["OSM Piątnica", "Mlekovita", "Polmlek"], ["Półtłusty", "Tłusty", "Chudy", "Sernikowy"], ["250g", "1kg"], "szt", 6, 4.5, 6.89),
        ],
    ),
    (
        "Pieczywo",
        "Wypieki",
        1,
        5.0,
        "C",
        3,
        [
            ("Chleb", ["Kłos", "Putka", "Schulstad"], ["Piekarnia Kłos", "Piekarnia Putka", "Lantmannen"], ["Żytni razowy", "Wiejski", "Wieloziarnisty", "Orkiszowy", "Słonecznikowy"], ["450g", "500g", "600g"], "szt", 6, 3.2, 5.29),
            ("Bułka", ["Kłos", "Putka"], ["Piekarnia Kłos", "Piekarnia Putka"], ["Kajzerka", "Grahamka", "Poznańska", "Z ziarnami", "Sznytka"], ["60g", "80g", "90g"], "szt", 20, 0.45, 0.89),
            ("Bagietka i ciabatta", ["Kłos", "Putka"], ["Piekarnia Kłos", "Piekarnia Putka"], ["Czosnkowa", "Francuska", "Z oliwkami", "Rustykalna"], ["180g", "250g"], "szt", 10, 2.4, 4.19),
            ("Pieczywo tostowe", ["Schulstad", "Dan Cake"], ["Lantmannen", "Dan Cake"], ["Pszenne", "Pełnoziarniste", "Maślane", "Z ziarnami"], ["500g"], "szt", 8, 4.1, 6.49),
            ("Wypieki słodkie", ["Kłos", "Dan Cake"], ["Piekarnia Kłos", "Dan Cake"], ["Drożdżówka z serem", "Croissant maślany", "Pączek z różą", "Chałka z kruszonką"], ["90g", "110g", "350g"], "szt", 12, 2.2, 3.99),
        ],
    ),
    (
        "Wędliny i mięso",
        "Wędliny i drób",
        2,
        5.0,
        "C",
        12,
        [
            ("Szynka plastry", ["Sokołów", "Krakus", "Morliny"], ["Sokołów SA", "Animex", "Animex"], ["Konserwowa", "Z kotła", "Babuni", "Gotowana", "Wędzona"], ["100g", "120g", "150g"], "szt", 10, 4.8, 7.49),
            ("Kabanosy", ["Tarczyński", "Sokołów", "Morliny"], ["Tarczyński SA", "Sokołów SA", "Animex"], ["Exclusive wieprzowe", "Drobiowe", "Chili", "Z serem"], ["95g", "105g", "120g"], "szt", 12, 5.2, 7.99),
            ("Parówki", ["Berlinki", "Sokołów", "Tarczyński"], ["Animex", "Sokołów SA", "Tarczyński SA"], ["Classic", "Z szynki", "Z serem", "100% z piersi"], ["220g", "250g", "300g"], "szt", 10, 4.6, 6.99),
            ("Kiełbasa", ["Sokołów", "Krakus", "Morliny"], ["Sokołów SA", "Animex", "Animex"], ["Śląska", "Krakowska sucha", "Podwawelska", "Myśliwska"], ["250g", "300g", "500g"], "szt", 8, 8.9, 13.49),
            ("Polędwica i salami", ["Sokołów", "Tarczyński", "Krakus"], ["Sokołów SA", "Tarczyński SA", "Animex"], ["Sopocka", "Łososiowa", "Salami klasyczne", "Boczek wędzony"], ["100g", "120g", "200g"], "szt", 10, 5.1, 7.89),
            ("Wędliny na wagę", ["Kresy", "Sokołów"], ["ZM Kresy", "Sokołów SA"], ["Szynka wiejska luz", "Kiełbasa jałowcowa luz", "Baleron wędzony luz"], ["1kg"], "kg", 1, 29.0, 44.99),
        ],
    ),
    (
        "Owoce i warzywa",
        "Świeże",
        3,
        5.0,
        "C",
        5,
        [
            ("Owoce na wagę", ["Sad Polski", "Bronisze"], ["Giełda Bronisze", "Giełda Bronisze"], ["Jabłka Ligol", "Jabłka Gala", "Banany", "Gruszki Konferencja", "Pomarańcze deserowe", "Mandarynki", "Cytryny", "Winogrona jasne"], ["1kg"], "kg", 1, 4.2, 6.99),
            ("Warzywa na wagę", ["Bronisze", "Polskie Pole"], ["Giełda Bronisze", "Giełda Bronisze"], ["Pomidory malinowe", "Ogórki szklarniowe", "Papryka czerwona", "Ziemniaki młode", "Marchew myta", "Cebula żółta", "Kapusta biała", "Buraki czerwone"], ["1kg"], "kg", 1, 3.4, 5.89),
            ("Warzywa paczkowane", ["Fit&Easy", "Bronisze"], ["Green Factory", "Giełda Bronisze"], ["Rukola myta", "Szpinak baby", "Mix sałat", "Pomidorki koktajlowe", "Pieczarki białe", "Rzodkiewka pęczek", "Brokuł sztuka", "Kalafior sztuka"], ["100g", "250g", "500g"], "szt", 8, 3.8, 5.99),
            ("Owoce jagodowe i cytrusy", ["Bronisze", "Sad Polski"], ["Giełda Bronisze", "Giełda Bronisze"], ["Borówka amerykańska", "Maliny", "Truskawki", "Awokado Hass", "Kiwi koszyk", "Imbir korzeń"], ["125g", "250g", "500g"], "szt", 6, 5.9, 9.49),
        ],
    ),
    (
        "Wody i soki",
        "Wody i soki",
        4,
        23.0,
        "A",
        180,
        [
            ("Woda mineralna", ["Żywiec Zdrój", "Muszynianka", "Cisowianka", "Nałęczowianka"], ["Żywiec Zdrój", "Muszynianka", "Nałęczów Zdrój", "Nestle Waters"], ["Niegazowana", "Lekko gazowana", "Mocno gazowana"], ["500ml", "1,5L", "6x1,5L"], "szt", 6, 1.85, 2.99),
            ("Sok 100%", ["Tymbark", "Hortex", "Fortuna", "Cappy"], ["Maspex", "Hortex", "Agros Nova", "Coca-Cola HBC"], ["Pomarańcza", "Jabłko", "Multiwitamina", "Grejpfrut", "Czarna porzeczka"], ["300ml", "1L"], "szt", 12, 3.6, 5.49),
            ("Napój owocowy i nektar", ["Tymbark", "Kubuś", "Tarczyn"], ["Maspex", "Maspex", "Maspex"], ["Jabłko-Mięta", "Jabłko-Wiśnia", "Brzoskwinia", "Marchew-Malina", "Czarny bez"], ["250ml", "300ml", "1L", "2L"], "szt", 12, 2.8, 4.49),
            ("Izotonik", ["Oshee", "4Move"], ["Oshee Polska", "FoodCare"], ["Multifruit", "Cytryna", "Grejpfrut", "Zero cukru"], ["750ml"], "szt", 6, 3.2, 4.99),
        ],
    ),
    (
        "Napoje gazowane",
        "Napoje",
        4,
        23.0,
        "A",
        180,
        [
            ("Napój gazowany", ["Coca-Cola", "Pepsi", "Fanta", "Sprite", "Mirinda", "Schweppes"], ["Coca-Cola HBC", "PepsiCo", "Coca-Cola HBC", "Coca-Cola HBC", "PepsiCo", "Suntory"], ["Original", "Zero Cukru", "Pomarańcza", "Cytryna-Limonka", "Tonic"], ["330ml", "500ml", "850ml", "1,5L"], "szt", 12, 3.1, 4.89),
            ("Oranżada", ["Helena", "Zbyszko"], ["Colian", "Zbyszko Company"], ["Czerwona", "Biała", "Żółta", "3 Cytryny", "3 Pomarańcze"], ["400ml", "1,25L", "1,75L"], "szt", 6, 2.9, 4.49),
            ("Napój energetyczny", ["Red Bull", "Monster", "Tiger", "Black Energy"], ["Red Bull", "Monster Beverage", "Maspex", "FoodCare"], ["Classic", "Sugarfree", "Mango Loco", "Ultra White"], ["250ml", "500ml"], "szt", 24, 3.8, 5.99),
            ("Herbata mrożona", ["Lipton Ice Tea", "FuzeTea"], ["PepsiCo", "Coca-Cola HBC"], ["Brzoskwinia", "Cytryna", "Zielona", "Mango-Rumianek"], ["500ml", "1,5L"], "szt", 12, 3.4, 5.29),
        ],
    ),
    (
        "Kawa i herbata",
        "Napoje gorące",
        5,
        23.0,
        "A",
        365,
        [
            ("Kawa mielona", ["Jacobs", "Tchibo", "MK Cafe", "Prima", "Woseba"], ["JDE Peets", "Tchibo", "Strauss Cafe", "JDE Peets", "Woseba"], ["Kronung", "Family", "Premium", "Finezyjna", "Mocca Fix"], ["250g", "500g"], "szt", 10, 14.5, 21.99),
            ("Kawa ziarnista", ["Lavazza", "Jacobs", "Tchibo", "Dallmayr"], ["Lavazza", "JDE Peets", "Tchibo", "Dallmayr"], ["Qualita Oro", "Crema e Aroma", "Barista Espresso", "Prodomo"], ["500g", "1kg"], "szt", 6, 36.0, 52.99),
            ("Kawa rozpuszczalna", ["Jacobs", "Nescafe", "Tchibo"], ["JDE Peets", "Nestle", "Tchibo"], ["Velvet", "Classic", "Gold", "Crema"], ["100g", "200g"], "szt", 6, 17.5, 26.49),
            ("Herbata czarna", ["Lipton", "Dilmah", "Tetley", "Saga"], ["Ekaterra", "Dilmah", "Tata Consumer", "Ekaterra"], ["Yellow Label", "Earl Grey", "Ceylon Gold", "Klasyczna"], ["25 tor.", "50 tor.", "100 tor."], "szt", 12, 7.2, 11.49),
            ("Herbata owocowa i ziołowa", ["Herbapol", "Teekanne", "Irving"], ["Herbapol Lublin", "Teekanne", "Amber Spark"], ["Malina", "Dzika róża", "Mięta", "Rumianek", "Melisa", "Zielona z cytryną"], ["20 tor."], "szt", 12, 4.3, 6.79),
        ],
    ),
    (
        "Słodycze i przekąski",
        "Słodycze i słone",
        5,
        23.0,
        "A",
        240,
        [
            ("Czekolada", ["Wedel", "Wawel", "Milka", "Lindt"], ["Lotte Wedel", "Wawel SA", "Mondelez", "Lindt"], ["Mleczna", "Gorzka 64%", "Z orzechami", "Truskawkowa", "Karmelowa"], ["90g", "100g", "220g"], "szt", 16, 3.6, 5.79),
            ("Baton i wafel", ["Prince Polo", "Grześki", "Snickers", "Twix", "Mars", "Kinder"], ["Mondelez", "Colian", "Mars Polska", "Mars Polska", "Mars Polska", "Ferrero"], ["Classic", "Orzechowy", "Kakaowy", "Mleczny", "XXL"], ["36g", "50g", "75g"], "szt", 24, 1.9, 3.19),
            ("Ciastka i herbatniki", ["Delicje", "Jeżyki", "Bahlsen", "Wedel"], ["Mondelez", "Colian", "Bahlsen", "Lotte Wedel"], ["Pomarańczowe", "Malinowe", "Classic", "Hit Kakaowe", "Ptasie Mleczko"], ["140g", "147g", "220g", "340g"], "szt", 12, 5.4, 8.29),
            ("Chipsy i chrupki", ["Lays", "Crunchips", "Cheetos", "Pringles"], ["PepsiCo", "Lorenz", "PepsiCo", "Kellanova"], ["Solone", "Papryka", "Zielona cebulka", "Fromage", "Serowe"], ["130g", "140g", "165g"], "szt", 12, 4.9, 7.69),
            ("Paluszki i orzeszki", ["Lajkonik", "Felix", "Lorenz"], ["Lorenz", "Intersnack", "Lorenz"], ["Paluszki słone", "Precelki", "Orzeszki solone", "Pistacje prażone", "Migdały"], ["140g", "150g", "200g"], "szt", 14, 4.5, 6.99),
        ],
    ),
    (
        "Produkty sypkie",
        "Spiżarnia",
        6,
        5.0,
        "C",
        365,
        [
            ("Makaron", ["Lubella", "Barilla", "Polmak"], ["Maspex", "Barilla", "Polmak"], ["Świderki", "Penne", "Spaghetti", "Kolanka", "Nitki jajeczne"], ["400g", "500g"], "szt", 12, 3.6, 5.49),
            ("Ryż i kasza", ["Sonko", "Kupiec", "Melvit"], ["Sonko", "Kupiec", "Melvit"], ["Ryż biały", "Ryż basmati", "Kasza gryczana", "Kasza jaglana", "Kasza pęczak", "Kuskus"], ["400g", "1kg"], "szt", 10, 4.1, 6.39),
            ("Mąka i cukier", ["Polski Cukier", "Diamant", "Lubella", "Szymanowska"], ["KSC", "Pfeifer Langen", "Maspex", "Polskie Młyny"], ["Mąka pszenna typ 450", "Mąka tortowa", "Mąka żytnia", "Cukier biały", "Cukier puder", "Cukier trzcinowy"], ["500g", "1kg"], "szt", 10, 2.9, 4.49),
            ("Płatki śniadaniowe", ["Sante", "Nestle", "Kupiec"], ["Sante", "Nestle", "Kupiec"], ["Płatki owsiane górskie", "Granola owocowa", "Płatki kukurydziane", "Musli chrupiące"], ["350g", "500g"], "szt", 10, 4.8, 7.49),
            ("Przyprawy i oleje", ["Kamis", "Prymat", "Kujawski"], ["McCormick", "Prymat", "Bunge"], ["Pieprz czarny", "Papryka słodka", "Oregano", "Majeranek", "Olej rzepakowy", "Oliwa extra virgin"], ["20g", "500ml", "1L"], "szt", 12, 4.2, 6.59),
        ],
    ),
    (
        "Konserwy i sosy",
        "Przetwory",
        6,
        8.0,
        "B",
        365,
        [
            ("Ketchup i sosy", ["Pudliszki", "Kotlin", "Heinz", "Roleski"], ["Kraft Heinz", "Maspex", "Kraft Heinz", "Roleski"], ["Łagodny", "Pikantny", "Czosnkowy", "BBQ", "Tysiąca wysp"], ["450g", "480g", "700g"], "szt", 8, 5.2, 7.99),
            ("Majonez i musztarda", ["Kielecki", "Winiary", "Roleski", "Kamis"], ["WSP Społem", "Nestle", "Roleski", "McCormick"], ["Majonez dekoracyjny", "Majonez klasyczny", "Musztarda sarepska", "Musztarda stołowa", "Musztarda francuska"], ["185g", "310ml", "400ml"], "szt", 8, 4.6, 7.19),
            ("Przetwory warzywne", ["Bonduelle", "Dawtona", "Krakus", "Pudliszki"], ["Bonduelle", "Dawtona", "Maspex", "Kraft Heinz"], ["Kukurydza złocista", "Groszek konserwowy", "Fasola czerwona", "Ogórki konserwowe", "Passata pomidorowa", "Koncentrat pomidorowy"], ["200g", "400g", "700g"], "szt", 12, 3.8, 5.99),
            ("Dżemy i miody", ["Łowicz", "Stovit", "Bartnik"], ["Maspex", "Stovit", "Sądecki Bartnik"], ["Dżem truskawkowy", "Dżem wiśniowy", "Powidła śliwkowe", "Miód wielokwiatowy", "Miód lipowy"], ["280g", "400g"], "szt", 8, 5.5, 8.69),
            ("Konserwy rybne i mięsne", ["Graal", "Lisner", "Krakus"], ["Graal", "Lisner", "Animex"], ["Tuńczyk w sosie własnym", "Makrela w pomidorach", "Paprykarz szczeciński", "Gulasz angielski", "Śledzie w oleju"], ["170g", "300g"], "szt", 12, 5.9, 9.29),
        ],
    ),
    (
        "Mrożonki",
        "Mrożone",
        7,
        5.0,
        "C",
        240,
        [
            ("Warzywa mrożone", ["Hortex", "Frosta"], ["Hortex", "Frosta"], ["Warzywa na patelnię", "Zupa jarzynowa", "Szpinak rozdrobniony", "Brokuły różyczki", "Truskawki mrożone"], ["450g", "750g"], "szt", 10, 5.2, 7.99),
            ("Frytki i dania", ["Aviko", "Frosta", "Virtu", "Iglotex"], ["Aviko", "Frosta", "Virtu", "Iglotex"], ["Frytki karbowane", "Frytki proste", "Paluszki rybne", "Pierogi ruskie", "Pierogi z mięsem", "Pizza Quattro Formaggi"], ["300g", "450g", "750g"], "szt", 8, 7.4, 11.49),
            ("Lody", ["Grycan", "Algida", "Koral", "Magnum"], ["Grycan", "Unilever", "PPL Koral", "Unilever"], ["Śmietankowe", "Czekoladowe", "Truskawkowe", "Słony karmel", "Classic patyk"], ["110ml", "500ml", "900ml"], "szt", 6, 8.5, 13.49),
        ],
    ),
    (
        "Chemia domowa",
        "Środki czystości",
        8,
        23.0,
        "A",
        730,
        [
            ("Pranie", ["Persil", "Ariel", "Vizir", "Lenor", "Silan"], ["Henkel", "P&G", "P&G", "P&G", "Henkel"], ["Żel do koloru", "Kapsułki 3w1", "Proszek Universal", "Płyn do płukania Spring", "Odplamiacz"], ["1,2L", "1,8L", "22 szt.", "30 szt."], "szt", 6, 18.5, 28.99),
            ("Zmywanie", ["Ludwik", "Fairy", "Finish", "Somat"], ["Grupa Inco", "P&G", "Reckitt", "Henkel"], ["Płyn do naczyń Cytryna", "Płyn do naczyń Mięta", "Tabletki do zmywarki All-in-1", "Sól do zmywarki"], ["450ml", "900ml", "40 szt."], "szt", 10, 7.8, 12.49),
            ("Sprzątanie", ["Domestos", "Cif", "Ajax", "Sidolux", "Bref"], ["Unilever", "Unilever", "Colgate", "Lakma", "Henkel"], ["Żel do WC Pine", "Mleczko czyszczące", "Płyn do podłóg", "Płyn do szyb", "Kostka do WC Power"], ["500ml", "750ml", "1L"], "szt", 10, 7.9, 12.29),
            ("Akcesoria kuchenne", ["Jan Niezbędny", "Paclan", "Regina"], ["Sarantis", "CeDo", "Sofidel"], ["Worki na śmieci 60L", "Folia aluminiowa", "Papier do pieczenia", "Ręcznik papierowy", "Zmywaki kuchenne"], ["2 rol.", "20 szt.", "30m"], "szt", 12, 5.4, 8.69),
        ],
    ),
    (
        "Kosmetyki i higiena",
        "Higiena osobista",
        8,
        23.0,
        "A",
        730,
        [
            ("Mycie i pielęgnacja", ["Nivea", "Dove", "Fa", "Ziaja", "Palmolive"], ["Beiersdorf", "Unilever", "Henkel", "Ziaja", "Colgate"], ["Żel pod prysznic", "Mydło w płynie", "Krem nawilżający", "Dezodorant spray", "Antyperspirant roll-on"], ["150ml", "250ml", "500ml"], "szt", 8, 8.9, 13.99),
            ("Włosy i jama ustna", ["Head&Shoulders", "Pantene", "Colgate", "Elmex", "Sensodyne"], ["P&G", "P&G", "Colgate", "Colgate", "Haleon"], ["Szampon przeciwłupieżowy", "Szampon regenerujący", "Pasta do zębów", "Szczoteczka medium", "Płyn do płukania ust"], ["75ml", "250ml", "400ml"], "szt", 12, 9.4, 14.99),
            ("Artykuły papierowe", ["Velvet", "Regina", "Mola", "Foxy"], ["Velvet Care", "Sofidel", "Metsa Tissue", "ICT"], ["Papier toaletowy 3-warstwowy", "Chusteczki higieniczne", "Chusteczki nawilżane", "Płatki kosmetyczne"], ["8 rol.", "10 op.", "100 szt."], "szt", 10, 7.8, 12.49),
        ],
    ),
    (
        "Dla zwierząt",
        "Karmy i akcesoria",
        9,
        8.0,
        "B",
        365,
        [
            ("Karma dla kota", ["Whiskas", "Felix", "Sheba", "Purina"], ["Mars Petcare", "Purina", "Mars Petcare", "Purina"], ["Saszetka drób", "Saszetka wołowina", "Saszetka łosoś", "Karma sucha kurczak", "Karma sucha sterylizowane"], ["85g", "340g", "800g", "1,4kg"], "szt", 12, 3.2, 5.19),
            ("Karma dla psa", ["Pedigree", "Dolina Noteci", "Brit", "Chappi"], ["Mars Petcare", "Dolina Noteci", "Vafo", "Mars Petcare"], ["Puszka wołowina", "Puszka drób", "Karma sucha Adult", "Przysmak Dentastix"], ["400g", "800g", "3kg"], "szt", 6, 7.5, 11.99),
            ("Żwirki", ["Benek", "Bazyl"], ["Certech", "Celta"], ["Żwirek bentonitowy naturalny", "Żwirek lawendowy", "Żwirek silikonowy"], ["3,8L", "5L", "10L"], "szt", 4, 13.5, 21.49),
        ],
    ),
]

HOME_BLUEPRINTS = [
    (
        "Elektronarzędzia",
        "Narzędzia zasilane",
        0,
        23.0,
        "A",
        [
            ("Wiertarko-wkrętarka", ["Makita", "Bosch", "DeWalt", "Metabo", "Ryobi"], ["Makita", "Bosch", "Stanley B&D", "Metabo", "TTI"], ["18V bezszczotkowa", "18V z udarem", "12V kompakt", "Zestaw 2x2Ah", "Zestaw 2x4Ah", "Body Solo"], ["18V", "12V"], "szt", 1, 290.0, 449.0),
            ("Szlifierka kątowa", ["Makita", "Bosch", "DeWalt", "Metabo", "Graphite"], ["Makita", "Bosch", "Stanley B&D", "Metabo", "Grupa Topex"], ["125mm 720W", "125mm 1100W", "125mm 18V", "230mm 2200W", "Z regulacją obrotów"], ["125mm", "230mm"], "szt", 1, 210.0, 329.0),
            ("Młotowiertarka i wyrzynarka", ["Makita", "Bosch", "DeWalt", "Einhell"], ["Makita", "Bosch", "Stanley B&D", "Einhell"], ["SDS-Plus 800W", "SDS-Plus 18V", "Wyrzynarka 650W", "Pilarka tarczowa 190mm", "Opalarka 2000W", "Laser krzyżowy zielony"], ["230V", "18V"], "szt", 1, 260.0, 399.0),
            ("Akumulatory i myjki", ["Makita", "Bosch", "Karcher", "Ryobi"], ["Makita", "Bosch", "Karcher", "TTI"], ["Akumulator Li-Ion 2Ah", "Akumulator Li-Ion 5Ah", "Ładowarka szybka", "Myjka ciśnieniowa K3", "Myjka ciśnieniowa K5", "Odkurzacz warsztatowy WD3"], ["1szt"], "szt", 2, 185.0, 289.0),
        ],
    ),
    (
        "Narzędzia ręczne",
        "Warsztat",
        1,
        23.0,
        "A",
        [
            ("Zestaw kluczy", ["Yato", "Neo Tools", "Stanley", "Wera", "Hogert"], ["Toya", "Grupa Topex", "Stanley B&D", "Wera", "Hogert"], ["Płasko-oczkowe 12 szt.", "Nasadowe 1/2 cala", "Imbusowe z kulką", "Torx długie", "Klucz nastawny 250mm", "Grzechotka 72T"], ["kpl", "1szt"], "kpl", 4, 48.0, 79.0),
            ("Wkrętaki i szczypce", ["Yato", "Knipex", "Stanley", "Wera", "Neo Tools"], ["Toya", "Knipex", "Stanley B&D", "Wera", "Grupa Topex"], ["Kombinerki 180mm", "Szczypce tnące boczne", "Szczypce nastawne Cobra", "Wkrętak PH2x100", "Wkrętaki izolowane VDE 6 szt.", "Zestaw bitów 32 szt."], ["180mm", "1szt", "kpl"], "szt", 6, 24.0, 39.99),
            ("Pomiar i cięcie", ["Stanley", "Yato", "Dedra", "Irwin", "Proline"], ["Stanley B&D", "Toya", "Dedra", "Irwin", "Profix"], ["Miara zwijana 5m", "Miara zwijana 8m", "Poziomica aluminiowa 100cm", "Nóż tapicerski 18mm", "Piła płatnica 450mm", "Młotek ślusarski 500g", "Tarcza tnąca do metalu 125mm", "Tarcza diamentowa 125mm"], ["5m", "100cm", "125mm", "1szt"], "szt", 10, 18.0, 29.99),
        ],
    ),
    (
        "Ogród i nawadnianie",
        "Ogród",
        2,
        23.0,
        "A",
        [
            ("Narzędzia ogrodowe", ["Fiskars", "Gardena", "Cellfast", "Verto"], ["Fiskars", "Husqvarna", "Cellfast", "Grupa Topex"], ["Sekator nożycowy", "Sekator kowadełkowy", "Szpadel prosty", "Szpadel ostry", "Grabie do liści", "Siekiera rozłupująca", "Nożyce do żywopłotu", "Motyka sercowa"], ["S", "M", "L"], "szt", 4, 52.0, 84.99),
            ("Nawadnianie", ["Gardena", "Cellfast", "Bradas", "Fiskars"], ["Husqvarna", "Cellfast", "Bradas", "Fiskars"], ["Wąż ogrodowy 1/2 25m", "Wąż ogrodowy 3/4 30m", "Pistolet zraszający", "Zraszacz wahadłowy", "Szybkozłączka ze stopem", "Wózek na wąż", "Rozdzielacz dwudrożny"], ["1/2 cala", "3/4 cala", "25m", "30m"], "szt", 6, 28.0, 46.99),
            ("Opryskiwacze i donice", ["Kwazar", "Marolex", "Prosperplast", "Cellfast"], ["Kwazar", "Marolex", "Prosperplast", "Cellfast"], ["Opryskiwacz ciśnieniowy 5L", "Opryskiwacz ręczny 1,5L", "Konewka 10L", "Donica tarasowa antracyt", "Skrzynka balkonowa 60cm", "Agrowłóknina czarna 1,6x10m"], ["1,5L", "5L", "10L", "60cm"], "szt", 6, 22.0, 36.99),
        ],
    ),
    (
        "Podłoża i nawozy",
        "Uprawa roślin",
        3,
        8.0,
        "B",
        [
            ("Podłoża i kora", ["Kronen", "Substral", "Athena", "Compo"], ["Lasland", "Evergreen Garden", "Athena", "Compo"], ["Ziemia uniwersalna", "Ziemia do warzyw", "Podłoże do iglaków", "Torf kwaśny", "Kora sosnowa gruba", "Keramzyt ogrodniczy"], ["20L", "50L", "80L"], "szt", 10, 11.5, 19.49),
            ("Nawozy", ["Substral", "Florovit", "Agrecol", "Biopon", "Target"], ["Evergreen Garden", "Inco", "Agrecol", "Bros", "Target"], ["Nawóz do trawników 100 dni", "Nawóz do iglaków przeciw brązowieniu", "Nawóz do pelargonii płynny", "Nawóz uniwersalny granulowany", "Biohumus naturalny", "Nawóz do borówek"], ["1L", "1kg", "3kg", "5kg"], "szt", 8, 16.0, 26.99),
            ("Trawy i ochrona", ["Barenbrug", "Substral", "Target", "Legutko"], ["Barenbrug", "Evergreen Garden", "Target", "W.Legutko"], ["Trawa uniwersalna", "Trawa sportowa", "Trawa renowacyjna", "Preparat na mszyce", "Preparat na ślimaki", "Wapno ogrodnicze granulowane"], ["500g", "1kg", "5kg"], "szt", 8, 19.0, 31.99),
        ],
    ),
    (
        "Oświetlenie LED",
        "Źródła światła i oprawy",
        4,
        23.0,
        "A",
        [
            ("Żarówki LED", ["Philips", "Osram", "Ledvance", "Kanlux", "Spectrum"], ["Signify", "Ledvance", "Ledvance", "Kanlux", "Wojnarowscy"], ["E27 9W 2700K ciepła", "E27 13W 4000K neutralna", "E14 5,5W świeczka", "GU10 5W 3000K", "GU10 7W 4000K", "Filament E27 7W"], ["1szt", "3-pak", "6-pak"], "szt", 12, 8.5, 14.99),
            ("Oprawy i naświetlacze", ["Philips", "Ledvance", "Kanlux", "Bemko", "V-TAC"], ["Signify", "Ledvance", "Kanlux", "Bemko", "V-TAC"], ["Plafon LED 18W 4000K", "Plafon LED z czujnikiem ruchu", "Naświetlacz LED 30W IP65", "Naświetlacz LED 50W z czujnikiem", "Oprawa hermetyczna 120cm", "Taśma LED 5m 12V", "Lampa solarna wbijana"], ["18W", "30W", "50W", "5m"], "szt", 6, 32.0, 54.99),
        ],
    ),
    (
        "Elektryka",
        "Instalacje i osprzęt",
        5,
        23.0,
        "A",
        [
            ("Osprzęt podtynkowy", ["Legrand", "Schneider", "Kontakt Simon", "Ospel"], ["Legrand", "Schneider Electric", "Kontakt-Simon", "Ospel"], ["Gniazdo pojedyncze z uziemieniem białe", "Gniazdo podwójne z uziemieniem", "Łącznik pojedynczy", "Łącznik schodowy", "Ramka podwójna", "Puszka podtynkowa fi60"], ["białe", "antracyt", "czarne"], "szt", 10, 11.0, 18.99),
            ("Przewody i przedłużacze", ["NKT", "Telefonika", "Emos", "Legrand"], ["NKT", "TF Kable", "Emos", "Legrand"], ["Przewód YDYp 3x1,5", "Przewód YDYp 3x2,5", "Przedłużacz bębnowy 25m", "Listwa zasilająca 5 gniazd 3m", "Szybkozłączka Wago 3-torowa", "Wyłącznik nadprądowy B16", "Taśma izolacyjna PVC czarna"], ["10m", "25m", "50 szt.", "1szt"], "szt", 10, 19.0, 32.49),
            ("Baterie i akcesoria", ["Duracell", "Energizer", "Varta", "Emos"], ["Duracell", "Energizer", "Varta", "Emos"], ["Baterie alkaliczne AA", "Baterie alkaliczne AAA", "Bateria 9V", "Bateria litowa CR2032", "Opaski zaciskowe 200mm 100 szt.", "Programator czasowy mechaniczny"], ["4szt", "8szt", "12szt", "100szt"], "op", 12, 10.5, 17.99),
        ],
    ),
    (
        "Farby i lakiery",
        "Malowanie",
        6,
        23.0,
        "A",
        [
            ("Farby do wnętrz", ["Śnieżka", "Dulux", "Magnat", "Dekoral", "Beckers"], ["FFiL Śnieżka", "AkzoNobel", "FFiL Śnieżka", "PPG Deco", "Tikkurila"], ["Biała lateksowa mat", "Ceramiczna biała", "Ceramiczna szara", "Kuchnia i Łazienka biała", "Gruntująca podkładowa", "Fasadowa biała"], ["2,5L", "5L", "10L"], "szt", 4, 48.0, 76.99),
            ("Impregnaty i emalie", ["Vidaron", "Sadolin", "Hammerite", "Śnieżka", "Bondex"], ["FFiL Śnieżka", "AkzoNobel", "AkzoNobel", "FFiL Śnieżka", "PPG Deco"], ["Impregnat ochronny dąb", "Lakierobejca orzech", "Olej do tarasów tek", "Emalia na rdzę czarna mat", "Emalia akrylowa biała"], ["0,7L", "2,5L", "4,5L"], "szt", 4, 42.0, 68.99),
            ("Akcesoria malarskie", ["Blue Dolphin", "Hardy", "Anza"], ["XL-Tape", "Kaem", "Anza"], ["Wałek z mikrofibry 18cm", "Pędzel płaski 50mm", "Taśma malarska niebieska 38mm", "Folia malarska gruba 4x5m", "Kuweta malarska duża", "Kij teleskopowy 2m"], ["18cm", "50mm", "50m", "1szt"], "szt", 12, 9.5, 16.49),
        ],
    ),
    (
        "Chemia budowlana",
        "Zaprawy i uszczelniacze",
        7,
        23.0,
        "A",
        [
            ("Kleje i zaprawy", ["Atlas", "Ceresit", "Mapei", "Knauf", "Cekol"], ["Atlas", "Henkel", "Mapei", "Knauf", "Cedat"], ["Klej do płytek elastyczny C2TE", "Gładź szpachlowa gotowa", "Fuga elastyczna szara", "Wylewka samopoziomująca", "Grunt głęboko penetrujący", "Folia w płynie hydroizolacja"], ["2kg", "5kg", "15kg", "25kg"], "szt", 4, 24.0, 38.99),
            ("Silikony i piany", ["Soudal", "Tytan", "Ceresit", "Den Braven", "Pattex"], ["Soudal", "Selena", "Henkel", "Bostik", "Henkel"], ["Silikon sanitarny biały", "Silikon sanitarny bezbarwny", "Akryl malarski biały", "Piana montażowa pistoletowa", "Piana montażowa wężykowa", "Klej montażowy Mamut", "Kotwa chemiczna poliestrowa"], ["280ml", "300ml", "750ml"], "szt", 12, 16.5, 27.49),
        ],
    ),
    (
        "Hydraulika",
        "Instalacje wod-kan",
        8,
        23.0,
        "A",
        [
            ("Armatura", ["Grohe", "Ferro", "Deante", "KFA"], ["Grohe", "Ferro", "Deante", "Armatura Kraków"], ["Bateria umywalkowa stojąca", "Bateria kuchenna z wyciąganą wylewką", "Bateria prysznicowa ścienna", "Zestaw natryskowy z drążkiem", "Słuchawka prysznicowa 3-funkcyjna", "Wąż prysznicowy 150cm"], ["chrom", "czarny mat"], "szt", 2, 74.0, 124.0),
            ("Złączki i syfony", ["Valvex", "Alcaplast", "Geberit", "Diamond", "Ferro"], ["Valvex", "Alca", "Geberit", "Diamond", "Ferro"], ["Zawór kulowy 1/2 cala", "Zawór kątowy grzybkowy", "Wężyk przyłączeniowy 40cm", "Syfon umywalkowy butelkowy", "Syfon zlewozmywakowy", "Rura PVC fi50 1m", "Kolano PVC fi50 90st", "Taśma teflonowa PTFE"], ["1/2 cala", "3/4 cala", "fi50", "1szt"], "szt", 10, 12.0, 21.49),
        ],
    ),
    (
        "Okucia i zamki",
        "Mocowania i zabezpieczenia",
        9,
        23.0,
        "A",
        [
            ("Zamki i kłódki", ["Gerda", "Yale", "Abus", "Lob"], ["Gerda", "Assa Abloy", "Abus", "Assa Abloy"], ["Wkładka patentowa 30/30 nikiel", "Wkładka patentowa 30/40 mosiądz", "Kłódka żeliwna 50mm", "Kłódka trzpieniowa hartowana", "Zamek wpuszczany 72/50", "Klamka drzwiowa rozeta czarna"], ["30/30", "30/40", "50mm", "kpl"], "szt", 6, 34.0, 56.99),
            ("Wkręty i kołki", ["Klimas", "Fischer", "Rawlplug", "Domax"], ["Klimas Wkręt-Met", "Fischer", "Rawlplug", "Domax"], ["Wkręty do drewna 4x40", "Wkręty do drewna 5x70", "Wkręty do GK 3,5x35", "Kołki rozporowe DuoPower 8x40", "Kołki szybkiego montażu 6x60", "Kątownik ciesielski 90x90", "Zawias pasowy czarny 200mm"], ["50szt", "100szt", "200szt", "1szt"], "op", 10, 12.5, 21.99),
        ],
    ),
    (
        "Przechowywanie",
        "Organizacja przestrzeni",
        10,
        23.0,
        "A",
        [
            ("Pojemniki i organizery", ["Curver", "Keter", "Qbrick", "Patrol", "Rotho"], ["Keter", "Keter", "Patrol Group", "Patrol Group", "Rotho"], ["Pojemnik z pokrywą 30L", "Pojemnik z pokrywą 60L", "Skrzynka narzędziowa System Pro", "Organizer z przegrodami 40cm", "Kosz na śmieci 25L", "Kosz na pranie 50L", "Kuweta warsztatowa stackowana"], ["25L", "30L", "50L", "60L"], "szt", 4, 29.0, 49.99),
            ("Regały i haki", ["Metalkas", "Curver", "Qbrick"], ["Metalkas", "Keter", "Patrol Group"], ["Regał magazynowy 180x90x40 5 półek", "Regał plastikowy 4 półki", "Wiadro budowlane 20L", "Hak garażowy podwójny", "Skrzynia ogrodowa 270L"], ["180cm", "20L", "270L", "1szt"], "szt", 2, 58.0, 96.99),
        ],
    ),
    (
        "Sezonowe",
        "Dom i rekreacja",
        11,
        23.0,
        "A",
        [
            ("Grill i lato", ["Weber", "Landmann", "Intex", "Bros"], ["Weber", "Landmann", "Intex", "Bros"], ["Grill węglowy kulisty 47cm", "Brykiet drzewny 2,5kg", "Węgiel drzewny 2,5kg", "Podpałka ekologiczna 40 kostek", "Szczotka do rusztu", "Świeca citronella na komary", "Preparat na komary spray", "Basen rozporowy 305cm"], ["2,5kg", "47cm", "100ml", "1szt"], "szt", 4, 24.0, 41.99),
            ("Zima i ogrzewanie", ["Fiskars", "Cellfast", "Bros", "Emos"], ["Fiskars", "Cellfast", "Bros", "Emos"], ["Łopata do śniegu aluminiowa", "Sól drogowa 25kg", "Skrobaczka ze szczotką", "Termowentylator farelka 2000W", "Grzejnik olejowy 1500W", "Znicz szklany z wkładem"], ["25kg", "2000W", "1szt"], "szt", 4, 28.0, 46.99),
        ],
    ),
]


def _build_products_from_blueprints(
    blueprints: list,
    sku_prefix: str,
    ean_base: int,
    target_count: int,
    uncategorized_count: int,
    low_count: int,
    out_count: int,
    rng: random.Random,
    is_grocery: bool,
) -> list[dict]:
    by_cat: dict[str, list[dict]] = {}
    seq = 1
    for cat, sub, sup_idx, vat, ptu, *rest in blueprints:
        if is_grocery:
            shelf_life, groups = rest[0], rest[1]
        else:
            shelf_life, groups = None, rest[0]
        cat_bucket = by_cat.setdefault(cat, [])
        for base_name, brands, manufs, variants, sizes, unit, pack, min_buy, max_sell in groups:
            for bi, brand in enumerate(brands):
                manuf = manufs[bi % len(manufs)]
                for var in variants:
                    for sz in sizes:
                        name = f"{base_name} {var} {brand} {sz}".replace("  ", " ").strip()
                        sku = f"{sku_prefix}-{seq:04d}"
                        ean = _ean13(f"{ean_base + seq:012d}")
                        plu = f"{1000 + seq}" if is_grocery else f"{5000 + seq}"
                        buy = round(min_buy * rng.uniform(0.82, 1.35), 2)
                        margin = rng.uniform(1.24, 1.52) if is_grocery else rng.uniform(1.32, 1.65)
                        sell = round(buy * margin, 2)
                        if sell <= buy:
                            sell = round(buy * 1.25, 2)
                        min_stock = float(rng.choice([8, 10, 12, 15, 20, 24]) if is_grocery else rng.choice([2, 3, 4, 6, 8, 10]))
                        if unit == "kg":
                            min_stock = float(rng.choice([6, 8, 10, 12]))
                        stock_qty = round(min_stock * rng.uniform(1.3, 3.8), 0)
                        cat_bucket.append(
                            {
                                "sku": sku,
                                "ean": ean,
                                "plu": plu,
                                "name": name,
                                "brand": brand,
                                "manufacturer": manuf,
                                "variant_size": sz,
                                "pack_size": pack,
                                "category": cat,
                                "subcategory": sub,
                                "unit": unit,
                                "purchase_price": buy,
                                "sell_price": sell,
                                "vat_rate": vat,
                                "ptu_letter": ptu,
                                "stock_qty": stock_qty,
                                "min_stock": min_stock,
                                "shelf_life_days": shelf_life,
                                "supplier_idx": sup_idx,
                            }
                        )
                        seq += 1

    all_cats = list(by_cat.keys())
    items: list[dict] = []
    cursors = {c: 0 for c in all_cats}
    for c in all_cats:
        rng.shuffle(by_cat[c])
    while len(items) < target_count:
        progressed = False
        for c in all_cats:
            if len(items) >= target_count:
                break
            bucket = by_cat[c]
            pos = cursors[c]
            if pos < len(bucket):
                items.append(bucket[pos])
                cursors[c] = pos + 1
                progressed = True
        if not progressed:
            break

    items.sort(key=lambda x: (x["supplier_idx"], x["category"], x["name"]))
    for idx, it in enumerate(items, start=1):
        it["sku"] = f"{sku_prefix}-{idx:04d}"
        it["ean"] = _ean13(f"{ean_base + idx:012d}")
        it["plu"] = f"{1000 + idx}" if is_grocery else f"{5000 + idx}"

    indices = list(range(len(items)))
    rng.shuffle(indices)

    for i in indices[:out_count]:
        items[i]["stock_qty"] = 0.0
    for i in indices[out_count : out_count + low_count]:
        ms = items[i]["min_stock"]
        items[i]["stock_qty"] = float(max(1, int(round(ms * rng.uniform(0.15, 0.78)))))
    for i in indices[out_count + low_count : out_count + low_count + uncategorized_count]:
        items[i]["category"] = "Bez kategorii"
        items[i]["subcategory"] = ""

    return items


def _ksef_number(nip: str, issue: date, seq: int) -> str:
    return f"{nip}-{issue.strftime('%Y%m%d')}-A{seq:04d}F9C2-01"


def _seed_shop(
    conn: sqlite3.Connection,
    code: str,
    name: str,
    kind: str,
    description: str,
    suppliers_spec: list,
    reps_spec: list,
    registers_spec: list,
    products_spec: list[dict],
    sales_count: int,
    open_supplier_orders: int,
    open_customer_orders: int,
    invoices_plan: tuple[int, int, int],
    rng: random.Random,
) -> int:
    stamp = db.now_iso()
    today = db.today()

    row = conn.execute("SELECT id FROM shops WHERE code = ?", (code,)).fetchone()
    if row:
        shop_id = row["id"]
        db.clear_shop_data(conn, shop_id)
        conn.execute("UPDATE shops SET name = ?, kind = ?, description = ? WHERE id = ?", (name, kind, description, shop_id))
    else:
        shop_id = db.create_shop(conn, code, name, kind, description)

    sup_ids: list[int] = []
    for s in suppliers_spec:
        cur = conn.execute(
            "INSERT INTO suppliers (shop_id, name, nip, email, phone, lead_time_days, delivery_days, cutoff_hour, min_order_pln, payment_terms_days, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (shop_id, *s),
        )
        sup_ids.append(cur.lastrowid)

    rep_ids_by_sup: dict[int, list[int]] = {}
    for sup_idx, full_name, scope, phone, email, visit_day, notes in reps_spec:
        sid = sup_ids[sup_idx]
        cur = conn.execute(
            "INSERT INTO sales_reps (shop_id, supplier_id, full_name, brand_scope, phone, email, visit_day, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (shop_id, sid, full_name, scope, phone, email, visit_day, notes),
        )
        rep_ids_by_sup.setdefault(sid, []).append(cur.lastrowid)

    reg_ids: list[int] = []
    for rcode, rname, rmodel, rproto in registers_spec:
        cur = conn.execute(
            "INSERT INTO pos_registers (shop_id, code, name, model, protocol, last_sync_at, status) "
            "VALUES (?, ?, ?, ?, ?, ?, 'online')",
            (shop_id, rcode, rname, rmodel, rproto, stamp),
        )
        reg_ids.append(cur.lastrowid)

    prod_tuples = []
    for it in products_spec:
        sid = sup_ids[it["supplier_idx"]]
        reps = rep_ids_by_sup.get(sid, [])
        rid = reps[0] if reps else None
        prod_tuples.append(
            (
                shop_id,
                it["sku"],
                it["ean"],
                it["plu"],
                it["name"],
                it["brand"],
                it["manufacturer"],
                it["variant_size"],
                it["pack_size"],
                it["category"],
                it["subcategory"],
                it["unit"],
                it["purchase_price"],
                it["sell_price"],
                it["vat_rate"],
                it["ptu_letter"],
                it["stock_qty"],
                it["min_stock"],
                it["shelf_life_days"],
                sid,
                rid,
                1,
                stamp,
                stamp,
            )
        )

    conn.executemany(
        "INSERT INTO products ("
        "shop_id, sku, ean, plu, name, brand, manufacturer, variant_size, pack_size, "
        "category, subcategory, unit, purchase_price, sell_price, vat_rate, ptu_letter, "
        "stock_qty, min_stock, shelf_life_days, supplier_id, sales_rep_id, active, created_at, updated_at"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        prod_tuples,
    )
    db.sync_shop_categories(conn, shop_id)

    prod_rows = conn.execute(
        "SELECT id, sku, ean, name, unit, purchase_price, sell_price, vat_rate, stock_qty, min_stock, supplier_id, sales_rep_id "
        "FROM products WHERE shop_id = ? ORDER BY id",
        (shop_id,),
    ).fetchall()

    sup_lead_by_id = {sup_ids[idx]: int(suppliers_spec[idx][4]) for idx in range(len(sup_ids))}
    ps_tuples = []
    for p in prod_rows:
        primary_sid = p["supplier_id"]
        if primary_sid is None:
            continue
        ps_tuples.append(
            (
                p["id"],
                primary_sid,
                p["sales_rep_id"],
                float(p["purchase_price"]),
                sup_lead_by_id.get(primary_sid, 3),
                1,
            )
        )
        if len(sup_ids) >= 2 and rng.random() < 0.36:
            alt_pool = [sid for sid in sup_ids if sid != primary_sid]
            alt_count = 1 if rng.random() < 0.65 else min(2, len(alt_pool))
            for alt_sid in rng.sample(alt_pool, k=alt_count):
                alt_reps = rep_ids_by_sup.get(alt_sid, [])
                alt_rep_id = alt_reps[0] if alt_reps else None
                alt_price = round(max(0.1, float(p["purchase_price"]) * rng.uniform(0.95, 1.09)), 2)
                alt_lead = max(1, sup_lead_by_id.get(alt_sid, 3) + rng.choice([-1, 0, 1]))
                ps_tuples.append((p["id"], alt_sid, alt_rep_id, alt_price, alt_lead, 0))
    conn.executemany(
        "INSERT OR IGNORE INTO product_suppliers (product_id, supplier_id, sales_rep_id, purchase_price, lead_time_days, is_primary) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ps_tuples,
    )

    cashiers = ["Anna Kowalska", "Piotr Zieliński", "Katarzyna Nowak", "Marek Wiśniewski"]
    payments = ["card", "card", "card", "cash", "blik", "blik"]

    day_weights = []
    for d_off in range(29, -1, -1):
        day = today - timedelta(days=d_off)
        w = 1.45 if day.weekday() in (4, 5) else (0.65 if day.weekday() == 6 else 1.0)
        day_weights.append((day, w))
    total_w = sum(w for _, w in day_weights)

    hot_indices = list(range(len(prod_rows)))
    prod_weights = [4.0 if prod_rows[i]["stock_qty"] <= prod_rows[i]["min_stock"] else (2.2 if i % 4 == 0 else 1.0) for i in hot_indices]

    sale_rows_to_insert = []
    sale_item_groups: list[list[tuple[int, float, float]]] = []
    seq_by_month: dict[str, int] = {}

    for day, w in day_weights:
        n_day = max(8, int(round(sales_count * (w / total_w))))
        ym = f"{day.year:04d}/{day.month:02d}"
        for _ in range(n_day):
            seq_by_month[ym] = seq_by_month.get(ym, 0) + 1
            rec_no = f"PAR/{ym}/{seq_by_month[ym]:04d}"
            hour = rng.randint(7, 20) if day != today else rng.randint(7, max(8, min(19, datetime.now().hour)))
            minute = rng.randint(0, 59)
            second = rng.randint(0, 59)
            sold_at = f"{day.isoformat()}T{hour:02d}:{minute:02d}:{second:02d}"
            reg_id = reg_ids[0] if rng.random() < 0.62 else reg_ids[-1]
            cashier = rng.choice(cashiers)
            pay = rng.choice(payments)
            sale_rows_to_insert.append((shop_id, rec_no, f"FISC-{rec_no.replace('/', '')}", reg_id, cashier, "pos_import", sold_at, pay))

            n_lines = rng.randint(2, 4)
            chosen = rng.choices(hot_indices, weights=prod_weights, k=n_lines)
            seen_p: set[int] = set()
            lines = []
            for ci in chosen:
                p = prod_rows[ci]
                if p["id"] in seen_p:
                    continue
                seen_p.add(p["id"])
                qty = round(rng.uniform(0.4, 2.2), 2) if p["unit"] == "kg" else float(rng.choices([1, 2, 3, 4], weights=[55, 28, 12, 5])[0])
                lines.append((p["id"], qty, float(p["sell_price"])))
            sale_item_groups.append(lines)

    start_sale_id = (conn.execute("SELECT COALESCE(MAX(id), 0) FROM sales").fetchone()[0]) + 1
    sales_with_id = [(start_sale_id + idx, *row) for idx, row in enumerate(sale_rows_to_insert)]
    conn.executemany(
        "INSERT INTO sales (id, shop_id, receipt_no, fiscal_number, register_id, cashier_name, source, sold_at, payment_method) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        sales_with_id,
    )
    all_sale_items = []
    for idx, lines in enumerate(sale_item_groups):
        sid = start_sale_id + idx
        for pid, qty, price in lines:
            all_sale_items.append((sid, pid, qty, price))
    conn.executemany(
        "INSERT INTO sale_items (sale_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
        all_sale_items,
    )

    prods_by_sup: dict[int, list[sqlite3.Row]] = {}
    for p in prod_rows:
        prods_by_sup.setdefault(p["supplier_id"], []).append(p)

    receipt_ids: list[int] = []
    for i in range(8):
        sid = sup_ids[i % len(sup_ids)]
        rec_date = today - timedelta(days=24 - i * 3)
        doc_no = f"PZ/{rec_date.year:04d}/{rec_date.month:02d}/{i + 1:03d}"
        cur = conn.execute(
            "INSERT INTO receipts (shop_id, doc_number, supplier_id, received_at, notes) VALUES (?, ?, ?, ?, ?)",
            (shop_id, doc_no, sid, f"{rec_date.isoformat()}T08:15:00", f"Dostawa cykliczna {suppliers_spec[i % len(suppliers_spec)][0]}"),
        )
        rid = cur.lastrowid
        receipt_ids.append(rid)
        sup_prods = prods_by_sup.get(sid, prod_rows[:10])
        sample_p = rng.sample(sup_prods, k=min(6, len(sup_prods)))
        conn.executemany(
            "INSERT INTO receipt_items (receipt_id, product_id, qty, unit_cost) VALUES (?, ?, ?, ?)",
            [(rid, p["id"], float(rng.choice([12, 18, 24, 30])), float(p["purchase_price"])) for p in sample_p],
        )

    supplier_origins = [
        ("refill", "Zamówienie wygenerowane z planu uzupełnień"),
        ("manual", "Zamówienie ręczne na uzupełnienie ekspozycji"),
        ("refill", "Uzupełnienie braków krytycznych"),
        ("import", "Zamówienie zaimportowane z arkusza hurtowni"),
    ]
    for i in range(open_supplier_orders):
        sid = sup_ids[i % len(sup_ids)]
        sup_name = suppliers_spec[i % len(suppliers_spec)][0]
        reps = rep_ids_by_sup.get(sid, [])
        rep_id = reps[0] if reps else None
        status = "sent" if i < max(1, open_supplier_orders - 1) else "draft"
        exp = (today + timedelta(days=i + 1)).isoformat()
        ord_no = f"ZD/{today.year:04d}/{today.month:02d}/{i + 1:03d}"
        origin, note = supplier_origins[i % len(supplier_origins)]
        cur = conn.execute(
            "INSERT INTO orders (shop_id, order_number, order_type, origin, counterparty_name, supplier_id, sales_rep_id, status, expected_date, created_at, notes) "
            "VALUES (?, ?, 'supplier', ?, ?, ?, ?, ?, ?, ?, ?)",
            (shop_id, ord_no, origin, sup_name, sid, rep_id, status, exp, stamp, note),
        )
        oid = cur.lastrowid
        sup_prods = prods_by_sup.get(sid, prod_rows[:8])
        pick = rng.sample(sup_prods, k=min(5, len(sup_prods)))
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
            [(oid, p["id"], float(rng.choice([10, 12, 20, 24])), float(p["purchase_price"])) for p in pick],
        )

    customer_names = [
        "Firma Remontowa Bud-Max",
        "Restauracja Pod Lipą",
        "Hotel Panorama Sp. z o.o.",
        "Przedszkole Słoneczko",
        "Usługi Ogrodnicze Zielony Zakątek",
    ]
    for i in range(open_customer_orders):
        cname = customer_names[i % len(customer_names)]
        ord_no = f"ZK/{today.year:04d}/{today.month:02d}/{i + 1:03d}"
        exp = (today + timedelta(days=i + 2)).isoformat()
        cur = conn.execute(
            "INSERT INTO orders (shop_id, order_number, order_type, origin, counterparty_name, status, expected_date, created_at, notes) "
            "VALUES (?, ?, 'customer', 'customer', ?, ?, ?, ?, ?)",
            (shop_id, ord_no, cname, "sent" if i % 2 == 0 else "draft", exp, stamp, "Zamówienie stałego klienta"),
        )
        oid = cur.lastrowid
        pick = rng.sample(prod_rows, k=4)
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, qty, unit_price) VALUES (?, ?, ?, ?)",
            [(oid, p["id"], float(rng.choice([2, 3, 4, 6])), float(p["sell_price"])) for p in pick],
        )

    n_purchase, n_sale, n_return = invoices_plan
    inv_seq = 1
    for i in range(n_purchase):
        sid = sup_ids[i % len(sup_ids)]
        sup = suppliers_spec[i % len(suppliers_spec)]
        iss = today - timedelta(days=20 - i * 2) if i < 6 else today - timedelta(days=1 if i == 6 else 0)
        due = iss + timedelta(days=sup[8])
        if i == 0:
            due = today - timedelta(days=5)
            status = "overdue"
            paid_at = None
        elif i in (n_purchase - 2, n_purchase - 1):
            status = "unpaid"
            paid_at = None
        elif i == n_purchase - 3:
            status = "unpaid"
            paid_at = None
        else:
            status = "paid"
            paid_at = f"{(iss + timedelta(days=3)).isoformat()}T11:20:00"

        sup_prods = prods_by_sup.get(sid, prod_rows[:12])
        chosen_p = rng.sample(sup_prods, k=min(5, len(sup_prods)))
        if i >= n_purchase - 2 and len(prod_rows) > 20:
            extra_vat_p = next((p for p in prod_rows if p["vat_rate"] != chosen_p[0]["vat_rate"]), None)
            if extra_vat_p and extra_vat_p["id"] not in {x["id"] for x in chosen_p}:
                chosen_p.append(extra_vat_p)
        inv_items = []
        for p in chosen_p:
            qty = float(rng.choice([6, 10, 12, 20]))
            net_unit = float(p["purchase_price"])
            vrate = float(p["vat_rate"])
            net_line = round(qty * net_unit, 2)
            gross_line = round(net_line * (1 + vrate / 100.0), 2)
            inv_items.append((p["id"], p["name"], p["ean"] or "", qty, p["unit"], net_unit, vrate, net_line, gross_line))

        calc_net, calc_vat, calc_gross, breakdown = db._compute_vat_breakdown(
            [{"qty": it[3], "unit_price_net": it[5], "vat_rate": it[6]} for it in inv_items]
        )
        linked_pz = receipt_ids[i] if i < n_purchase - 2 and i < len(receipt_ids) else None
        doc_no = f"FZ/{iss.year:04d}/{iss.month:02d}/{inv_seq:03d}"
        cur = conn.execute(
            "INSERT INTO invoices ("
            "shop_id, doc_number, ksef_number, doc_type, counterparty, counterparty_nip, supplier_id, "
            "issue_date, sale_date, due_date, payment_method, bank_account, "
            "total_net, total_vat, total_gross, vat_breakdown_json, status, paid_at, accounting_exported, linked_receipt_id, notes"
            ") VALUES (?, ?, ?, 'purchase', ?, ?, ?, ?, ?, ?, 'transfer', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                shop_id,
                doc_no,
                _ksef_number(sup[1], iss, inv_seq),
                sup[0],
                sup[1],
                sid,
                iss.isoformat(),
                iss.isoformat(),
                due.isoformat(),
                f"PL61 1090 1014 0000 0712 1981 {1000 + i}",
                calc_net,
                calc_vat,
                calc_gross,
                json.dumps(breakdown, ensure_ascii=False),
                status,
                paid_at,
                1 if status == "paid" else 0,
                linked_pz,
                "Oczekuje na przyjęcie PZ na magazyn" if linked_pz is None else "Przyjęto dokumentem PZ",
            ),
        )
        inv_id = cur.lastrowid
        if linked_pz is not None:
            conn.execute("UPDATE receipts SET invoice_id = ? WHERE id = ?", (inv_id, linked_pz))
        conn.executemany(
            "INSERT INTO invoice_items (invoice_id, product_id, raw_name, ean, qty, unit, unit_price_net, vat_rate, net_total, gross_total) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(inv_id, *it) for it in inv_items],
        )
        inv_seq += 1

    for i in range(n_sale):
        iss = today - timedelta(days=12 - i * 2)
        due = iss + timedelta(days=14)
        cname = customer_names[i % len(customer_names)]
        cnip = f"52610{40000 + i * 137}"
        pick = rng.sample(prod_rows, k=4)
        inv_items = []
        for p in pick:
            qty = float(rng.choice([2, 4, 6]))
            vrate = float(p["vat_rate"])
            net_unit = round(float(p["sell_price"]) / (1 + vrate / 100.0), 2)
            net_line = round(qty * net_unit, 2)
            gross_line = round(net_line * (1 + vrate / 100.0), 2)
            inv_items.append((p["id"], p["name"], p["ean"] or "", qty, p["unit"], net_unit, vrate, net_line, gross_line))
        calc_net, calc_vat, calc_gross, breakdown = db._compute_vat_breakdown(
            [{"qty": it[3], "unit_price_net": it[5], "vat_rate": it[6]} for it in inv_items]
        )
        status = "unpaid" if i == n_sale - 1 else "paid"
        doc_no = f"FS/{iss.year:04d}/{iss.month:02d}/{i + 1:03d}"
        cur = conn.execute(
            "INSERT INTO invoices ("
            "shop_id, doc_number, ksef_number, doc_type, counterparty, counterparty_nip, "
            "issue_date, sale_date, due_date, payment_method, total_net, total_vat, total_gross, vat_breakdown_json, status, paid_at, accounting_exported, notes"
            ") VALUES (?, ?, ?, 'sale', ?, ?, ?, ?, ?, 'transfer', ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                shop_id,
                doc_no,
                _ksef_number(cnip, iss, 500 + i),
                cname,
                cnip,
                iss.isoformat(),
                iss.isoformat(),
                due.isoformat(),
                calc_net,
                calc_vat,
                calc_gross,
                json.dumps(breakdown, ensure_ascii=False),
                status,
                f"{iss.isoformat()}T15:00:00" if status == "paid" else None,
                1 if status == "paid" else 0,
                "Faktura sprzedaży B2B",
            ),
        )
        inv_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO invoice_items (invoice_id, product_id, raw_name, ean, qty, unit, unit_price_net, vat_rate, net_total, gross_total) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(inv_id, *it) for it in inv_items],
        )

    for i in range(n_return):
        iss = today - timedelta(days=5 - i * 2)
        pick = rng.sample(prod_rows, k=2)
        inv_items = []
        for p in pick:
            qty = 2.0
            vrate = float(p["vat_rate"])
            net_unit = round(float(p["sell_price"]) / (1 + vrate / 100.0), 2)
            net_line = round(qty * net_unit, 2)
            gross_line = round(net_line * (1 + vrate / 100.0), 2)
            inv_items.append((p["id"], p["name"], p["ean"] or "", qty, p["unit"], net_unit, vrate, net_line, gross_line))
        calc_net, calc_vat, calc_gross, breakdown = db._compute_vat_breakdown(
            [{"qty": it[3], "unit_price_net": it[5], "vat_rate": it[6]} for it in inv_items]
        )
        doc_no = f"FK/{iss.year:04d}/{iss.month:02d}/{i + 1:03d}"
        cur = conn.execute(
            "INSERT INTO invoices ("
            "shop_id, doc_number, doc_type, counterparty, issue_date, sale_date, due_date, payment_method, "
            "total_net, total_vat, total_gross, vat_breakdown_json, status, accounting_exported, notes"
            ") VALUES (?, ?, 'return', ?, ?, ?, ?, 'transfer', ?, ?, ?, ?, 'refunded', 0, ?)",
            (
                shop_id,
                doc_no,
                customer_names[i % len(customer_names)],
                iss.isoformat(),
                iss.isoformat(),
                iss.isoformat(),
                calc_net,
                calc_vat,
                calc_gross,
                json.dumps(breakdown, ensure_ascii=False),
                "Korekta zwrotu towaru do magazynu",
            ),
        )
        inv_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO invoice_items (invoice_id, product_id, raw_name, ean, qty, unit, unit_price_net, vat_rate, net_total, gross_total) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(inv_id, *it) for it in inv_items],
        )

    conn.execute(
        "INSERT INTO event_outbox (shop_id, event_type, payload_json, summary, status, attempts, created_at, processed_at) "
        "VALUES (?, 'shop.seeded', ?, ?, 'done', 1, ?, ?)",
        (shop_id, json.dumps({"skus": len(prod_rows), "sales": len(sales_with_id)}), f"Załadowano dane sklepu {name} ({len(prod_rows)} SKU)", stamp, stamp),
    )
    return shop_id


def _grocery_products() -> list[dict]:
    rng = random.Random(42)
    return _build_products_from_blueprints(
        GROCERY_BLUEPRINTS,
        sku_prefix="ZR",
        ean_base=590110000000,
        target_count=520,
        uncategorized_count=14,
        low_count=45,
        out_count=7,
        rng=rng,
        is_grocery=True,
    )


def _home_products() -> list[dict]:
    rng = random.Random(142)
    return _build_products_from_blueprints(
        HOME_BLUEPRINTS,
        sku_prefix="DK",
        ean_base=590220000000,
        target_count=1050,
        uncategorized_count=22,
        low_count=75,
        out_count=10,
        rng=rng,
        is_grocery=False,
    )


def load_sample(conn: sqlite3.Connection, sample_key: str) -> int:
    with db.transaction(conn):
        if sample_key == "grocery_small":
            shop_id = _seed_shop(
                conn,
                code="grocery_small",
                name="Delikatesy Zielony Róg",
                kind="grocery_small",
                description="Osiedlowe delikatesy spożywcze, 520 SKU, 2 kasy POS, 10 dostawców i 12 przedstawicieli",
                suppliers_spec=GROCERY_SUPPLIERS,
                reps_spec=GROCERY_REPS,
                registers_spec=[
                    ("KASA-01", "Kasa 1 (Front)", "Posnet Thermal XL / PC-POS", "PC-POS"),
                    ("KASA-02", "Kasa 2 (Ekspres)", "Novitus Bono / PC-POS", "PC-POS"),
                ],
                products_spec=_grocery_products(),
                sales_count=1000,
                open_supplier_orders=3,
                open_customer_orders=0,
                invoices_plan=(8, 4, 2),
                rng=random.Random(42),
            )
        elif sample_key == "home_medium":
            shop_id = _seed_shop(
                conn,
                code="home_medium",
                name="Dom i Ogród Kwadrat",
                kind="home_medium",
                description="Sklep narzędziowo-ogrodniczy, 1050 SKU, 2 kasy POS, 12 dostawców i 14 przedstawicieli",
                suppliers_spec=HOME_SUPPLIERS,
                reps_spec=HOME_REPS,
                registers_spec=[
                    ("KASA-01", "Kasa 1 (Sala Główna)", "Elzab Zeta / Subiekt GT", "Subiekt GT"),
                    ("KASA-02", "Kasa 2 (Ogród)", "iPOS Smart", "iPOS API"),
                ],
                products_spec=_home_products(),
                sales_count=1000,
                open_supplier_orders=4,
                open_customer_orders=4,
                invoices_plan=(10, 4, 2),
                rng=random.Random(142),
            )
        else:
            raise db.InputError(f"Nieznany zestaw przykładowy: {sample_key}")
        db.set_active_shop(conn, shop_id)
        return shop_id


def generate_sample_files(target_dir: Path | None = None) -> list[Path]:
    out_dir = target_dir or SAMPLES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    grocery = _grocery_products()
    home = _home_products()
    created: list[Path] = []

    erp_codes = {
        "Nabiał": "NAB",
        "Pieczywo": "PIECZ",
        "Wędliny i mięso": "WEDL",
        "Owoce i warzywa": "OWOC.WARZ",
        "Wody i soki": "WODY.SOKI",
        "Napoje gazowane": "NAPOJE GAZ.",
        "Kawa i herbata": "KAWA.HERB",
        "Słodycze i przekąski": "SLOD.PRZEK",
        "Produkty sypkie": "SYPK",
        "Konserwy i sosy": "KONS",
        "Mrożonki": "MROZ",
        "Chemia domowa": "CHEM.GOSP",
        "Kosmetyki i higiena": "KOSM.HIG",
        "Dla zwierząt": "ZWIERZ",
    }

    p_csv = out_dir / "pcmarket_spozywczy.csv"
    buf = io.StringIO()
    buf.write("PC-Market 7 Eksport kartoteki towarowej;Data: 2026-12-14;Magazyn: 01;;;;;;;;;;;;\r\n")
    writer = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    writer.writerow(
        [
            "Indeks",
            "Kod_kreskowy",
            "PLU",
            "Nazwa_towaru",
            "Marka",
            "Producent",
            "Gramatura",
            "Opakowanie",
            "Grupa_towarowa",
            "JM",
            "Stan_mag",
            "Stan_min",
            "Cena_zakupu_netto",
            "Cena_detal_brutto",
            "PTU",
            "Dostawca",
        ]
    )
    total_stock = 0.0
    for idx, it in enumerate(grocery):
        sup_name = GROCERY_SUPPLIERS[it["supplier_idx"]][0]
        raw_grp = "" if it["category"] == "Bez kategorii" or idx % 29 == 0 else erp_codes.get(it["category"], it["category"])
        total_stock += it["stock_qty"]
        writer.writerow(
            [
                it["sku"],
                it["ean"],
                it["plu"],
                it["name"],
                it["brand"],
                it["manufacturer"],
                it["variant_size"],
                it["pack_size"],
                raw_grp,
                it["unit"],
                f"{it['stock_qty']:.2f}".replace(".", ","),
                f"{it['min_stock']:.0f}",
                f"{it['purchase_price']:.2f}".replace(".", ","),
                f"{it['sell_price']:.2f}".replace(".", ","),
                it["ptu_letter"],
                sup_name,
            ]
        )
    writer.writerow(["RAZEM", "", "", f"Pozycji: {len(grocery)}", "", "", "", "", "", "", f"{total_stock:.2f}".replace(".", ","), "", "", "", "", ""])
    p_csv.write_bytes(buf.getvalue().encode("cp1250", errors="replace"))
    created.append(p_csv)

    p_json = out_dir / "subiekt_dom_ogrod.json"
    json_records = []
    for idx, it in enumerate(home[:600]):
        sup_name = HOME_SUPPLIERS[it["supplier_idx"]][0]
        cat_val = "" if idx % 24 == 0 or it["category"] == "Bez kategorii" else it["category"]
        json_records.append(
            {
                "symbol": it["sku"],
                "ean13": it["ean"],
                "plu": it["plu"],
                "product_name": it["name"],
                "details": {
                    "brand": it["brand"],
                    "manufacturer": it["manufacturer"],
                    "size": it["variant_size"],
                    "pack_size": it["pack_size"],
                    "category_name": cat_val,
                    "unit": it["unit"],
                },
                "inventory": {
                    "qty_available": it["stock_qty"],
                    "min_level": it["min_stock"],
                },
                "pricing": {
                    "net_buy": it["purchase_price"],
                    "gross_sell": it["sell_price"],
                    "vat_rate": it["vat_rate"],
                },
                "vendor": {"name": sup_name},
            }
        )
    payload = {"source": "Subiekt GT / BaseLinker", "exported_at": "2026-12-14T08:00:00", "catalog": {"items": json_records}}
    p_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    created.append(p_json)

    p_epp = out_dir / "subiekt_gt_towary.epp"
    epp_lines = [
        "[INFO]",
        '"1.05",3,1250,"Subiekt GT","Delikatesy Zielony Róg","5261001234","20261214080000"',
        "",
        "[NAGLOWEK]",
        '"TOWARY"',
        "",
        "[ZAWARTOSC]",
    ]
    for idx, it in enumerate(grocery[:120]):
        sup_name = GROCERY_SUPPLIERS[it["supplier_idx"]][0]
        cat_val = "" if idx % 15 == 0 else it["category"]
        row_buf = io.StringIO()
        csv.writer(row_buf, delimiter=",", quoting=csv.QUOTE_NONNUMERIC, lineterminator="").writerow(
            [
                1,
                it["sku"],
                f"D-{it['sku']}",
                it["ean"],
                it["name"],
                f"{it['brand']} {it['variant_size']}",
                it["name"][:40],
                "",
                "",
                it["unit"],
                it["ptu_letter"],
                int(it["vat_rate"]),
                it["ptu_letter"],
                int(it["vat_rate"]),
                it["purchase_price"],
                it["sell_price"],
                it["stock_qty"],
                it["min_stock"],
                cat_val,
                it["brand"],
                it["manufacturer"],
                it["variant_size"],
                it["pack_size"],
                it["plu"],
                sup_name,
            ]
        )
        epp_lines.append(row_buf.getvalue())
    p_epp.write_bytes(("\r\n".join(epp_lines) + "\r\n").encode("cp1250", errors="replace"))
    created.append(p_epp)

    p_pos = out_dir / "kasa_paragony_dzienne.csv"
    pos_rng = random.Random(2026)
    pos_buf = io.StringIO()
    pos_writer = csv.writer(pos_buf, delimiter=";", lineterminator="\r\n")
    pos_writer.writerow(["Nr_paragonu", "Data_czas", "Kasa", "Kasjer", "Platnosc", "Kod_EAN", "PLU", "Nazwa", "Ilosc", "Cena_brutto", "PTU"])
    kg_items = [it for it in grocery if it["unit"] == "kg" and it["stock_qty"] >= 2]
    std_items = [it for it in grocery if it["unit"] != "kg" and it["stock_qty"] >= 4]
    day_str = date.today().isoformat()
    line_total = 0
    rec_idx = 1
    payments = ["Karta", "Gotówka", "BLIK"]
    cashiers = ["Anna Kowalska", "Piotr Zieliński"]

    while line_total < 82:
        rec_no = f"K01/{day_str.replace('-', '')}/{rec_idx:04d}"
        ts = f"{day_str} {8 + (rec_idx // 3) % 12:02d}:{(rec_idx * 17) % 60:02d}:12"
        pay = pos_rng.choice(payments)
        cashier = pos_rng.choice(cashiers)
        for _ in range(pos_rng.randint(2, 4)):
            if line_total >= 82:
                break
            it = pos_rng.choice(std_items)
            qty = pos_rng.choice([1, 1, 2])
            pos_writer.writerow(
                [rec_no, ts, "KASA-01", cashier, pay, it["ean"], it["plu"], it["name"], qty, f"{it['sell_price']:.2f}".replace(".", ","), it["ptu_letter"]]
            )
            line_total += 1
        rec_idx += 1

    for idx, kg_it in enumerate(kg_items[:2], start=1):
        rec_no = f"K01/{day_str.replace('-', '')}/{rec_idx:04d}"
        ts = f"{day_str} 14:2{idx}:05"
        plu5 = str(kg_it["plu"]).zfill(5)[:5]
        grams = 750 if idx == 1 else 1240
        vw_ean = _ean13(f"27{plu5}{grams:05d}")
        pos_writer.writerow(
            [rec_no, ts, "KASA-01", "Anna Kowalska", "Karta", vw_ean, "", kg_it["name"], f"{grams / 1000:.3f}".replace(".", ","), f"{kg_it['sell_price']:.2f}".replace(".", ","), kg_it["ptu_letter"]]
        )
        rec_idx += 1

    rec_no = f"K01/{day_str.replace('-', '')}/{rec_idx:04d}"
    pos_writer.writerow([rec_no, f"{day_str} 16:05:33", "KASA-01", "Piotr Zieliński", "Gotówka", "5909999888771", "9999", "Nieznany towar testowy", "1", "9,99", "A"])
    p_pos.write_bytes(pos_buf.getvalue().encode("utf-8-sig"))
    created.append(p_pos)

    p_jpk = out_dir / "jpk_mag_przyklad.xml"
    pz_items = [it for it in grocery[:6]]
    wz_items = [it for it in grocery[6:10] if it["stock_qty"] >= 3][:3]
    rw_items = [it for it in grocery[10:15] if it["stock_qty"] >= 2][:2]
    d_str = date.today().isoformat()
    pz_total = sum(round(10 * it["purchase_price"], 2) for it in pz_items[:3])
    wz_total = sum(round(2 * it["sell_price"], 2) for it in wz_items)
    rw_total = sum(round(1 * it["purchase_price"], 2) for it in rw_items)

    pz_rows_xml = "\n".join(
        f"""      <PZWiersz>
        <Numer2PZ>PZ/JPK/{d_str[:7].replace('-', '/')}/001</Numer2PZ>
        <KodTowaruPZ>{it['sku']}</KodTowaruPZ>
        <NazwaTowaruPZ>{it['name']}</NazwaTowaruPZ>
        <IloscPrzyjetaPZ>10.00</IloscPrzyjetaPZ>
        <JednostkaMiaryPZ>{it['unit']}</JednostkaMiaryPZ>
        <CenaJednPZ>{it['purchase_price']:.2f}</CenaJednPZ>
        <WartoscPozycjiPZ>{10 * it['purchase_price']:.2f}</WartoscPozycjiPZ>
      </PZWiersz>"""
        for it in pz_items[:3]
    )
    wz_rows_xml = "\n".join(
        f"""      <WZWiersz>
        <Numer2WZ>WZ/JPK/{d_str[:7].replace('-', '/')}/001</Numer2WZ>
        <KodTowaruWZ>{it['sku']}</KodTowaruWZ>
        <NazwaTowaruWZ>{it['name']}</NazwaTowaruWZ>
        <IloscWydanaWZ>2.00</IloscWydanaWZ>
        <JednostkaMiaryWZ>{it['unit']}</JednostkaMiaryWZ>
        <CenaJednWZ>{it['sell_price']:.2f}</CenaJednWZ>
        <WartoscPozycjiWZ>{2 * it['sell_price']:.2f}</WartoscPozycjiWZ>
      </WZWiersz>"""
        for it in wz_items
    )
    rw_rows_xml = "\n".join(
        f"""      <RWWiersz>
        <Numer2RW>RW/JPK/{d_str[:7].replace('-', '/')}/001</Numer2RW>
        <KodTowaruRW>{it['sku']}</KodTowaruRW>
        <NazwaTowaruRW>{it['name']}</NazwaTowaruRW>
        <IloscWydanaRW>1.00</IloscWydanaRW>
        <JednostkaMiaryRW>{it['unit']}</JednostkaMiaryRW>
        <CenaJednRW>{it['purchase_price']:.2f}</CenaJednRW>
        <WartoscPozycjiRW>{it['purchase_price']:.2f}</WartoscPozycjiRW>
      </RWWiersz>"""
        for it in rw_items
    )

    jpk_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<JPK xmlns="http://jpk.mf.gov.pl/wzor/2016/03/09/03093/">
  <Naglowek>
    <KodFormularza kodSystemowy="JPK_MAG (1)" wersjaSchemy="1-0">JPK_MAG</KodFormularza>
    <WariantFormularza>1</WariantFormularza>
    <CelZlozenia>1</CelZlozenia>
    <DataWytworzeniaJPK>{d_str}T09:00:00</DataWytworzeniaJPK>
    <DataOd>{d_str[:8]}01</DataOd>
    <DataDo>{d_str}</DataDo>
    <DomyslnyKodWaluty>PLN</DomyslnyKodWaluty>
  </Naglowek>
  <Podmiot1>
    <IdentyfikatorPodmiotu>
      <NIP>5261001234</NIP>
      <PelnaNazwa>Delikatesy Zielony Róg</PelnaNazwa>
    </IdentyfikatorPodmiotu>
  </Podmiot1>
  <Magazyn>MAG-01</Magazyn>
  <PZ>
    <PZWartosc>
      <NumerPZ>PZ/JPK/{d_str[:7].replace('-', '/')}/001</NumerPZ>
      <DataPZ>{d_str}</DataPZ>
      <WartoscPZ>{pz_total:.2f}</WartoscPZ>
      <DataOtrzymaniaPZ>{d_str}</DataOtrzymaniaPZ>
      <Dostawca>Mlekpol Dystrybucja</Dostawca>
    </PZWartosc>
{pz_rows_xml}
  </PZ>
  <WZ>
    <WZWartosc>
      <NumerWZ>WZ/JPK/{d_str[:7].replace('-', '/')}/001</NumerWZ>
      <DataWZ>{d_str}</DataWZ>
      <WartoscWZ>{wz_total:.2f}</WartoscWZ>
      <DataWydaniaWZ>{d_str}</DataWydaniaWZ>
      <OdbiorcaWZ>Restauracja Pod Lipą</OdbiorcaWZ>
    </WZWartosc>
{wz_rows_xml}
  </WZ>
  <RW>
    <RWWartosc>
      <NumerRW>RW/JPK/{d_str[:7].replace('-', '/')}/001</NumerRW>
      <DataRW>{d_str}</DataRW>
      <WartoscRW>{rw_total:.2f}</WartoscRW>
      <DataWydaniaRW>{d_str}</DataWydaniaRW>
      <SkadRW>MAG-01</SkadRW>
      <DokadRW>Straty i degustacja</DokadRW>
    </RWWartosc>
{rw_rows_xml}
  </RW>
</JPK>
"""
    p_jpk.write_text(jpk_xml, encoding="utf-8")
    created.append(p_jpk)
    return created


def ensure_sample_files() -> None:
    if any(not (SAMPLES_DIR / entry["filename"]).exists() for entry in SAMPLE_FILES):
        generate_sample_files(SAMPLES_DIR)


def ensure_seeded(conn: sqlite3.Connection) -> None:
    ensure_sample_files()
    count = conn.execute("SELECT COUNT(*) FROM shops").fetchone()[0]
    if count > 0:
        return
    load_sample(conn, "home_medium")
    load_sample(conn, "grocery_small")
