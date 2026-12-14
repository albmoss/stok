import json
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass

import httpx

from . import db
from .config import Settings, get_settings
from .textutil import fold, tokens

UNCATEGORIZED_LABEL = "Bez kategorii"
UNCATEGORIZED_FOLDED = {
    "",
    "bez kategorii",
    "brak",
    "brak kategorii",
    "inne",
    "nieprzypisane",
    "uncategorized",
    "none",
    "null",
    "-",
    "?",
    "n/a",
    "pozostale",
}

ERP_SHORTHAND_MAP: dict[str, tuple[str, str]] = {
    "nab": ("Nabiał", ""),
    "nabial": ("Nabiał", ""),
    "nab.mlecz": ("Nabiał", "Mleko i przetwory"),
    "mlecz": ("Nabiał", "Mleko i przetwory"),
    "mleczarnia": ("Nabiał", "Mleko i przetwory"),
    "piecz": ("Pieczywo", ""),
    "piek": ("Pieczywo", ""),
    "piekarnia": ("Pieczywo", ""),
    "pieczywo": ("Pieczywo", ""),
    "wedl": ("Wędliny i mięso", "Wędliny"),
    "wedliny": ("Wędliny i mięso", "Wędliny"),
    "mieso": ("Wędliny i mięso", "Mięso"),
    "masarn": ("Wędliny i mięso", "Wędliny"),
    "wedl.mieso": ("Wędliny i mięso", ""),
    "owoc": ("Owoce i warzywa", ""),
    "warzyw": ("Owoce i warzywa", ""),
    "owoc.warz": ("Owoce i warzywa", ""),
    "owoc-warz": ("Owoce i warzywa", ""),
    "o/w": ("Owoce i warzywa", ""),
    "wody": ("Wody i soki", "Wody"),
    "soki": ("Wody i soki", "Soki"),
    "wody.soki": ("Wody i soki", ""),
    "nap.niegaz": ("Wody i soki", ""),
    "nap.gaz": ("Napoje gazowane", ""),
    "napoje gaz": ("Napoje gazowane", ""),
    "napoje gaz.": ("Napoje gazowane", ""),
    "napoje": ("Napoje gazowane", ""),
    "gaz": ("Napoje gazowane", ""),
    "kawa": ("Kawa i herbata", "Kawa"),
    "herb": ("Kawa i herbata", "Herbata"),
    "kawa.herb": ("Kawa i herbata", ""),
    "uzywki": ("Kawa i herbata", ""),
    "slod": ("Słodycze i przekąski", "Słodycze"),
    "slodycze": ("Słodycze i przekąski", "Słodycze"),
    "przek": ("Słodycze i przekąski", "Przekąski"),
    "slod.przek": ("Słodycze i przekąski", ""),
    "sypk": ("Produkty sypkie", ""),
    "sypkie": ("Produkty sypkie", ""),
    "prod.syp": ("Produkty sypkie", ""),
    "art.sypkie": ("Produkty sypkie", ""),
    "kons": ("Konserwy i sosy", ""),
    "konserwy": ("Konserwy i sosy", "Konserwy"),
    "przetw": ("Konserwy i sosy", "Przetwory"),
    "sosy": ("Konserwy i sosy", "Sosy"),
    "mroz": ("Mrożonki", ""),
    "mrozonki": ("Mrożonki", ""),
    "chem": ("Chemia domowa", ""),
    "chem.gosp": ("Chemia domowa", ""),
    "chemia": ("Chemia domowa", ""),
    "chemia gosp": ("Chemia domowa", ""),
    "chemia gosp.": ("Chemia domowa", ""),
    "deterg": ("Chemia domowa", ""),
    "kosm": ("Kosmetyki i higiena", ""),
    "kosm.hig": ("Kosmetyki i higiena", ""),
    "hig": ("Kosmetyki i higiena", "Higiena"),
    "higiena": ("Kosmetyki i higiena", "Higiena"),
    "drogeria": ("Kosmetyki i higiena", ""),
    "zwierz": ("Dla zwierząt", ""),
    "zoolog": ("Dla zwierząt", ""),
    "karma": ("Dla zwierząt", "Karmy"),
    "dla zwierzat": ("Dla zwierząt", ""),
    "elektro": ("Elektronarzędzia", ""),
    "elektronarz": ("Elektronarzędzia", ""),
    "e-narz": ("Elektronarzędzia", ""),
    "narz": ("Narzędzia ręczne", ""),
    "narz.recz": ("Narzędzia ręczne", ""),
    "reczne": ("Narzędzia ręczne", ""),
    "ogr": ("Ogród i nawadnianie", ""),
    "ogrod": ("Ogród i nawadnianie", ""),
    "ogr.naw": ("Ogród i nawadnianie", ""),
    "nawadn": ("Ogród i nawadnianie", "Nawadnianie"),
    "podl": ("Podłoża i nawozy", ""),
    "podl.naw": ("Podłoża i nawozy", ""),
    "nawoz": ("Podłoża i nawozy", "Nawozy"),
    "ziemia": ("Podłoża i nawozy", "Podłoża"),
    "osw": ("Oświetlenie LED", ""),
    "oswietl": ("Oświetlenie LED", ""),
    "led": ("Oświetlenie LED", ""),
    "elek": ("Elektryka", ""),
    "elektryka": ("Elektryka", ""),
    "osprzet": ("Elektryka", "Osprzęt"),
    "farb": ("Farby i lakiery", ""),
    "farby": ("Farby i lakiery", "Farby"),
    "mal": ("Farby i lakiery", ""),
    "chem.bud": ("Chemia budowlana", ""),
    "chembud": ("Chemia budowlana", ""),
    "budowl": ("Chemia budowlana", ""),
    "hydr": ("Hydraulika", ""),
    "hydraulika": ("Hydraulika", ""),
    "sanit": ("Hydraulika", ""),
    "okuc": ("Okucia i zamki", ""),
    "okucia": ("Okucia i zamki", ""),
    "zamki": ("Okucia i zamki", "Zamki"),
    "przech": ("Przechowywanie", ""),
    "pojemn": ("Przechowywanie", ""),
    "sezon": ("Sezonowe", ""),
    "sezonowe": ("Sezonowe", ""),
}

