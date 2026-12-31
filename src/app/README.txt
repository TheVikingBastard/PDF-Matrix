PDF MATRIX 3.14    /    Win98 Reborn    /    Windows x64
=========================================================
Polski czytnik i edytor PDF. Dokumenty są przetwarzane lokalnie.
PDF Matrix powstał w przypływie inspiracji i nostalgii za Windows 98.
Program stworzył Artur Bogacz z pomocą ChatGPT.

Instalacja
1. Uruchom PDF_Matrix_3.14_Setup_x64_R4.exe. Wybierz „Dla wszystkich
   użytkowników”, aby zainstalować w Program Files i zatwierdź prośbę
   Windows o zgodę administratora. Opcja „Tylko dla mnie” instaluje
   w profilu bieżącego użytkownika bez podwyższania uprawnień.
   W obu trybach możesz wybrać inny pusty folder z prawem zapisu.
2. Uruchamiaj go z menu Start albo przez PDFMatrix.exe w tym folderze.
3. Aby zmienić domyślny czytnik, wybierz Plik > Aplikacje domyślne Windows,
   wyszukaj .pdf i wskaż PDF Matrix 3.14. Ikoną dokumentów jest zielona
   kartka PDF, a ikoną programu monitor z zieloną literą M.

Zmiana wydania i odinstalowywanie
• Zamknij poprzedni deinstalator i uruchom R4 zwykłym dwuklikiem.
  Jeśli program jest już zainstalowany, instalator sprawdzi, czy jego
  pliki są używane. Nie zamyka procesów ani nie zapisuje dokumentów.
• Jeśli pojawi się pytanie o uruchomienie deinstalatora, potwierdź.
  Po usunięciu poprzedniej wersji uruchom R4 ponownie.
• Jeśli pierwszą wersję zainstalowano jako administrator w Program Files,
  przy odmowie dostępu uruchom oryginalny Uninstall.exe z tego folderu
  jako administrator na tym samym koncie.
• Odinstalowanie R4 jest dostępne w Ustawieniach Windows w Aplikacjach.

Start
• Na ekranie startowym wybierz „Otwórz PDF…” lub „Połącz pliki…”.
• Dwuklik w skojarzony PDF otwiera go bezpośrednio. Ctrl+W zamyka
  dokument i przywraca ekran startowy. Ctrl+O otwiera kolejny plik.
• Zieleń interfejsu nie zmienia kolorów stron ani eksportu.

Wybór plików
• Kliknij „Mój komputer” nad listą albo naciśnij Alt+Home, aby wyświetlić
  dyski. Kliknięcie nazwy w drzewku po lewej lub dwuklik na liście
  po prawej otwiera dysk. F5 odświeża listę podłączonych dysków.
• W drzewku kliknij nazwę, żeby przejść do folderu. Plus i minus
  rozwijają i zwijają gałąź bez zmiany zawartości prawego panelu.
  Szerokość paneli zmienisz, przeciągając pionowy podział między nimi.
• Alt+Left wraca do poprzedniego widoku. Alt+Up otwiera folder
  nadrzędny, a z katalogu głównego dysku przechodzi do „Mój komputer”.
• W oknie „Dodaj pliki…” użyj Ctrl lub Shift, aby wybrać kilka plików.
  Ctrl+A zaznacza wszystkie pliki widoczne po zastosowaniu filtra.
  Przyciski nad listą pozwalają wrócić, przejść wyżej i utworzyć folder.
  Kliknij nagłówek kolumny, żeby zmienić sortowanie.
• Strzałka przy ścieżce rozwija listę dysków, skrótów i folderów
  nadrzędnych. Można także wkleić ścieżkę i nacisnąć Enter.
  Backspace na liście przenosi o poziom wyżej, F5 odświeża zawartość.

Zaznaczanie i oznaczanie tekstu w dokumencie
1. Wyłącz maszynę do pisania. Przeciągnij po tekście albo kliknij
   dwukrotnie słowo. Ctrl+A na stronie zaznacza cały jej tekst.
   Ctrl+C albo „Kopiuj” umieszcza zaznaczenie w schowku.
