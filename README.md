<p align="center">
  <img src="src/app/assets/header.png" width="600" alt="PDF Matrix 3.14">
</p>

# PDF Matrix 3.14

Polski czytnik i edytor PDF dla Windows x64 z interfejsem inspirowanym Windows 98. Powstał w przypływie inspiracji i nostalgii za czasami, kiedy przyciski wyglądały jak przyciski.

**[Pobierz PDF Matrix 3.14 R4 dla Windows x64](https://github.com/TheVikingBastard/PDF-Matrix/releases/download/v3.14-r4/PDF_Matrix_3.14_Setup_x64_R4.exe)** · [Instrukcja obsługi](src/app/README.txt) · [Licencja](LICENSE)

## Co potrafi

- **Połącz** pozwala ułożyć nowy dokument z wybranych stron kilku PDF-ów i obrazów. Przeciągnij miniatury, żeby zmienić kolejność.
- **Wyodrębnij** zapisuje wybrane strony do osobnego pliku.
- **Maszyna do pisania** pomaga wypełniać formularze. Możesz wybrać czcionkę, kolor i wyrównanie.
- **OCR** rozpoznaje drukowany tekst po polsku i angielsku. Na skanie możesz zaznaczyć fragment i skopiować go przez Ctrl+C.
- **Oznaczenia i eksport** pozwalają zakreślać i podkreślać tekst oraz zapisywać materiały do DOCX i PNG.

Dokumenty i skany są przetwarzane lokalnie. OCR działa w pamięci, więc oryginalny skan pozostaje bez zmian. Zawsze sprawdź odczytane liczby i nazwiska. Jeśli PDF ma podpis elektroniczny, zachowaj oryginał. Edycja może wpłynąć na ważność podpisu.

## Instalacja

1. Pobierz instalator z [wydania 3.14 R4](https://github.com/TheVikingBastard/PDF-Matrix/releases/tag/v3.14-r4) i uruchom go dwuklikiem. Jeśli masz starszą wersję, zapisz dokumenty i zamknij program. Instalator sprawdzi, czy pliki są używane, i zaproponuje odinstalowanie poprzedniej wersji. Po jej usunięciu uruchom instalator R4 ponownie.
2. Wybierz **Dla wszystkich użytkowników** i zatwierdź zgodę administratora, aby zainstalować w Program Files. Opcja **Tylko dla mnie** instaluje w profilu użytkownika bez podwyższania uprawnień.
3. Wybierz pusty lub nowy folder i kliknij **Zainstaluj**. Program znajdziesz w menu Start.

Instalator zawiera środowisko wykonawcze i oba modele OCR. Instalacja działa offline. Domyślny czytnik PDF wybierasz samodzielnie w Windows.

Instalator R4 nie ma podpisu cyfrowego. SmartScreen może pokazać komunikat o nieznanym wydawcy. Przed uruchomieniem sprawdź źródło pliku oraz jego sumę SHA-256 w opisie wydania.

## Uruchomienie ze źródeł

Na Windows użyj Pythona 3.13 x64 z Tcl/Tk. W katalogu repozytorium uruchom w PowerShellu kolejno

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\pythonw.exe src\app\reader.py
~~~

Testy aplikacji uruchomisz poleceniem

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s src\app
~~~

[Instrukcja budowania instalatora](BUILD.txt) opisuje odtworzenie wydania na Linuksie z plików instalacji. W repozytorium znajdziesz też źródła programu startowego i skrypty NSIS. Zależności binarne do budowania są wymienione w [SHA256.txt](SHA256.txt).

## Autor i licencja

PDF Matrix stworzył **Artur Bogacz** z pomocą ChatGPT w ramach projektu **Win98 Reborn**.

Kod programu jest dostępny na [GNU AGPL v3 lub nowszej](LICENSE). Program korzysta z PyMuPDF, MuPDF, Pillow i fontTools. [Modele Tesseract](src/app/assets/tessdata/NOTICE.txt) są udostępniane na licencji Apache 2.0. Program jest udostępniany bez gwarancji.