TAXONOMY: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "Nabiał",
        "Mleko i przetwory",
        (
            "mleko", "maslo", "jogurt", "kefir", "maslanka", "smietana", "smietanka",
            "twarog", "twarozek", "serek", "ser", "gouda", "edamski", "mozzarella",
            "feta", "mascarpone", "ricotta", "camembert", "brie", "parmezan", "cheddar",
            "oscypek", "korycinski", "skyr", "deser mleczny", "pudding", "jaja", "jajka",
            "laciate", "mlekovita", "piatnica", "bakoma", "danone", "hochland", "zott",
            "krasnystaw", "mlekpol", "almette", "president", "galbani", "polmlek",
        ),
    ),
    (
        "Pieczywo",
        "Wypieki",
        (
            "chleb", "bulka", "bulki", "bagietka", "kajzerka", "grahamka", "rogal",
            "rogalik", "croissant", "paczek", "drozdzowka", "chałka", "chalka", "tostowy",
            "tortilla", "pita", "ciabatta", "focaccia", "razowy", "zytni", "orkiszowy",
            "wieloziarnisty", "pszenny", "grzanki", "sucharki", "pieczywo", "schulstad",
            "putka", "hert", "oskulski",
        ),
    ),
    (
        "Wędliny i mięso",
        "Wędliny i drób",
        (
            "szynka", "polędwica", "poledwica", "kielbasa", "kabanosy", "kabanos",
            "parowki", "parowka", "salami", "boczek", "baleron", "pasztet", "kaszanka",
            "salceson", "mortadela", "schab", "karkowka", "filet z kurczaka", "piers z kurczaka",
            "kurczak", "indyk", "wolowina", "wieprzowina", "mielone", "frankfurterki",
            "krakowska", "slaska", "mysliwska", "sopocka", "tarczynski", "sokolow",
            "morliny", "berlinki", "krakus", "animex", "duda", "henryka kania",
        ),
    ),
    (
        "Owoce i warzywa",
        "Świeże",
        (
            "jablka", "jablko", "banany", "banan", "pomarancze", "mandarynki", "cytryny",
            "grejpfrut", "gruszki", "winogrona", "truskawki", "borowki", "maliny", "kiwi",
            "mango", "awokado", "arbuz", "melon", "pomidor", "pomidory", "ogorek", "ogorki",
            "papryka", "ziemniaki", "marchew", "marchewka", "cebula", "czosnek", "pietruszka",
            "seler", "por", "kapusta", "brokul", "kalafior", "cukinia", "baklazan", "buraki",
            "salata", "rukola", "szpinak", "rzodkiewka", "pieczarki", "koperek", "szczypiorek",
            "natka", "imbir", "limonka",
        ),
    ),
    (
        "Wody i soki",
        "Wody i soki",
        (
            "woda", "mineralna", "zrodlana", "niegazowana", "lekko gazowana", "sok",
            "nektar", "smoothie", "izotonik", "napoj owocowy", "lemoniada", "kompot",
            "zywiec zdroj", "muszynianka", "cisowianka", "naleczowianka", "kropla beskidu",
            "primavera", "polaris", "tymbark", "hortex", "fortuna", "tarczyn", "cappy",
            "kubus", "oshee", "4move", "vitaminka",
        ),
    ),
    (
        "Napoje gazowane",
        "Napoje",
        (
            "cola", "coca", "pepsi", "fanta", "sprite", "mirinda", "7up", "schweppes",
            "tonik", "tonic", "oranżada", "oranzada", "zbyszko", "helena", "energetyk",
            "energy", "red bull", "monster", "tiger", "black energy", "burn", "ice tea",
            "lipton ice", "fuzetea", "napoj gazowany", "kinley", "dr pepper", "mountain dew",
        ),
    ),
    (
        "Kawa i herbata",
        "Napoje gorące",
        (
            "kawa", "ziarnista", "mielona", "rozpuszczalna", "kapsulki", "espresso",
            "crema", "arabica", "cappuccino", "kakao", "herbata", "czarna", "zielona",
            "owocowa", "mieta", "rumianek", "melisa", "yerba", "earl grey", "jacobs",
            "lavazza", "tchibo", "mk cafe", "prima", "nescafe", "dallmayr", "woseba",
            "lipton", "dilmah", "tetley", "saga", "herbapol", "ahmad", "irving", "teekanne",
        ),
    ),
    (
        "Słodycze i przekąski",
        "Słodycze i słone",
        (
            "czekolada", "baton", "batonik", "wafel", "wafelek", "ciastka", "herbatniki",
            "biszkopty", "pierniki", "cukierki", "zelki", "krówki", "krowki", "ptasie mleczko",
            "praliny", "bombonierka", "chalwa", "sezamki", "lizak", "guma do zucia", "drazetki",
            "chipsy", "chrupki", "paluszki", "precle", "krakersy", "nachosy", "popcorn",
            "orzeszki", "orzechy", "migdaly", "pistacje", "slonecznik", "bakalie", "rodzynki",
            "wedel", "wawel", "milka", "lindt", "ferrero", "kinder", "snickers", "mars",
            "twix", "prince polo", "grzeski", "delicje", "jezyki", "haribo", "lays", "lorenz",
            "crunchips", "cheetos", "pringles", "felix", "lajkonik", "bahlsen", "nutella",
        ),
    ),
    (
        "Produkty sypkie",
        "Spiżarnia",
        (
            "maka", "cukier", "sol", "ryz", "kasza", "gryczana", "jaglana", "peczak",
            "kuskus", "bulgur", "makaron", "spaghetti", "penne", "swiderki", "nitki",
            "kolanka", "platki owsiane", "platki kukurydziane", "musli", "granola", "otreby",
            "bulka tarta", "drozdze", "proszek do pieczenia", "cukier wanilinowy", "budyn",
            "kisiel", "galaretka", "przyprawa", "pieprz", "papryka slodka", "oregano", "bazylia",
            "majeranek", "curry", "cynamon", "olej", "oliwa", "ocet", "lubella", "barilla",
            "sonko", "kupiec", "melvit", "sante", "nestle", "kamis", "prymat", "kujawski",
            "diamant", "polski cukier", "winiary", "knorr", "dr oetker", "gellwe",
        ),
    ),
    (
        "Konserwy i sosy",
        "Przetwory",
        (
            "ketchup", "musztarda", "majonez", "sos", "koncentrat", "passata", "przecier",
            "pomidory krojone", "kukurydza", "groszek", "fasola", "ciecierzyca", "oliwki",
            "ogorki konserwowe", "ogorki kiszone", "kapusta kiszona", "buraczki", "chrzan",
            "cwikla", "dzem", "konfitura", "miod", "powidla", "pesto", "tunczyk", "makrela",
            "sardynki", "sledzie", "paprykarz", "gulasz angielski", "turystyczna", "mielonka",
            "flaki", "bigos", "fasolka po bretonsku", "pulpety", "gołąbki", "golabki",
            "pudliszki", "kotlin", "roleski", "kielecki", "develey",
            "heinz", "lowicz", "bonduelle", "dawtona", "lisner", "graal", "krakus", "hellmanns",
        ),
    ),
    (
        "Mrożonki",
        "Mrożone",
        (
            "mrozone", "mrozony", "mrozona", "mrozonka", "frytki", "pizza mrozona", "pierogi",
            "uszka", "pyzy", "knedle", "kluski slaskie", "warzywa na patelnie", "mieszanka warzywna",
            "szpinak mrozony", "truskawki mrozone", "paluszki rybne", "filet mrozony", "lody",
            "sorbet", "rozek", "koral", "algida", "grycan", "magnum", "hortex", "frosty",
            "frosta", "aviko", "iglotex", "virtu", "dr oetker guseppe", "rigga",
        ),
    ),
    (
        "Chemia domowa",
        "Środki czystości",
        (
            "plyn do naczyn", "tabletki do zmywarki", "kapsulki do prania", "proszek do prania",
            "zel do prania", "plyn do plukania", "odplamiacz", "wybielacz", "plyn do podlog",
            "plyn do szyb", "mleczko do czyszczenia", "kostka do wc", "zel do wc", "odkamieniacz",
            "odswiezacz", "worki na smieci", "folia aluminiowa", "folia spozywcza", "papier do pieczenia",
            "recznik papierowy", "zmywak", "gabka", "sciereczka", "mop", "ludwik", "fairy",
            "finish", "somat", "persil", "ariel", "vizir", "lenor", "silan", "coccolino",
            "domestos", "cif", "ajax", "sidolux", "bref", "clin", "vanish", "jan niezbedny",
            "paclan", "anna zaradna", "regina",
        ),
    ),
    (
        "Kosmetyki i higiena",
        "Higiena osobista",
        (
            "mydlo", "zel pod prysznic", "szampon", "odzywka", "pasta do zebow", "szczoteczka",
            "plyn do plukania ust", "dezodorant", "antyperspirant", "krem", "balsam", "pianka do golenia",
            "maszynka do golenia", "papier toaletowy", "chusteczki", "chusteczki nawilzane",
            "patyczki higieniczne", "platki kosmetyczne", "podpaski", "tampony", "wkladki",
            "pieluchy", "nivea", "dove", "fa", "palmolive", "head shoulders", "pantene",
            "gliss", "schauma", "colgate", "blend a med", "oral b", "elmex", "sensodyne",
            "rexona", "old spice", "gillette", "velvet", "mola", "foxy", "always", "bella",
            "ziaja", "bielenda", "pampers",
        ),
    ),
    (
        "Dla zwierząt",
        "Karmy i akcesoria",
        (
            "karma dla psa", "karma dla kota", "karma mokra", "karma sucha", "saszetka dla kota",
            "przysmak dla psa", "zwirek", "bentonitowy", "silikonowy", "kocia", "psia",
            "whiskas", "felix", "sheba", "gourmet", "purina", "pedigree", "chappi", "dolina noteci",
            "brit", "royal canin", "friskies", "kitekat", "benek", "bazyl", "vitakraft",
        ),
    ),
    (
        "Elektronarzędzia",
        "Narzędzia zasilane",
        (
            "wiertarka", "wkretarka", "wiertarko", "mlotowiertarka", "szlifierka", "katowa",
            "mimosrodowa", "tasmowa", "wyrzynarka", "pilarka", "pila lancuchowa", "pila tarczowa",
            "ukosnica", "frezarka", "strug", "opalarka", "polerka", "odkurzacz warsztatowy",
            "myjka cisnieniowa", "akumulator", "ladowarka", "klucz udarowy", "zakretarka",
            "bruzdownica", "laser krzyzowy", "dalmierz", "makita", "bosch", "dewalt",
            "metabo", "hikoki", "ryobi", "einhell", "graphite", "karcher", "nilfisk", "black decker",
        ),
    ),
    (
        "Narzędzia ręczne",
        "Warsztat",
        (
            "mlotek", "srubokret", "wkretak", "klucz", "klucze", "plasko oczkowy", "nasadowy",
            "grzechotka", "imbus", "torx", "kombinerki", "szczypce", "obcegi", "noz tapicerski",
            "nozyk", "miara", "miarka", "poziomica", "katownik", "pila reczna", "brzeszczot",
            "pilnik", "dluto", "scisk", "imadlo", "tacker", "zszywacz", "nitownica", "bity",
            "wiertlo", "wiertla", "tarcza tnaca", "tarcza diamentowa", "papier scierny",
            "yato", "neo tools", "stanley", "topex", "dedra", "vorel", "knipex", "wera", "bahco",
            "proline", "hogert", "irwin",
        ),
    ),
    (
        "Ogród i nawadnianie",
        "Ogród",
        (
            "waz ogrodowy", "zraszacz", "pistolet zraszajacy", "szybkozlaczka", "wozek na waz",
            "konewka", "opryskiwacz", "sekator", "nozyce do zywoplotu", "lopata", "szpadel",
            "grabie", "motyka", "widly", "siekiera", "taczka", "kosiarka", "podkaszarka",
            "zylka tnaca", "agrowloknina", "plachta", "doniczka", "donica", "skrzynka balkonowa",
            "obrzeze trawnikowe", "palisada", "pergol", "kratka ogrodowa", "fiskars", "gardena",
            "cellfast", "bradas", "verto", "prosperplast", "kwazar", "marolex", "stiga",
        ),
    ),
    (
        "Podłoża i nawozy",
        "Uprawa roślin",
        (
            "ziemia", "podloze", "torf", "kora sosnowa", "keramzyt", "perlit", "nawoz",
            "biohumus", "kompost", "nasiona", "trawa", "mieszanka traw", "trawnik",
            "wapno ogrodnicze", "dolomit", "mikoryza", "ukorzeniacz", "preparat na chwasty",
            "preparat na slimaki", "preparat na mszyce", "chroniacy", "kronen", "substral",
            "agrecool", "agrecol", "florovit", "biopon", "target", "compo",
            "athena", "barenbrug", "vilmorin", "toraf", "w.legutko", "legutko",
        ),
    ),
    (
        "Oświetlenie LED",
        "Źródła światła i oprawy",
        (
            "zarowka", "led", "e27", "e14", "gu10", "mr16", "g9", "swietlowka", "tasma led",
            "panel led", "plafon", "halopak", "naswietlacz", "reflektor", "lampa warsztatowa",
            "lampa solarna", "kinkiet", "oprawa hermetyczna", "oprawa sufitowa", "latarka",
            "czolowka", "lampka biurkowa", "philips", "osram", "ledvance", "kanlux", "spectrum",
            "v-tac", "bemko", "orllo", "emos", "poliux", "polux",
        ),
    ),
    (
        "Elektryka",
        "Instalacje i osprzęt",
        (
            "przewod", "kabel", "ydyp", "omy", "ow", "przedluzacz", "listwa zasilajaca",
            "gniazdo", "gniazdko", "wylacznik", "lacznik", "ramka", "puszka podtynkowa",
            "rozdzielnica", "bezpiecznik", "wylacznik nadpradowy", "roznicowopradowy",
            "zlaczka", "wago", "kostka elektryczna", "tasma izolacyjna", "peszel", "korytko",
            "opaska zaciskowa", "trytytka", "bateria", "baterie", "aa", "aaa", "cr2032",
            "programator czasowy", "miernik", "probnik", "legrand", "schneider", "kontakt simon",
            "ospela", "ospel", "eaton", "hager", "nkt", "telefonika", "duracell", "energizer", "varta",
        ),
    ),
    (
        "Farby i lakiery",
        "Malowanie",
        (
            "farba", "emulsja", "lateksowa", "akrylowa", "ceramiczna", "fasadowa", "grunt",
            "gruntujaca", "emalia", "lakier", "lakierobejca", "impregnat", "olej do drewna",
            "rozcienczalnik", "rozpuszczalnik", "benzyna ekstrakcyjna", "walek malarski",
            "pedzel", "kuweta", "tasma malarska", "folia malarska", "kratka malarska",
            "kij teleskopowy", "sniezka", "dulux", "dekoral", "magnat", "beckers", "tikurilla",
            "tikkurila", "vidaron", "sadolin", "bondex", "hammerite", "jedynka", "blue dolphin",
            "hardy", "anza",
        ),
    ),
    (
        "Chemia budowlana",
        "Zaprawy i uszczelniacze",
        (
            "klej", "klej do plytek", "zaprawa", "tynk", "gladź", "gladz", "szpachla",
            "masa szpachlowa", "fuga", "silikon", "akryl", "uszczelniacz", "piana montazowa",
            "pianka", "kotwa chemiczna", "hydroizolacja", "folia w plynie", "cement",
            "wapno budowlane", "gips", "wylewka", "samopoziomujaca", "srodek gruntujacy",
            "atlas", "ceresit", "soudal", "tytan", "mapei", "knauf", "rigips", "sika",
            "bolix", "kreisel", "cekola", "cekol", "pattex", "mamut", "bostik", "den braven",
        ),
    ),
    (
        "Hydraulika",
        "Instalacje wod-kan",
        (
            "rura", "kolano", "trojnik", "mufa", "redukcja", "zawor", "zawor kulowy",
            "syfon", "wezyk", "przyłacze", "przylacze", "bateria umywalkowa", "bateria kuchenna",
            "bateria prysznicowa", "sluchawka prysznicowa", "waz prysznicowy", "deszczownica",
            "uszczelka", "tasma teflonowa", "pakuly", "odplyw", "kratka sciekowa", "pompa",
            "hydrofor", "filtr do wody", "wklad filtrujacy", "pex", "ppr", "pvc", "grohe",
            "ferro", "deante", "kfa", "armatura", "valvex", "diamond", "alcaplast", "geberit",
            "aquaphor", "dafi", "brita",
        ),
    ),
    (
        "Okucia i zamki",
        "Mocowania i zabezpieczenia",
        (
            "wkret", "wkrety", "sruba", "sruby", "nakretka", "podkladka", "gwodz", "gwozdzie",
            "kolek", "kolki rozporowe", "kotwa", "katownik ciesielski", "zlacze ciesielskie",
            "zawias", "zasuwa", "zamek", "wkladka patentowa", "klodka", "klamka", "szyld",
            "odbojnik", "samozamykacz", "lancuch", "lina", "karabinczyk", "szekla", "haczyk",
            "kolko meblowe", "prowadnica", "gerda", "lob", "yale", "abus", "klimas", "wkret-met",
            "fischer", "rawplug", "rawlplug", "domax", "gamet", "kuchinox",
        ),
    ),
    (
        "Przechowywanie",
        "Organizacja przestrzeni",
        (
            "pojemnik", "pudelko", "skrzynka narzedziowa", "organizer", "kosz", "kosz na pranie",
            "kosz na smieci", "regal", "polka", "wieszak", "haki garazowe", "walizka narzedziowa",
            "torba narzedziowa", "kuweta warsztatowa", "wiadro", "miska", "skrzynia ogrodowa",
            "pokrowiec", "curver", "keter", "qbrick", "patrol", "kis", "rotho", "metalkas",
            "branq", "keeeper",
        ),
    ),
    (
        "Sezonowe",
        "Dom i rekreacja",
        (
            "grill", "wegiel drzewny", "brykiet", "rozpalka", "ruszt", "taca do grilla",
            "parasol ogrodowy", "leżak", "lezak", "krzeslo ogrodowe", "hamak", "basen",
            "chlor do basenu", "sol drogowa", "lopata do sniegu", "skrobaczka", "odmrazacz",
            "pochodnia", "swieca na komary", "moskitiera", "wentylator", "farelka", "grzejnik",
            "znicz", "wklad do znicza", "choinka", "lampki choinkowe", "weber", "landmann",
            "actina", "intex", "bestway", "bros", "raid", "off",
        ),
    ),
)

