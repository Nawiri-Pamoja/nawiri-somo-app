<!-- Copy of the design system "Nawiri Pamoja" (claude.ai artifact, version 1796342144-20e0, 4 Dec 2026).
     The design system is the source: change things there, then copy them here again (ask Claude: "sync the design system").
     Do not edit this copy by hand. -->

> **For agents and developers (English summary).** This folder is a copy of the Nawiri Pamoja design system (in German below).
> - `tokens.json`: the colour list, type, spacing, radius and press edges. **This is the source for values.**
> - `tokens.css`: **generated here** from `tokens.json` by `python3 tools/design_tokens.py` (a test checks it is up to date).
>   Never copy `tokens.css` or `api/tokens.md` from the design system: those derived files there do not always update.
>   It has no `@font-face`: the app must embed its own fonts (offline, one file).
> - `logo/np-mark.svg`: the logo mark (book, person, seedling), 152 × 152.
> - `icons/`: our own icons, once they are designed (see `icons/README.md`).
> - **Rules that matter for the app:**
>   - every control understandable without reading (icon + colour + sound);
>   - targets at least 56 px; one main thing per screen;
>   - mistakes never punished;
>   - motion short, with `prefers-reduced-motion` respected;
>   - everything offline, no libraries.
> - **Missing icon? Do not improvise.** Open a GitHub issue with the label `design`: what it shows, where it appears (screen, word id),
>   which emoji is there today, and whether it is a control icon or a picture icon.
> - **Look & feel of the app is a proposal (v1).** Changes to the app's look go through issues labelled `design`.
> - **Syncing** (for Claude): copy `project/README.md` → `DESIGN.md` (this header on top), `project/tokens.json` → `tokens.json`, logos and icons;
>   then run `tools/design_tokens.py`. Check that `tokens.json` holds the logo colours (e.g. `brand-blue` #1c75b8).

# Nawiri Pamoja

Das Design System von **Nawiri Pamoja e.V.** (Berlin) und seiner Lern-App **Somo** für Luo-Kinder in Boro, Siaya County, Kenia. Hier stehen Farben, Schriften, Formen, Logos, Icons und Bewegung: die Vorgabe, nach der Website, App, Logos, Icons und Animationen gestaltet werden.

**Quellen:** die Logo-Dateien der Designerin (Nawiri Pamoja und Dongruok Kanyakla, mit dem Übersichtsblatt „Logo Variations“) und die Website [nawiri-pamoja.org](https://nawiri-pamoja.org/). Die App [nawiri-somo-app](https://github.com/Nawiri-Pamoja/nawiri-somo-app) wurde ohne Design-Vorgabe gebaut. Von ihr übernimmt dieses System nur Aufbau und Abläufe, nicht die Optik. **Look & Feel der App ist ein Vorschlag (v1)** und wird an echten Bildschirmen weiterentwickelt.

## Haltung und Sprache

- **Warm, persönlich, gemeinsam.** *Pamoja* heißt „gemeinsam“, *nawiri* „gedeihen“. Die Tagline: **Growing Together • Thriving Together**.
- **Mehrsprachig von Anfang an.** Website: Deutsch und Englisch nebeneinander, dazu Swahili und Dholuo. App: zuerst Dholuo lesen und schreiben, dann Englisch.
- **Ehrlich und mit einem Augenzwinkern.** Die Website erzählt offen, dass der Verein neu ist, und spielt mit Sprache („Cathy sät Wissen“).

## Logo

Das Zeichen vereint **Buch, Mensch und Keimling**: Ein aufgeschlagenes Buch, dessen Seiten wie erhobene Arme wirken, mit einem Kopf darüber; aus dem Buch wächst eine Pflanze mit zwei Blättern. Die Bänder laufen in vier Farben: oben `brand-blue`, an den Seiten `brand-orange`, unten `brand-leaf` und `brand-green`. Nawiri Pamoja und die Partner-CBO **Dongruok Kanyakla** teilen dieses Zeichen. Die Wortmarke steht in **Milkyway** (Großbuchstaben), die Tagline in **Nunito**.

**Dateien**
- *NP Logo*: `Nawiri Pamoja Logo.svg` (Zeichen, Strich, Wortmarke, Tagline) und `Nawiri Pamoja Zeichen.svg` (nur das Zeichen, quadratisch: für App-Icon, Favicon, Avatar). Beide sind Vektoren aus der Datei der Designerin. Die Farben stehen direkt an den Formen; ein `<style>`-Block würde beim Hochladen verloren gehen.
- *DK Logo*: alle Varianten für Dongruok Kanyakla als PNG, JPG und PDF. *Logo Variations.pdf* ist das Übersichtsblatt.

**Varianten** (nach dem Blatt der Designerin): Primary horizontal (Zeichen | Wortmarke), Stacked (Zeichen über Wortmarke), Icon only, Word mark. Einfarbig: **schwarz auf weiß**, **weiß auf `brand-blue`**, **weiß auf `brand-orange`**.

Regeln:
- Farbbänder nie umfärben, umsortieren oder mit Verläufen füllen. Passen die vier Farben nicht, eine einfarbige Variante nehmen.
- Auf Fotos nur einfarbig weiß, und nur auf ruhigen Bildstellen.
- Rundherum mindestens die Höhe des Kopf-Kreises frei lassen. **Vorschlag**
- Das Zeichen nicht unter 24px. Für 16px-Favicons den Kopf und die Blätter vereinfachen. **Vorschlag**

## Farben

**Markenfarben**, exakt aus der Logo-SVG: `brand-blue` #1c75b8, `brand-orange` #f89c36, `brand-leaf` #2bb454, `brand-green` #129e49. Die hellen Flächen `tint-green` und `tint-blue` stammen aus dem Übersichtsblatt der Designerin.

**Jede Farbe hat in der App eine Aufgabe** (Vorschlag). So lernen Kinder die Bedienung über die Farbe, ohne lesen zu können:

| Farbe | bedeutet | Beispiele |
| --- | --- | --- |
| Blau (`brand-blue`, `blue-deep`, `tint-blue`) | **Wo bin ich, wohin gehe ich** | Kopfleiste, Navigation, Auswahl, Englisch |
| Grün (`green`, `green-deep`, `tint-green`) | **Weiter, geschafft, richtig** | Weiter-Button, erledigte Schritte, Fortschritt |
| Orange (`brand-orange`, `orange-deep`, `tint-orange`) | **Jetzt, hier, Belohnung** | aktueller Schritt, „Los!“, Sterne, Sonne |
| Clay (`clay`, `tint-clay`) | **Dholuo** | Dholuo-Wörter, Dholuo-Sprechbutton |
| Rot (`bad`, `tint-bad`) | **nochmal versuchen** | Rand und Schütteln bei falscher Antwort, nie ganze Flächen |

Grund ist immer `surface` (warmes Off-White wie die Website), Karten sind weiß, Text ist `ink`, nie reines Schwarz.

**Lesbarkeit** (WCAG AA): Weißer Text nur auf `green`, `brand-blue`, `blue-deep`, `bad`. Auf `brand-orange` steht Text in `ink`. `brand-leaf` und `brand-orange` sind nie Textfarben. Ist Orange als Text nötig, gilt `orange-text`.

**Illustrations-Palette** (`illu-*`, Vorschlag): Sonne, Erde, Holz, Haut, Himmel, Stein. Damit Tiere, Essen, Häuser und Menschen natürlich aussehen. Nur in Bildern und Icons, nie für Bedienflächen.

## Schrift

- **Milkyway** (`display`): die runde, knubbelige Wortmarken-Schrift. Für Logo, App-Name, große Titel und Belohnungsmomente, immer in Großbuchstaben, nie für Fließtext oder Lernwörter. ⚠️ Die Datei ist die **DEMO**-Version (siehe Offene Punkte).
- **Nunito** (`sans`): die Textschrift. Rund wie das Logo, gut lesbar, fett sehr kindgerecht.
- **NPHand** (`hand`): die Schulschrift der App (SIL OFL). Ihre Buchstaben folgen genau den Strichen, die Kinder nachspuren. Sie wird von `tools/make_font.py` erzeugt. Einsatz: Lernbuchstaben, Lernwörter zum Lesen, Nachspur-Vorlagen.

Grundgröße 18px, Lernwörter 28–44px.

## Look & Feel der App (Vorschlag v1)

Für Kinder, die gerade lesen lernen, und für größere: **bunt, verspielt, freundlich, aber nie auf Kosten der Bedienung.**

- **Verspielt in den Bildern, ruhig in der Bedienung.** Farbe und Witz stecken in Illustrationen, Belohnungen und Animationen. Buttons, Navigation und Abläufe sehen immer gleich aus und stehen immer an derselben Stelle.
- **Bild vor Wort.** Jede Bedienung ist ohne Lesen verständlich: Icon plus Farbe plus Ton. Englische Beschriftungen sind klein und zweitrangig.
- **Alles ist rund.** Keine eckigen Kanten: Radien von `radius-sm` bis `radius-card`, Chips und Badges als Pille. Wie die Bänder im Logo.
- **Drückbar.** Was man antippen kann, hat eine harte Druckkante nach unten (`press-*`). Was keine Kante hat, ist nicht antippbar.
- **Große Ziele.** Antippbares mindestens 56px hoch, Bild-Antworten größer. Zwischen Zielen mindestens `space-sm`.
- **Eine Hauptsache pro Bildschirm.** Ein großer Button für „weiter“; alles andere tritt zurück.
- **Fehler werden nie bestraft.** Falsch ist ein roter Rand und ein sanftes Schütteln, kein Ton der Enttäuschung, keine Minuspunkte.
- **Gemeinschaft statt Rangliste.** Belohnungen zeigen, was alle zusammen geschafft haben (Pamoja).

## Icons und Bilder

Die App zeigt heute rund **445 verschiedene Emoji**: etwa 86 in der Bedienung, der Rest sind Bilder für Lernwörter. Emoji sehen auf jedem Handy anders aus, zeigen eher Alltag aus Europa und Nordamerika als aus Siaya und fehlen für manche Wörter. Eigene Icons ersetzen sie **Schritt für Schritt**: zuerst die Bedienung, dann Wörter ohne passendes Emoji, dann der Rest. Ein Emoji, das passt, darf bleiben, bis es ersetzt wird.

**Zwei Familien:**

1. **Bedien-Icons** (Navigation, Status, Einstellungen): im Linienstil der „Brand Essence“-Icons der Designerin (Education, Growth, Community). Gleichmäßige, runde Linien, eine Farbe, gefüllte Akzente erlaubt. Farbe nach der Aufgabe (Tabelle oben). Raster 48 × 48, Linie 4px, runde Enden und Ecken.
2. **Bild-Icons** (Lernwörter, Belohnungen): bunt und flach. Gefüllte Formen aus Marken- und `illu-*`-Farben, höchstens vier Farben pro Bild, eine dunkle Kontur in `ink` mit 4px (bei 96px), keine Verläufe, keine Schatten. Raster 96 × 96 mit 8px Rand, Motiv zentriert und groß.

**Für beide gilt:**
- **Aus dem Alltag in Boro:** Ziege, Mangobaum, Boda-Boda, Schuluniform, Brunnen, Lehmziegelhaus, Ugali, Victoriasee. Tiere, Dinge und Menschen so, wie die Kinder sie kennen.
- **Menschen** mit dunkler Haut (`illu-skin`), rundem Kopf wie im Logo und einfachem, freundlichem Gesicht (zwei Punkte, ein Bogen).
- **Auf 48px erkennbar.** Ein Motiv, keine Szenen, keine Schrift im Bild.
- **Dateien:** SVG, `viewBox` 0 0 96 96 (bzw. 48), Farben als `fill`-Attribut, kein `<style>`, keine Schrift. Dateiname auf Englisch in Kleinbuchstaben wie die Wort-ID der App (`ani_goat.svg`) oder nach der Aufgabe des Bedien-Icons (`ui/settings.svg`).

## Bewegung (Vorschlag)

- **Kurz und freundlich.** Rückmeldung unter 0.3s, kleine Belohnung bis 1s, große Belohnung (Lektion geschafft) bis 2s.
- **Belohnungen wachsen.** Die Bildsprache des Logos: Ein Keimling sprießt, Blätter öffnen sich, das Buch klappt auf, die Sonne geht auf. Kein Konfetti-Gewitter.
- **Logo-Animation:** Die Bänder bauen sich von unten auf: Stiel, Blätter, Buch, zuletzt hüpft der Kopf hinein.
- **Drücken fühlt sich echt an:** Ein Button sinkt 4px ein (Kante verschwindet) und federt zurück.
- **Fehler:** nur ein sanftes Schütteln (8px, 0.4s). Nie Blinken, nie Rot auf ganzer Fläche.
- **Nur eine Sache bewegt sich zur Zeit**, und Endlos-Animationen nur für das eine Ding, das das Kind als Nächstes antippen soll.
- **Ruhig schalten:** Bei `prefers-reduced-motion` bleiben Endlos-Animationen stehen.
- **Technik:** CSS-Animationen und animiertes SVG, keine Videos, keine Bibliotheken. Die App muss offline und auf günstigen Android-Geräten flüssig laufen.

## Zusammenarbeit (für Menschen und Agenten)

- **Hier ist die Quelle.** Farben, Regeln, Logos und fertige Icons liegen in diesem Design System. Wer etwas gestaltet oder baut, liest zuerst dieses README.
- **Im Repo liegt eine Kopie** für Agenten ohne Zugriff hierauf: `design/` mit `DESIGN.md`, `tokens.json`, `tokens.css`, `logo/` und `icons/`. Abgleich: Claude im Design-System-Chat bitten („sync the design system“); `tokens.css` wird dabei aus `tokens.json` erzeugt.
- **Fehlt ein Icon, wird es nicht improvisiert.** Wer es braucht, schreibt ein GitHub-Issue mit dem Label `design`: Was soll es zeigen? Wo erscheint es (Bildschirm, Wort-ID)? Welches Emoji steht dort heute? Bedien- oder Bild-Icon? Die Icons werden hier gestaltet und per Pull Request ins Repo gebracht.
- **Neue Bildschirme** (z. B. Keimling-System, Einstellungen) erst als Entwurf gegen dieses System, dann bauen.

## Offene Punkte

- **Milkyway DEMO**: Lizenz für Web, App und Druck klären (Designerin fragen, woher die Schrift stammt) oder die Vollversion kaufen.
- Im Asset-Speicher liegt unter *Other* noch die alte, farblose `Nawiri Pamoja Logo.svg` (Farben beim Hochladen verloren). Die richtige Datei liegt unter *NP Logo*, die alte kann gelöscht werden. Nunito liegt doppelt vor (Dateien mit „(2)“).
- **Dunkelmodus**: noch nicht entschieden.
- Alle Dholuo-Beispiele hier stammen aus der App und sind von Muttersprachlern noch nicht durchgehend geprüft.