2. Kliknij prawym przyciskiem myszy albo użyj ikon na drugim pasku.
   U podkreśla, A zmienia wygląd liter, zakreślacz dodaje kolorowe tło.
   Kliknięcie strzałki rozwija paletę 40 kolorów. „Więcej kolorów…”
   pozwala wybrać odcień myszą, wpisać wartości RGB lub kod #RRGGBB.
3. Po zmianie zostaje przerywany obrys. Można dodać następne oznaczenie
   albo zmienić kolor pierwszego. Kliknij poza zaznaczeniem lub naciśnij
   Esc, by usunąć obrys. Ctrl+Z cofa zmianę do czasu zapisania pliku.
   Ctrl+S zapisuje zmiany. Zwykłe zaznaczanie i kopiowanie nie edytuje PDF-u.
4. Podkreślenie i zakreślenie oryginalnego tekstu są adnotacjami PDF.
   Kolor liter to wektorowa nakładka dopasowana do ich kształtu.
   Niektóre dokumenty i nietypowe kroje nie pozwalają dopasować liter.
   Tekst pod spodem nadal można kopiować. Zmiana koloru nie służy
   do anonimizacji i nie musi przenieść się do edytowalnego DOCX.
5. Zaznaczanie działa w obrębie jednej strony z warstwą tekstową.
   Przy wielu kolumnach kolejność kopiowania może zależeć od budowy
   dokumentu. Zaznaczenie w zielonym kolorze nie zmienia PDF-u.
   Przeciąganie możesz zacząć obok wiersza, także od prawej strony.

Tekst ze zdjęć i skanów
• Po chwili na stronie ze skanem uruchomi się lokalny OCR po polsku
  i angielsku. Możesz już przeciągnąć myszą i nacisnąć Ctrl+C.
  Wynik pojawi się po rozpoznaniu. Esc anuluje oczekujące zaznaczenie.
  Zmiana strony przerywa pracę w tle dla poprzedniego skanu.
  Możesz też wybrać Dokument > Rozpoznaj tekst
  na stronie (OCR), np. jeśli oprócz zdjęcia widać numer strony w PDF.
  Ta opcja zaznacza cały rozpoznany tekst. Ctrl+C kopiuje go do schowka.
• Odczyt jest tymczasowy. Nie nadpisuje pliku, nie tworzy kopii i nie
  dodaje do PDF-u trwałej warstwy tekstowej. Zakreślenie i podkreślenie
  to osobne zmiany w PDF-ie. Koloru liter na zdjęciu nie można zmienić.
• Sprawdź odczyt nazw, dat i liczb. Modele służą do czytania druku.
  Pismo odręczne, krzywe lub nieostre zdjęcia mogą nie zostać odczytane.
• Modele pol i eng z https://github.com/tesseract-ocr/tessdata_fast
  są dołączone w assets/tessdata na licencji Apache 2.0 (plik LICENSE).

Wyodrębnianie stron
• Na starcie zaznaczona jest bieżąca strona. Kliknięcie miniatury dodaje
  lub usuwa stronę z wyboru. Granatowe tło i ptaszek oznaczają wybór.
• Shift z kliknięciem dodaje zakres od poprzedniego kliknięcia.
  „Wszystkie” lub Ctrl+A na miniaturach zaznacza cały PDF.
  „Wyczyść” usuwa zaznaczenie. Użyj strzałek i spacji do obsługi klawiaturą.
• Pole „Strony” pozwala wpisać własną kolejność, na przykład 4, 1-2.
  Miniatury i licznik odzwierciedlają zakres. Domyślna kolejność przy
  wybieraniu myszą odpowiada kolejności stron dokumentu.
• Prawy przycisk myszy (PPM) otwiera dodatkowy podgląd bez zmiany wyboru.
  Użyj przycisków + i − do powiększania i strzałek do zmiany strony.
  Esc zamyka podgląd. Miniatury uwzględniają wpisy z maszyny do pisania.