_TAXONOMY_INDEX: list[tuple[str, str, str, tuple[str, ...]]] = []
for _cat, _sub, _keywords in TAXONOMY:
    for _kw in _keywords:
        _folded = fold(_kw).strip()
        if not _folded:
            continue
        _TAXONOMY_INDEX.append((_cat, _sub, _folded, tuple(tokens(_folded))))

ALLOWED_CATEGORIES: frozenset[str] = frozenset(cat for cat, _, _ in TAXONOMY)
CANONICAL_SUBCATEGORY: dict[str, str] = {cat: sub for cat, sub, _ in TAXONOMY}
CANONICAL_CATEGORY_BY_FOLDED: dict[str, str] = {fold(cat): cat for cat, _, _ in TAXONOMY}

LLM_BATCH_SIZE = 50

FOOD_CATEGORIES: frozenset[str] = frozenset(
    {
        "Nabiał",
        "Pieczywo",
        "Wędliny i mięso",
        "Owoce i warzywa",
        "Wody i soki",
        "Napoje gazowane",
        "Kawa i herbata",
        "Słodycze i przekąski",
        "Produkty sypkie",
        "Konserwy i sosy",
        "Mrożonki",
    }
)

NON_FOOD_CATEGORIES: frozenset[str] = frozenset(
    {
        "Chemia domowa",
        "Kosmetyki i higiena",
        "Elektronarzędzia",
        "Narzędzia ręczne",
        "Ogród i nawadnianie",
        "Podłoża i nawozy",
        "Oświetlenie LED",
        "Elektryka",
        "Farby i lakiery",
        "Chemia budowlana",
        "Hydraulika",
        "Okucia i zamki",
        "Przechowywanie",
        "Sezonowe",
    }
)

