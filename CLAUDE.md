# Job Hunter

Terminalprogram i Python som hjälper studenter att söka sommarjobb och extrajobb. Programmet läser ett CV, ställer några frågor, hämtar annonser från Arbetsförmedlingen, väljer de fem som passar bäst och skriver ett enkelt CV och brev till varje jobb. Studenten skickar själv ansökan.

Målet nu är en demo som går att visa upp. Automatiskt flöde är viktigare än snygga CV:n.

## Så här ska du arbeta

- Svara på svenska. Rasmus äger koden och vill förstå allt som byggs.
- Ta ett litet steg i taget. Berätta först vad du tänker ändra och varför, och förklara efteråt vad koden gör.
- Bygg bara det som efterfrågas. Fråga innan du lägger till ett bibliotek, flyttar filer eller ändrar strukturen.
- Kör koden efter varje ändring och visa resultatet.
- Om koden och den här filen säger olika saker gäller koden. Säg till, så att filen kan rättas.

## Struktur

Stavningen av mappar och filer är ett förslag. Titta på de riktiga namnen först och byt inte namn på något utan att fråga.

```
job-hunter/
  main.py                 startar programmet, enda filen som pratar med användaren
  core/
    models/job.py         Job, modellen för en annons, och JobRequirements, kraven i den
    job_validator.py      PLANERAD: JobValidator, kontrollerar annonser
    profile.py            PLANERAD: Profile, studentens uppgifter
  job_searcher/
    job_searcher.py       JobSearcher, hämtar annonser och returnerar Job
  applicant/              PLANERAD
    cv.py                 CV-fil -> Profile
    questions.py          startfrågorna, fyller i det som saknas i Profile
  matching/match.py       PLANERAD: sorterar bort och väljer fem jobb
  writing/write.py        PLANERAD: Profile + Job -> CV och brev
  pipeline.py             PLANERAD: kör allt i ordning
  output/                 PLANERAD: färdiga ansökningar som textfiler
```

- `core` importerar aldrig från de andra modulerna.
- Bara `main.py` använder `input()` och `print()`. En webbsida ska kunna använda samma kod senare.

## Hämta annonser (JobSearch)

`GET https://jobsearch.api.jobtechdev.se/search`. Dokumentationen anger inget krav på API-nyckel.

| Parameter | Värde |
| --- | --- |
| `employment-type` | `Jh8f_q9J_pbJ` = sommarjobb, `1paU_aCR_nGn` = behovsanställning (extrajobb) |
| `experience` | `false` = bara jobb utan krav på erfarenhet |
| `municipality` | kommunens kod från JobTech Taxonomy, inte kommunens namn |
| `limit`, `offset` | högst 100 och 2000 |
| `sort` | `pubdate-desc` |

Gör en sökning per jobbtyp och slå ihop svaren på `id`. Sök bara när användaren ber om det. API:et är inte till för att ladda ner alla annonser.

**Hämtas redan:** id, titel (`headline`), arbetsgivare, beskrivning, kommun, region, anställningstyp, arbetstid, sista ansökningsdag, `webpage_url`, e-post och länk från `application_details`, `experience_required`, `driving_license_required`, `must_have` och `nice_to_have`.

`experience_required` och `driving_license_required` är `None` när annonsen inte anger något. Det betyder okänt, inte att kravet saknas.

Fält kan vara tomma eller `null`. Kraven står ofta bara i beskrivningen.

## Startfrågor

CV:t läses från fil först. Fråga 7–9 ställs bara om CV:t inte ger svaret.

1. Vilken kommun vill du jobba i?
2. Kan du jobba i andra kommuner också, och i så fall vilka?
3. Söker du sommarjobb, extrajobb eller båda?
4. Från och till vilket datum kan du jobba?
5. Vilka dagar och tider kan du jobba, och hur många timmar i veckan?
6. Har du fyllt 18?
7. Vilket körkort har du, och har du tillgång till bil?
8. Vad pluggar du, och när är du klar?
9. Vilka språk talar du?
10. Vilken typ av jobb vill du helst ha?
11. Finns det något du inte vill eller kan jobba med?

## Matchning och brev

- Sortera först bort med vanlig kod: utgånget datum, fel ort, körkort som saknas. Skicka bara resten till AI:n.
- Många sommarjobb kräver utbildning, till exempel till sjuksköterska. De ska bort.
- Be AI:n svara i ett fast JSON-format med poäng och kort motivering, och kontrollera svaret.
- CV och brev får bara innehålla fakta från CV:t och svaren. Hitta aldrig på erfarenhet.
- Spara länken till annonsen med varje ansökan.
- AI-leverantör är inte vald. Fråga Rasmus.

## Byggordning

1. KLART: Hämta annonser
2. Läs CV från fil
3. Startfrågor
4. Matchning
5. CV och brev
6. Hela flödet med ett kommando

Bygg inte databas, webbsida, inloggning, betalning eller automatiskt skickade ansökningar än.

## Säkerhet

- API-nycklar ligger i `.env`, aldrig i koden.
- `.env`, CV-filer och `output/` ska stå i `.gitignore`. Kontrollera det före varje commit.
- Använd påhittade CV:n i tester och skriv inte ut hela CV:t i loggar.