Łączenie i układanie stron
1. Wybierz „Połącz” i „Dodaj pliki…”. Możesz zaznaczyć wiele PDF-ów
   i obrazów. Wszystkie strony są wstępnie wybrane. Program czyta pliki
   z dysku, więc wcześniej zapisz wpisy, które mają trafić do wyniku.
2. Przeciągaj pliki na liście po lewej. Czerwona kreska wskazuje miejsce
   wstawienia. Możesz też użyć przycisków „W górę” i „W dół”.
3. Kliknij plik po lewej. W widoku „Wybierz strony” klikaj miniatury,
   by pominąć lub przywrócić strony. Granatowe tło i ptaszek oznaczają
   wybrane strony. „Wyczyść” i „Wszystkie” dotyczą tylko tego pliku.
   Shift z kliknięciem dodaje zakres. PPM powiększa stronę.
4. W „Wyniku” zobaczysz wszystkie wybrane strony. Przeciągnij miniaturę
   na inne miejsce, także między strony innego pliku. Żółta kreska
   pokazuje, gdzie trafi strona. Możesz też przesuwać ją przyciskami
   ze strzałkami. „Usuń stronę” wyklucza ją tylko z wyniku.
   Późniejsze przeciągnięcie całego pliku zbiera jego strony w jeden blok.
5. „Zapisz PDF…” zapisuje wynik w widocznej kolejności. Wybierz nazwę
   inną niż nazwy plików źródłowych. Oryginały pozostają bez zmian.

PDF z obrazów
• Użyj „Połącz” i „Dodaj pliki…” albo Plik > Utwórz PDF z obrazów.
  Wystarczy jeden obraz.
• Formaty PNG, JPG/JPEG, JFIF, BMP, WebP, GIF oraz TIFF. Przy animacji
  używana jest pierwsza klatka, a przy TIFF-ie wszystkie strony.
• Każdy obraz trafia na osobną stronę A4 z zachowaniem proporcji, bez
  kadrowania. Pion lub poziom dobierany jest automatycznie. Przezroczyste
  miejsca mają białe tło. Limit wynosi 80 mln pikseli na obraz.

Podpisy elektroniczne i Profil Zaufany
Po otwarciu PDF-u sprawdź komunikat na dole po prawej. Kliknij go albo
wybierz Dokument > Podpisy elektroniczne. Wynik dotyczy otwartej wersji
pliku. Po zmianie dokumentu w innym programie otwórz go ponownie.

• Po wykryciu podpisu, znacznika czasu albo niejednoznacznego wyniku
  wybierz „Tylko odczyt” lub „Edytuj oryginał”. Zamknięcie pytania
  pozostawia tryb odczytu. Kliknięcie statusu podpisu albo włączenie
  maszyny do pisania pozwala później zmienić decyzję.
• „Edytuj oryginał” działa do ponownego otwarcia dokumentu. Sam wybór
  niczego nie zapisuje. Ctrl+S zapisuje w tym samym pliku. Zmiany mogą
  unieważnić podpis. Nie powstaje stała kopia zapasowa.
• Przy podpisach czytnik próbuje dopisać nową wersję do PDF-u. Wcześniejszy
  podpis nie obejmuje dopisanych zmian. Dodatkowe dane za rozpoznanym
  zakresem podpisu są sygnalizowane w pasku stanu. Jeżeli dokument wymaga
  pełnego przepisania, czytnik pyta przed taką operacją.
• Wyodrębnianie i łączenie tworzą osobne dokumenty. Podpisy oryginałów
  nie obejmują nowego dokumentu. Po zmianach sprawdź wynik na GOV.pl
  i w razie potrzeby podpisz gotowy dokument ponownie.
• Puste pole podpisu nie oznacza złożenia podpisu. Jeśli czytnik wykrył
  wyłącznie puste pola, można wypełniać dokument przed podpisaniem.