FOOD_STRONG_TERMS: frozenset[str] = frozenset(
    {
        "mleko", "maslo", "jogurt", "kefir", "maslanka", "smietana", "twarog",
        "ser", "serek", "mozzarella", "gouda", "jaja", "jajka", "chleb", "bulka",
        "bulki", "bagietka", "kajzerka", "rogal", "szynka", "kielbasa", "kabanosy",
        "parowki", "salami", "kurczak", "schab", "jablko", "jablka", "banan",
        "banany", "pomidor", "pomidory", "ogorek", "ogorki", "marchew", "ziemniaki",
        "cebula", "woda", "sok", "nektar", "cola", "pepsi", "kawa", "herbata",
        "czekolada", "baton", "ciastka", "chipsy", "maka", "cukier", "ryz",
        "kasza", "makaron", "ketchup", "musztarda", "majonez", "dzem", "miod",
        "frytki", "pierogi", "lody", "pizza",
    }
)

FOOD_STRONG_STEMS: tuple[str, ...] = (
    "mleczn", "serow", "jogurtow", "bananow", "jablkow", "chlebow", "czekoladow", "makaronow",
)

DAIRY_STRONG_TERMS: frozenset[str] = frozenset(
    {"mleko", "maslo", "jogurt", "kefir", "maslanka", "smietana", "twarog", "ser", "serek", "mozzarella", "gouda"}
)

NON_FOOD_PHRASE_EXCEPTIONS: tuple[str, ...] = (
    "filtr do wody",
    "wklad filtrujacy",
    "sol drogowa",
    "olej do drewna",
    "olej do tarasow",
    "mleczko do czyszczenia",
    "mleczko czyszczace",
    "papier do pieczenia",
    "do zmywarki",
    "do prania",
    "do wc",
    "do naczyn",
    "do szyb",
    "do podlog",
)

HARDWARE_STRONG_TERMS: frozenset[str] = frozenset(
    {
        "wiertarka", "wkretarka", "szlifierka", "mlotowiertarka", "pilarka",
        "wyrzynarka", "mlotek", "srubokret", "wkretak", "kombinerki", "sekator",
        "szpadel", "kosiarka", "nawoz", "torf", "zarowka", "plafon", "naswietlacz",
        "przewod", "kabel", "gniazdko", "bezpiecznik", "farba", "emalia", "lakier",
        "impregnat", "silikon", "zaprawa", "cement", "rura", "syfon", "zawor",
        "zamek", "klodka", "wkret", "wkrety", "sruba", "sruby", "kolek",
    }
)

CHEM_HYGIENE_STRONG_TERMS: frozenset[str] = frozenset(
    {
        "domestos", "persil", "ariel", "vizir", "lenor", "wybielacz", "odkamieniacz",
        "detergent", "szampon", "dezodorant", "antyperspirant", "mydlo",
    }
)

PET_STRONG_TERMS: frozenset[str] = frozenset(
    {"karma", "zwirek", "whiskas", "pedigree", "purina", "kitekat", "chappi"}
)

RULE_STOPWORDS: frozenset[str] = frozenset(
    {
        "szt", "opak", "opakowanie", "zestaw", "mini", "maxi", "plus", "extra",
        "classic", "klasyczny", "naturalny", "bialy", "czarny", "czerwony", "zielony",
        "duzy", "maly", "nowy", "produkt", "towar", "art", "kpl",
    }
)


@dataclass(frozen=True)
class CategorizeResult:
    category: str
    subcategory: str
    method: str
    confidence: float