• Wykrywanie jest lokalne i dotyczy struktur podpisu osadzonych w PDF.
  Nietypowe pliki mogą zostać błędnie rozpoznane. Program nie weryfikuje
  podpisu, certyfikatu, osoby podpisującej ani rodzaju późniejszych zmian.
  Nie wykryje podpisu przechowywanego wyłącznie w zewnętrznym pliku.
• Najpierw wypełnij, połącz i zapisz ostateczny PDF. Potem podpisz go
  na GOV.pl i zachowaj pobrany plik. Przy sprawdzaniu użyj właśnie tego
  pliku, również gdy usługa zwróciła XML. Wybierz „Sprawdź, kto podpisał”
  i sprawdź, czy wymagane podpisy mają status „Ważny”.
  Przycisk „Otwórz GOV.pl” otwiera stronę. Sam wybierasz plik w serwisie.
  https://www.gov.pl/web/gov/podpisz-dokument-elektronicznie-wykorzystaj-podpis-zaufany

Eksport z menu Plik lub przyciskami Word i PNG
Eksport obejmuje również bieżące wpisy. Wybierz wszystkie strony, bieżącą
lub zakres, np. 1, 3-5. Wynik nie przenosi podpisu elektronicznego,
nawet jeśli na obrazie widać graficzną pieczątkę. Zachowaj oryginał.

Word (.docx) — tekst z PDF-u można edytować. Sprawdź kolejność wierszy,
kolumny, tabele, obrazy i polskie litery przed użyciem. Konwersja odtwarza
prosty układ na A4, nie odtwarza wszystkich elementów, np. linii, pól
interaktywnych i rysunków wektorowych. Strony bez tekstu stają się obrazami.
Aby zachować wygląd, wybierz „Całe strony jako obrazy”. „Tekst + OCR”
zamienia strony bez tekstu na edytowalne akapity, bez grafiki skanu.
Jeśli OCR nie znajdzie tekstu, do dokumentu trafi obraz strony.
Wybierz nową nazwę pliku.

PNG — wybierz 96, 150, 200 lub 300 DPI. Domyślna wartość to 150 DPI.
W oknie wyboru folderu pojedyncze kliknięcie wskazuje katalog, a dwuklik
otwiera jego zawartość. Możesz też wkleić ścieżkę i nacisnąć Enter.
Klawisz Backspace na liście przenosi o poziom wyżej. Po udanym eksporcie
czytnik zapamięta folder do końca sesji.
W wybranym folderze powstaje nowy katalog z osobnym plikiem dla każdej
strony. Numer w nazwie odpowiada numerowi strony źródłowej.
Anulowanie działa między stronami. Przetwarzanie odbywa się lokalnie.

Maszyna do pisania
1. Włącz „Maszynę do pisania”. Kliknij tuż nad linią formularza, żeby
   ustawić linię pisma. Możesz też narysować prostokąt, trzymając lewy
   przycisk myszy. Wtedy wpis rozpocznie się w górnej części ramki.
2. Wpisz „Artur” lub „Wrocław”. Enter wstawia nowy wiersz. Ctrl+Enter,
   Tab albo kliknięcie na stronie poza polem kończy edycję.
   Esc anuluje bieżącą edycję. Puste pole nie usuwa starego wpisu.
3. Przeciągnij jeden z ośmiu kwadratów na obwodzie pola. Tekst zawija się
   do szerokości ramki. Wysokość rośnie automatycznie, żeby zmieścić
   wszystkie wiersze. Zawężenie pola nie zmniejsza wielkości liter.