def is_uncategorized(category: str | None) -> bool:
    return fold(category or "").strip() in UNCATEGORIZED_FOLDED


def load_shop_rules(conn: sqlite3.Connection, shop_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT pattern, category, subcategory, match_type, priority FROM category_rules "
        "WHERE shop_id = ? ORDER BY priority ASC, id ASC",
        (shop_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def build_shop_token_index(conn: sqlite3.Connection, shop_id: int) -> dict[str, list[tuple[set[str], str, str]]]:
    rows = conn.execute(
        "SELECT name, brand, manufacturer, category, subcategory FROM products "
        "WHERE shop_id = ? AND active = 1",
        (shop_id,),
    ).fetchall()
    by_token: dict[str, list[tuple[set[str], str, str]]] = {}
    for r in rows:
        if is_uncategorized(r["category"]):
            continue
        toks = {t for t in tokens(f"{r['name']} {r['brand']} {r['manufacturer']}") if len(t) >= 3 and not t.isdigit()}
        if not toks:
            continue
        entry = (toks, r["category"], r["subcategory"] or "")
        for t in toks:
            by_token.setdefault(t, []).append(entry)
    return by_token


def _match_rule(text_folded: str, raw_cat_folded: str, rule: dict) -> bool:
    pat = fold(rule["pattern"]).strip()
    if not pat:
        return False
    mtype = rule.get("match_type") or "contains"
    if mtype == "exact":
        return raw_cat_folded == pat or text_folded == pat
    if mtype == "prefix":
        return raw_cat_folded.startswith(pat) or text_folded.startswith(pat)
    if mtype == "regex":
        try:
            return bool(re.search(pat, text_folded))
        except re.error:
            return False
    return pat in text_folded or (raw_cat_folded and pat in raw_cat_folded)


def _match_shorthand(raw_category: str) -> tuple[str, str] | None:
    cleaned = fold(raw_category).strip()
    if not cleaned:
        return None
    if cleaned in ERP_SHORTHAND_MAP:
        return ERP_SHORTHAND_MAP[cleaned]
    compact = re.sub(r"[^a-z0-9.]+", " ", cleaned).strip()
    if compact in ERP_SHORTHAND_MAP:
        return ERP_SHORTHAND_MAP[compact]
    first = compact.split(" ")[0] if compact else ""
    if first in ERP_SHORTHAND_MAP and len(compact) <= 14:
        return ERP_SHORTHAND_MAP[first]
    return None


def _match_taxonomy(text_folded: str, text_tokens: set[str]) -> tuple[str, str, float] | None:
    scores: dict[str, float] = {}
    best_sub: dict[str, str] = {}
    for cat, sub, kw_folded, kw_toks in _TAXONOMY_INDEX:
        hit = 0.0
        if len(kw_toks) > 1:
            if kw_folded in text_folded:
                hit = 3.2
            elif all(kt in text_tokens for kt in kw_toks):
                hit = 2.6
        elif kw_toks:
            kw = kw_toks[0]
            if kw in text_tokens:
                hit = 2.4 if len(kw) >= 5 else 1.8
            elif len(kw) >= 4 and any(t.startswith(kw) for t in text_tokens):
                hit = 1.6
            elif len(kw) >= 5 and any(kw.startswith(t) and len(t) >= 5 for t in text_tokens):
                hit = 1.2
        if hit > 0:
            scores[cat] = scores.get(cat, 0.0) + hit
            if cat not in best_sub and sub:
                best_sub[cat] = sub
    if not scores:
        return None
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    top_cat, top_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = top_score - second_score
    conf = min(0.96, round(0.68 + min(top_score, 5.0) * 0.04 + min(margin, 3.0) * 0.03, 2))
    return top_cat, best_sub.get(top_cat, ""), conf


def _match_similarity(text_tokens: set[str], shop_index: dict[str, list[tuple[set[str], str, str]]]) -> tuple[str, str, float] | None:
    if not text_tokens or not shop_index:
        return None
    candidates: list[tuple[set[str], str, str]] = []
    seen_ids: set[int] = set()
    for t in text_tokens:
        for entry in shop_index.get(t, ()):
            eid = id(entry)
            if eid not in seen_ids:
                seen_ids.add(eid)
                candidates.append(entry)
    if not candidates:
        return None
    cat_scores: dict[str, float] = {}
    cat_subs: dict[str, Counter] = {}
    for ref_toks, cat, sub in candidates:
        inter = len(text_tokens & ref_toks)
        if inter == 0:
            continue
        union = len(text_tokens | ref_toks)
        jacc = inter / union
        if jacc >= 0.2:
            cat_scores[cat] = cat_scores.get(cat, 0.0) + jacc
            if sub:
                cat_subs.setdefault(cat, Counter())[sub] += 1
    if not cat_scores:
        return None
    best_cat, best_score = max(cat_scores.items(), key=lambda kv: kv[1])
    if best_score < 0.25:
        return None
    sub = cat_subs[best_cat].most_common(1)[0][0] if best_cat in cat_subs else ""
    conf = min(0.86, round(0.55 + min(best_score, 1.5) * 0.2, 2))
    return best_cat, sub, conf


def categorize_text(
    name: str,
    brand: str = "",
    manufacturer: str = "",
    raw_category: str = "",
    rules: list[dict] | None = None,
    shop_index: dict[str, list[tuple[set[str], str, str]]] | None = None,
) -> CategorizeResult:
    raw_cat_clean = (raw_category or "").strip()
    raw_cat_folded = fold(raw_cat_clean).strip()
    combined = fold(f"{name} {brand} {manufacturer} {raw_cat_clean}")
    toks = {t for t in tokens(combined) if len(t) >= 2 and not t.isdigit()}

    for rule in rules or ():
        if _match_rule(combined, raw_cat_folded, rule):
            return CategorizeResult(rule["category"], rule.get("subcategory") or "", "rules", 0.98)

    short = _match_shorthand(raw_cat_clean)
    if short is not None:
        return CategorizeResult(short[0], short[1], "rules", 0.95)

    tax = _match_taxonomy(combined, toks)
    if tax is not None:
        return CategorizeResult(tax[0], tax[1], "taxonomy", tax[2])

    if shop_index:
        sim = _match_similarity(toks, shop_index)
        if sim is not None:
            return CategorizeResult(sim[0], sim[1], "similarity", sim[2])

    if raw_cat_clean and not is_uncategorized(raw_cat_clean):
        return CategorizeResult(raw_cat_clean, "", "unchanged", 1.0)
    return CategorizeResult(UNCATEGORIZED_LABEL, "", "unchanged", 0.0)


def _extract_json_payload(raw_text: str) -> list[dict]:
    text = (raw_text or "").strip()
    if not text:
        return []
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text).strip()
    try:
        parsed = json.loads(text)
    except ValueError:
        match = re.search(r"(\[.*\]|\{.*\})", text, re.DOTALL)
        if not match:
            return []
        try:
            parsed = json.loads(match.group(1))
        except ValueError:
            return []
    if isinstance(parsed, dict):
        for key in ("items", "results", "categories", "data"):
            val = parsed.get(key)
            if isinstance(val, list):
                return [x for x in val if isinstance(x, dict)]
        return []
    if isinstance(parsed, list):
        return [x for x in parsed if isinstance(x, dict)]
    return []


def _build_llm_prompt(items: list[dict], allowed_categories: list[str]) -> str:
    payload = [
        {
            "id": it["id"],
            "name": it["name"],
            "brand": it.get("brand") or "",
            "manufacturer": it.get("manufacturer") or "",
        }
        for it in items
    ]
    cats = ", ".join(allowed_categories)
    return (
        "Classify each Polish retail product into exactly one category from the allowed list. "
        "Return ONLY a JSON array of objects with keys: id, category, subcategory, pattern. "
        "If unsure, set category to Bez kategorii.\n"
        f"Allowed categories: {cats}\n"
        f"Products: {json.dumps(payload, ensure_ascii=False)}"
    )


def call_llm_batch(
    items: list[dict],
    allowed_categories: list[str],
    settings: Settings | None = None,
) -> list[dict]:
    if not items:
        return []
    cfg = settings or get_settings()
    if not cfg.gemini_api_key and not cfg.llm_api_key:
        return []
    prompt = _build_llm_prompt(items, allowed_categories)
    try:
        with httpx.Client(timeout=20.0) as client:
            if cfg.gemini_api_key:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{cfg.gemini_model}:generateContent?key={cfg.gemini_api_key}"
                )
                body = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.0,
                        "responseMimeType": "application/json",
                    },
                }
                resp = client.post(url, json=body)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    return []
                parts = (candidates[0].get("content") or {}).get("parts") or []
                raw_text = "".join(str(p.get("text") or "") for p in parts)
                return _extract_json_payload(raw_text)

            base = (cfg.llm_base_url or "https://api.openai.com/v1").rstrip("/")
            url = f"{base}/chat/completions"
            headers = {"Authorization": f"Bearer {cfg.llm_api_key}"}
            body = {
                "model": cfg.llm_model,
                "temperature": 0.0,
                "messages": [
                    {
                        "role": "system",
                        "content": "You classify Polish retail products into a fixed taxonomy and reply only with JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
            }
            resp = client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                return []
            raw_text = str((choices[0].get("message") or {}).get("content") or "")
            return _extract_json_payload(raw_text)
    except Exception:
        return []


def verify_llm_category(
    name: str,
    suggested_category: str,
    brand: str = "",
    manufacturer: str = "",
    allowed_categories: set[str] | frozenset[str] | None = None,
) -> tuple[bool, str, str]:
    raw_cat = (suggested_category or "").strip()
    if not raw_cat or is_uncategorized(raw_cat):
        return False, "", "empty_or_uncategorized"

    if allowed_categories is None:
        canonical = CANONICAL_CATEGORY_BY_FOLDED.get(fold(raw_cat))
    else:
        allowed_map = {fold(c): c for c in allowed_categories}
        canonical = allowed_map.get(fold(raw_cat))
    if not canonical:
        return False, "", "category_not_in_taxonomy"

    combined = fold(f"{name} {brand} {manufacturer}")
    toks = set(tokens(combined))
    is_non_food_exception = any(phrase in combined for phrase in NON_FOOD_PHRASE_EXCEPTIONS)

    has_food = (not is_non_food_exception) and (
        bool(toks & FOOD_STRONG_TERMS)
        or any(t.startswith(FOOD_STRONG_STEMS) for t in toks)
    )
    has_dairy = (not is_non_food_exception) and bool(toks & DAIRY_STRONG_TERMS)
    has_hardware = bool(toks & HARDWARE_STRONG_TERMS)
    has_chem = bool(toks & CHEM_HYGIENE_STRONG_TERMS) or is_non_food_exception
    has_pet = bool(toks & PET_STRONG_TERMS)

    if has_food and canonical in NON_FOOD_CATEGORIES:
        return False, "", "food_assigned_to_non_food"
    if has_dairy and canonical not in ("Nabiał", "Słodycze i przekąski", "Mrożonki"):
        return False, "", "dairy_contradiction"
    if (has_hardware or has_chem) and canonical in FOOD_CATEGORIES:
        return False, "", "non_food_assigned_to_food"
    if has_pet and canonical in FOOD_CATEGORIES:
        return False, "", "pet_assigned_to_human_food"

    return True, canonical, "ok"


def _derive_rule_pattern(name: str, brand: str = "", suggested_pattern: str = "") -> str:
    combined = fold(f"{name} {brand}")
    cand = fold(suggested_pattern).strip()
    if 3 <= len(cand) <= 32 and cand in combined and not cand.isdigit() and cand not in RULE_STOPWORDS:
        return cand
    bfold = fold(brand).strip()
    if 3 <= len(bfold) <= 32 and not bfold.isdigit() and bfold not in RULE_STOPWORDS:
        return bfold
    name_toks = [
        t for t in tokens(name) if len(t) >= 4 and not any(ch.isdigit() for ch in t) and t not in RULE_STOPWORDS
    ]
    if name_toks:
        return max(name_toks, key=len)
    return ""


def auto_categorize_shop(
    conn: sqlite3.Connection,
    shop_ids: int | list[int],
    dry_run: bool = False,
    only_uncategorized: bool = True,
    settings: Settings | None = None,
) -> dict:
    sids = db.normalize_shop_ids(shop_ids)
    ph, params = db.in_clause(sids)
    rules_by_shop = {sid: load_shop_rules(conn, sid) for sid in sids}
    index_by_shop = {sid: build_shop_token_index(conn, sid) for sid in sids}
    rows = conn.execute(
        f"SELECT id, shop_id, name, brand, manufacturer, category, subcategory FROM products "
        f"WHERE shop_id IN ({ph}) AND active = 1 ORDER BY id",
        params,
    ).fetchall()

    method_counts = {"rules": 0, "taxonomy": 0, "similarity": 0, "llm_verified": 0}
    breakdown_counter: Counter = Counter()
    samples: list[dict] = []
    updates: list[tuple[str, str, str, int]] = []
    learned_rules: list[tuple[int, str, str, str]] = []
    unmatched: list[sqlite3.Row] = []
    unchanged = 0
    verified_llm_count = 0
    rejected_llm_count = 0
    stamp = db.now_iso()

    for r in rows:
        old_cat = r["category"] or UNCATEGORIZED_LABEL
        if only_uncategorized and not is_uncategorized(old_cat):
            unchanged += 1
            continue
        raw_cat = "" if is_uncategorized(old_cat) else old_cat
        res = categorize_text(
            r["name"],
            brand=r["brand"] or "",
            manufacturer=r["manufacturer"] or "",
            raw_category=raw_cat,
            rules=rules_by_shop.get(r["shop_id"], []),
            shop_index=index_by_shop.get(r["shop_id"], {}),
        )
        if res.method == "unchanged" or res.category == old_cat or is_uncategorized(res.category):
            unmatched.append(r)
            continue
        method_counts[res.method] = method_counts.get(res.method, 0) + 1
        breakdown_counter[res.category] += 1
        new_sub = res.subcategory or r["subcategory"] or ""
        updates.append((res.category, new_sub, stamp, r["id"]))
        if len(samples) < 25:
            samples.append(
                {
                    "product_id": r["id"],
                    "name": r["name"],
                    "old_category": old_cat,
                    "new_category": res.category,
                    "method": res.method,
                    "confidence": res.confidence,
                }
            )

    if unmatched:
        allowed_list = sorted(ALLOWED_CATEGORIES)
        unmatched_by_id = {int(r["id"]): r for r in unmatched}
        suggestions_by_id: dict[int, dict] = {}
        for start in range(0, len(unmatched), LLM_BATCH_SIZE):
            batch_rows = unmatched[start : start + LLM_BATCH_SIZE]
            batch_payload = [
                {
                    "id": int(r["id"]),
                    "name": r["name"],
                    "brand": r["brand"] or "",
                    "manufacturer": r["manufacturer"] or "",
                }
                for r in batch_rows
            ]
            batch_out = call_llm_batch(batch_payload, allowed_list, settings=settings)
            for item in batch_out:
                try:
                    pid = int(item.get("id"))
                except (TypeError, ValueError):
                    continue
                if pid in unmatched_by_id:
                    suggestions_by_id[pid] = item

        for r in unmatched:
            pid = int(r["id"])
            old_cat = r["category"] or UNCATEGORIZED_LABEL
            suggestion = suggestions_by_id.get(pid)
            if suggestion is None:
                unchanged += 1
                continue
            ok, canonical_cat, _reason = verify_llm_category(
                r["name"],
                str(suggestion.get("category") or ""),
                brand=r["brand"] or "",
                manufacturer=r["manufacturer"] or "",
            )
            if not ok or canonical_cat == old_cat:
                rejected_llm_count += 1
                unchanged += 1
                continue
            verified_llm_count += 1
            method_counts["llm_verified"] += 1
            breakdown_counter[canonical_cat] += 1
            sub = str(suggestion.get("subcategory") or "").strip() or CANONICAL_SUBCATEGORY.get(canonical_cat, "") or (r["subcategory"] or "")
            updates.append((canonical_cat, sub, stamp, pid))
            pat = _derive_rule_pattern(r["name"], r["brand"] or "", str(suggestion.get("pattern") or ""))
            if pat:
                learned_rules.append((int(r["shop_id"]), pat, canonical_cat, sub))
            if len(samples) < 25:
                samples.append(
                    {
                        "product_id": pid,
                        "name": r["name"],
                        "old_category": old_cat,
                        "new_category": canonical_cat,
                        "method": "llm_verified",
                        "confidence": 0.9,
                    }
                )

    if not dry_run and updates:
        with db.transaction(conn):
            conn.executemany(
                "UPDATE products SET category = ?, subcategory = ?, updated_at = ? WHERE id = ?",
                updates,
            )
            for r_shop_id, pat, cat, sub in learned_rules:
                conn.execute(
                    "INSERT INTO category_rules (shop_id, pattern, category, subcategory, match_type, priority, created_at) "
                    "VALUES (?, ?, ?, ?, 'contains', 120, ?) "
                    "ON CONFLICT(shop_id, pattern, match_type) DO UPDATE SET "
                    "category = excluded.category, subcategory = excluded.subcategory",
                    (r_shop_id, pat, cat, sub, stamp),
                )
            db.enqueue_event(
                conn,
                sids[0],
                "products.auto_categorized",
                f"Skategoryzowano automatycznie {len(updates)} produktów",
                {
                    "categorized_count": len(updates),
                    "verified_llm_count": verified_llm_count,
                    "rejected_llm_count": rejected_llm_count,
                    "method_counts": method_counts,
                },
            )

    return {
        "categorized_count": len(updates),
        "unchanged_count": unchanged,
        "verified_llm_count": verified_llm_count,
        "rejected_llm_count": rejected_llm_count,
        "method_counts": method_counts,
        "breakdown": [{"category": cat, "count": cnt} for cat, cnt in breakdown_counter.most_common()],
        "samples": samples,
    }