4. Kliknij zatwierdzony wpis. Zmień czcionkę, rozmiar (5–96 pkt),
   pogrubienie B, kursywę I, podkreślenie U, kolor lub wyrównanie.
   Po ręcznym wpisaniu rozmiaru naciśnij Enter. Format dotyczy całego
   pola. Rozwiń listę na pasku lub wpisz początek nazwy czcionki
   i naciśnij Enter. Pierwsze otwarcie może chwilę potrwać.
   Litery, podkreślenie i tło tekstu mogą mieć trzy różne kolory.
   Kliknięcie U lub zakreślacza włącza lub wyłącza efekt. Wyrównanie
   wybierasz ikonami z liniami. Pełny efekt widać po zatwierdzeniu.
   Program szuka rodzin TTF, OTF, TTC i OTC zainstalowanych dla systemu
   i użytkownika. Pomija m.in. fonty bitmapowe, kolorowe oraz z blokadą
   osadzania. Przyciski B i I działają dla dostępnych odmian. Jeśli
   brakuje polskich znaków, wybierz inny krój i sprawdź tekst na stronie.
5. Przeciągnij zatwierdzony wpis, aby zmienić jego położenie. Dwuklik
   pozwala ponownie pisać. Delete usuwa zaznaczony wpis poza edycją.
   Ctrl+Z cofa pisanie w polu albo ostatnią operację na polach.
6. Sprawdź podgląd po zatwierdzeniu. Podczas pisania pod polem jest
   tymczasowe tło, a systemowe łamanie wierszy może się nieco różnić.
   Po zatwierdzeniu czytnik rysuje tekst tym samym silnikiem co przy
   zapisie. Tymczasowa ramka i uchwyty nie są drukowane.

Zapisywanie dokumentów
• „Zapisz” (Ctrl+S) zapisuje otwarty PDF pod tą samą nazwą, również
  w przypadku zwykłego PDF-u bez podpisu. Bez zmian plik nie jest nadpisywany.
• „Zapisz jako…” (Ctrl+Shift+S) pozwala wybrać inną nazwę i otwiera
  zapisaną wersję. Aby zachować pierwotny plik, użyj tej opcji przed Ctrl+S.
• Przed zastąpieniem oryginału czytnik porównuje zawartość na dysku
  z otwartą wersją. Jeśli dokument się zmienił, możesz wybrać inną nazwę
  lub wrócić do edycji. Pliki robocze są usuwane po zakończeniu zapisu.
• Po zapisie wpisy stają się częścią strony i nie można już przesuwać
  ich jak osobnych pól.
  Po edycji w innym programie ponownie otwórz plik w czytniku.

Ctrl+O otwiera plik. Możesz też przeciągnąć plik PDF
na skrót PDF Matrix. PgUp / PgDn zmieniają strony. Ctrl + kółko zmienia zoom.
Ctrl+F przeszukuje treść zapisaną w dokumencie, F3 przechodzi do następnej
strony z dopasowaniem. Uwzględnia też ostatnie 32 strony rozpoznane
w pamięci. Aby przeszukać skan, najpierw uruchom na nim OCR.

Zakres funkcji
PDF Matrix działa samodzielnie i korzysta z silnika PyMuPDF.
Nie obsługuje drukowania, zaszyfrowanych plików ani bezpośredniej edycji
oryginalnego tekstu. Do tych czynności użyj innego narzędzia. Łączenie i
wydzielanie stron może zmienić strukturę zakładek, pól lub odsyłaczy.
Zachowaj oryginały. Duże pliki są przetwarzane w pamięci
i mogą chwilowo zatrzymać odświeżanie okna. 

Odinstalowanie
Wybierz Ustawienia > Aplikacje > Zainstalowane aplikacje > PDF Matrix 3.14
i kliknij Odinstaluj. Wcześniej zamknij wszystkie okna czytnika.
Program usuwa własne skróty, rejestrację i pliki z listy instalacji.
Nie usuwa dokumentów użytkownika ani środowiska wersji 0.8.
Jeśli był domyślną aplikacją dla PDF, wybierz inny czytnik w Windows.
Przed ponowną instalacją odinstaluj poprzednie wydanie PDF Matrix.

© 2026 Artur Bogacz. Program udostępniany bez gwarancji.
Licencja GNU AGPL v3 lub nowsza. Pełny tekst w pliku LICENSE.txt.
Kod programu jest w folderze app. Źródła instalatora, opis budowy oraz
źródła PyMuPDF i MuPDF znajdziesz w folderze Source obok folderu app.
