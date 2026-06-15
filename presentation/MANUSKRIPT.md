# Manuskript — Personalisert «Recommended for You»-ranking

Et fullstendig talemanus for presentasjonen, med tolkning, teoretisk betydning for
beslutningen, og hovedfunn per slide. Bakerst ligger alle de statistiske utledningene
(med bevis og i ord), en grundig gjennomgang av strukturlæringen og PC-algoritmen, en
diskusjonsseksjon, og en tolkning av hver metrikk.

**Kjernehistorien i én setning:** den personaliserte rankingen øker andelen som kjøper
kraftig og statistisk sikkert (+13,5 pp), men hver kjøper legger igjen mindre (−20,6 NOK),
så vi anbefaler utrulling med holdout og omsetnings-monitorering.

---

## DEL 1 — Manus per slide

> Format per slide: **Hovedfunn** (hva tallene sier) · **Tolkning** (hva det betyr) ·
> **Beslutnings-/teoribetydning** (hvorfor det styrer valget) · *Manus* (det du sier).

### Slide 1 — Tittel / oppsummering
**Hovedfunn:** +13,5 pp kjøpskonvertering; sikringsmål snittpris −35 %.
**Tolkning:** Hele caset på ett bilde — volum opp, verdi per kjøp ned.
*Manus:* «Vi testet å bytte ut "mest kjøpt"-rekkefølgen med en personalisert ranking. Kort
fortalt: klart flere kjøper, men de kjøper billigere. Jeg skal vise hvorfor begge tallene er
ekte, og hva de betyr for en utrulling.»

### Slide 2 — Innhold
*Manus:* «Jeg går fra forretningsspørsmålet, til hvordan vi måler, til resultatene, og til
slutt strukturen bak og en anbefaling.»

### Slide 3 — Forretningsspørsmålet
**Beslutningsbetydning:** Vi må definere hva "suksess" er *før* vi ser data, ellers velger vi
i etterkant den metrikken som ser best ut (et skjult multiple-testing-problem).
*Manus:* «Spørsmålet er: fører personalisert rekkefølge til flere kjøp — uten å skade omsetning
eller produktmiks? Legg merke til "uten å skade": det gir oss både en primær KPI og en
sikringsmetrikk.»

### Slide 4–5 — Valg av primær KPI / KPI-hierarki
**Tolkning:** Klikkrate måler interesse, men klikk kan være ren nysgjerrighet uten kjøp.
Omsetning er for støyete (skjeve beløp) til å være primær. Derfor er **kjøpskonvertering**
(andel eksponerte som kjøper) primær KPI, med omsetning og produktmiks som sikringsmål.
**Teoribetydning:** Én forhåndsdefinert OEC (Overall Evaluation Criterion) + sikringsmål er
standard eksperiment-hygiene — det er det som gjør én p-verdi tolkbar.
*Manus:* «Vi binder oss til én primær KPI på forhånd. Det er ikke en formalitet: hver gang du
tester en metrikk til, øker sjansen for en falsk positiv. Én primær KPI holder testen ærlig.»

### Slide 6 — Effekt, flyt, risiko, beslutning
*Manus:* «Strukturen for resten: hvor stor er effekten, hvordan flyter den gjennom trakten,
hvilken risiko ligger i omsetningen, og hva beslutningen blir.»

### Slide 7 — Måling av effekt: uplift, usikkerhet, minste synlige effekt
**Hovedfunn:** Vi rapporterer alltid løft + 95 % konfidensintervall, og MDE for å vite om
testen var sterk nok.
**Teoribetydning:** Et punktestimat uten intervall er ubrukelig for beslutning — intervallet
forteller hvor sikre vi er. MDE forteller om et eventuelt *null*-resultat ville vært
meningsfullt eller bare underpowered. (Full MDE-utledning i Del 2.)
*Manus:* «Tre ting følger hver test: løftet, et 95 %-intervall rundt det, og MDE — den minste
endringen testen i det hele tatt var i stand til å fange opp. Uten MDE vet du ikke om "ingen
effekt" betyr "ingen effekt" eller "for lite data".»

### Slide 8 — Gruppebalanse (SRM)
**Hovedfunn:** Kontroll 1006 vs variant 994 brukere; SRM kji-kvadrat χ² = 0,07, p = 0,79.
**Tolkning:** Splitten er forenlig med 50/50 — randomiseringen ser sunn ut. Her er **høy p
bra**: lav p ville flagget en bug i tildeling eller logging.
**Beslutningsbetydning:** Dette er sanity-sjekken som *lisensierer* resten av analysen. Var
splitten skjev, ville gruppene ikke vært sammenlignbare og hele løftet upålitelig.
*Manus:* «Før jeg tror på noe som helst: er gruppene like store som de skal? Ja — avviket på
12 brukere er ren slump (p = 0,79). Da er gruppene utbyttbare, og vi kan lese forskjeller som
behandlingseffekt.»

### Slide 9 — Resultat for primær KPI
**Hovedfunn:** Kjøpskonvertering 63,5 % → 77,1 %, **+13,5 pp**, 95 % KI [+9,6, +17,5],
p ≈ 3,5·10⁻¹¹.
**Tolkning:** Stor effekt, og intervallet ligger helt unna null — dette er ikke marginalt.
**Beslutningsbetydning:** Dette er hovedargumentet *for* utrulling. (Testvalg: to-proporsjons
z, utledning i Del 2.)
*Manus:* «Primær KPI: andelen som kjøper går fra 63,5 til 77,1 prosent. Det er 13,5
prosentpoeng, intervallet er [9,6, 17,5], og p er omtrent 3·10⁻¹¹. Med andre ord: hvis det
ikke var en ekte effekt, ville vi nesten aldri sett et utslag så stort.»

### Slide 10 — MDE-resultatet
**Hovedfunn:** MDE ≈ 6,0 pp. Observert løft (13,5 pp) er over dobbelt så stort.
**Tolkning:** Testen var rikelig sterk nok til å se en effekt av denne størrelsen — funnet er
ikke et lykketreff av et underpowered design.
**Teoribetydning:** MDE = nedre grense for hvor liten en endring i brukeratferd kan være før
eksperimentet i det hele tatt er i stand til å fange den opp statistisk. (Utledning Del 2.)
*Manus:* «MDE er rundt 6 prosentpoeng — den minste effekten testen kunne fanget. Vi så 13,5.
Vi er altså godt over deteksjonsgrensen, så styrken er ikke et problem.»

### Slide 11 — Sekundærmetrikker
**Hovedfunn:** Klikkrate +0,2 pp (p = 0,32, *ikke* signifikant); lagt-i-kurv +5,9 pp
(p < 0,001); kjøp +13,5 pp.
**Tolkning:** Klikk er nesten mettet (≈ 99 %), så der er det lite å hente — de informative
bevegelsene er kurv og kjøp. Dette er det rene eksempelet på KI-trikset: for klikk ligger 0
*inni* intervallet [−0,2, +0,6], så vi forkaster ikke.
**Beslutningsbetydning:** Effekten sitter nede i trakten (kurv→kjøp), ikke i klikk — som
forteller *hvor* rankingen virker.
*Manus:* «Klikkraten beveger seg nesten ikke, og det er greit — den er allerede mettet på 99
prosent. Det interessante skjer lenger ned: flere legger i kurv, og flere fullfører kjøp.»

### Slide 12 — Revenue-tradeoffen
**Hovedfunn:** +127 kjøpere (+19,9 %), men snittpris −35,2 %. Bootstrap av omsetning **per
kjøper**: −20,6 NOK, 95 % KI [−27,0, −14,3] — intervallet **ekskluderer null**.
**Tolkning:** Variant-kjøperne kjøper billigere varer. Fallet i verdi per kjøp er statistisk
klart, ikke støy. (Hvorfor bootstrap og ikke t-test: skjeve beløp — Del 2.)
**Beslutningsbetydning:** Dette er sikringsmålet som *ikke* holder — den reelle risikoen ved
utrulling. Det er grunnen til at anbefalingen blir "rull ut, men monitorér omsetning".
*Manus:* «Her er kompromisset. Vi får 127 flere kjøpere, men hver kjøper legger igjen 20 kroner
mindre, og bootstrap-intervallet ligger helt på minussiden — så prisfallet er ekte. Flere kjøp
spises delvis opp av lavere snittpris.»

### Slide 13 — Kjøpsdybde skjøv seg oppover
**Hovedfunn:** Andel med 0 kjøp: 36,5 % → 22,9 %. Andel med 2+ kjøp: 27,0 % → 45,7 % (+18,6 pp).
**Tolkning:** Varianten flytter ikke bare folk fra 0 til 1 kjøp — den flytter mange inn i
*høyere* kjøpstall. Effekten er en forskyvning av hele fordelingen, ikke bare en terskel.
*Manus:* «Det er ikke bare at flere kjøper én gang — flere kjøper flere ganger. Andelen med to
eller flere kjøp nesten dobles.»

### Slide 14 — Kjøpmix og kjøpsfordeling
**Hovedfunn:** Snittpris faller 33–35 % på tvers av visning/kjøp/median/P90. HHI-konsentrasjon
−10,3 %, unike kjøpte produkter +11,8 %, effektivt produktantall +11,5 %.
**Tolkning:** Varianten gjør miksen *bredere* (lavere konsentrasjon, flere unike produkter),
ikke smalere — den selger billigere varer, men sprer salget. Lavere HHI er altså et gode her.
**Beslutningsbetydning:** Avkrefter en frykt: at personalisering bare ville pushet noen få
billige bestselgere. Tvert imot øker bredden.
*Manus:* «To ting: prisene faller jevnt over hele fordelingen, og miksen blir bredere — lavere
konsentrasjon, flere unike produkter. Så varianten selger billigere, men ikke smalere.»

### Slide 15 — Strukturell analyse: kurv-leddet er broen
**Hovedfunn:** PC gjenfinner kjeden klikk → kurv → kjøp i alle slices; ingen direkte
klikk→kjøp-kant. Kjøp er uavhengig av klikk gitt kurv.
**Tolkning:** Hele effekten av rankingen forplanter seg gjennom kurv-leddet. Kurv er
"broen" mellom interesse og kjøp. (PC og uavhengighet i Del 3.)
**Beslutningsbetydning:** Forteller *mekanismen*: rankingen virker ved å få flere til å legge i
kurv, og kurv-til-kjøp bærer resten — nyttig for å vite hva man optimaliserer videre.
*Manus:* «Vi lot en strukturlærer (PC-algoritmen) finne sammenhengene selv. Den gjenskaper
trakten klikk → kurv → kjøp, uten noen snarvei fra klikk til kjøp. Tolkningen: når du vet om
noen la i kurv, forteller klikket deg ingenting nytt om kjøp. Kurv er broen.»

### Slide 16 — Priskategori: cart→purchase-løftet størst i billige produkter
**Hovedfunn:** P(kjøp | kurv) totalt 45,0 % → 50,0 %; sterkest løft i billige produkter
(38,4 % → 50,5 %).
**Tolkning:** Kobler konverteringsløftet til prisfallet: de ekstra konverteringene kommer i
stor grad fra billige produkter, som forklarer hvorfor konvertering øker *samtidig* som
snittprisen faller.
*Manus:* «Strukturen forklarer paradokset: løftet i kurv-til-kjøp er størst for billige
produkter. Så flere kjøp og lavere snittpris er to sider av samme sak.»

### Slide 17 — Metodebegrunnelse
*Manus:* «Fem valg jeg vil kunne forsvare: hvorfor ikke klikk som primær, hvorfor ikke
omsetning som primær, hvorfor MDE, hvorfor oppdeling per priskategori, og hvorfor strukturlæring.
Prinsippet bak alle: velg metoden som matcher dataenes form og spørsmålets logikk.»

### Slide 18 — Hypotesetesting (tabellen)
**Teoribetydning:** Samler alle testene med H0, estimat, 95 % KI og forkast-dom. Trikset:
forkast H0 når nullverdien (0) faller *utenfor* KI — ekvivalent med p < 0,05. (Bevis for
dualiteten i Del 2.)
*Manus:* «Alt vi tester, på ett sted. Legg merke til logikken i siste kolonne: jeg forkaster
nullhypotesen nøyaktig når null ligger utenfor konfidensintervallet. For klikkrate ligger null
*inni* intervallet — derfor forkaster vi ikke der. For konvertering og omsetning per kjøper
ligger null utenfor — derfor forkaster vi. Og SRM er motsatt: der er høy p det vi vil ha.»

### Slide 19 — Veien videre
*Manus:* «Neste steg: gjør rankingen lønnsomhetsbevisst slik at vi beholder konverteringsløftet
uten å trekke verdien for langt ned, og legg til variabler for gjenkjøp og retur.»

### Slide 20 — Åpne spørsmål
*Manus:* «To ting testen ikke svarer på: endrer personalisering handlemønsteret på sikt
(langtidseffekt krever holdout over tid), og bør personaliseringsgraden justeres mot
konkurrentene — et strategispørsmål, ikke et eksperimentspørsmål.»

### Slide 21 — Avgjørelse for utrulling
**Hovedfunn / beslutning:** Rull ut **med holdout og monitorering**. Primær KPI støtter
utrulling (konvertering +13,5 pp, KI klart positivt). Omsetning per kjøper faller signifikant,
så vi overvåker den aktivt.
*Manus:* «Anbefaling: rull ut, men med en holdout og omsetnings-monitorering. Konverteringen
forsvarer utrullingen; prisfallet er den reelle risikoen vi holder øye med. Neste ranking bør
være lønnsomhetsbevisst.»

---

## DEL 2 — Statistiske utledninger (med bevis og i ord)

Disse stod tidligere som lange docstrings i koden; her er de samlet og fullstendige.

### 2.1 To-proporsjons z-test (klikk, kurv, kjøp)

**Oppsett.** Hver gruppe er Binomisk(n, p) med estimat p̂ = s/n. Ved sentralgrenseteoremet
er p̂ ≈ Normal(p, p(1−p)/n) når n·p og n·(1−p) ≳ 10. Differansen d = p̂_v − p̂_c er da
tilnærmet Normal(p_v − p_c, p_c(1−p_c)/n_c + p_v(1−p_v)/n_v).

**Testen (H0: p_c = p_v).** Under nullhypotesen deler armene *samme* rate. Da er det beste
estimatet av den felles raten den **poolede** andelen

  p̄ = (s_c + s_v)/(n_c + n_v),

og standardfeilen til differansen regnes under H0:

  SE₀ = √( p̄(1−p̄)(1/n_c + 1/n_v) ),  z = d / SE₀,  p = 2·(1 − Φ(|z|)).

**Hvorfor poole?** Vi antar ikke at ratene *er* like i virkeligheten — vi spør hvor stor en
forskjell vi ville sett *hvis de var like*. Under den hypotesen har begge armene samme
Bernoulli-varians p(1−p), så vi estimerer den felles p ved å poole. Det gjør null-fordelingen
til teststatistikken korrekt og testen mer presis.

**Konfidensintervallet.** KI-et bygges *ikke* under H0 — det er en uttalelse om de faktiske,
muligens ulike ratene. Derfor brukes **upoolet** SE med hver arms egen varians:

  SE_KI = √( p̂_c(1−p̂_c)/n_c + p̂_v(1−p̂_v)/n_v ),  KI = d ± 1,96·SE_KI.

Å bruke poolet SE i KI-et ville vært feilen; poolet for test, upoolet for KI er det riktige.
(Devore & Berk 10.4.)

### 2.2 Minste detekterbare effekt (MDE) ved 80 % styrke

**Tolkning først.** MDE er nedre grense for hvor liten en endring i brukeratferd kan være før
eksperimentet i det hele tatt er i stand til å fange den opp statistisk. Mindre enn MDE, og
testen ville sannsynligvis meldt "ingen signifikant effekt" selv om effekten var ekte.

**Bevis.** Vi forkaster når |z| > z_{α/2}, altså |d| > z_{α/2}·SE. Anta en sann differanse δ;
under den er d ≈ Normal(δ, SE²). Styrke er sannsynligheten for å havne i forkastingsområdet:

  Styrke = P(d > z_{α/2}·SE | d ~ N(δ, SE²)) = 1 − Φ(z_{α/2} − δ/SE).

Sett dette lik 1 − β (målstyrken) og løs:

  Φ(z_{α/2} − δ/SE) = β ⟹ z_{α/2} − δ/SE = −z_β ⟹ **δ = (z_{α/2} + z_β)·SE.**

Den δ-en *er* MDE. Bildet: den kritiske verdien ligger z_{α/2} standardfeil fra null;
alternativets snitt må ligge ytterligere z_β standardfeil forbi, så de to kvantilene legges
sammen. Med 5 % to-sidig og 80 % styrke: (1,96 + 0,84) = 2,80 standardfeil. Vi bruker
kontrollraten i variansen (den vanlige forenklingen). Resultat her: MDE ≈ 6,0 pp, observert
13,5 pp → godt over grensen.

### 2.3 Persentil-bootstrap (omsetning per kjøper)

**Idé.** Bootstrap erstatter den ukjente populasjonen med den empiriske fordelingen (dataene
selv) og resampler den med tilbakelegging; spredningen i den resamplede statistikken estimerer
dens utvalgsfordeling. Konkret: trekk kjøpere med tilbakelegging i hver arm, regn snitt-
omsetningen i hver arm, ta differansen variant − kontroll, gjenta 10 000 ganger, og les av
2,5- og 97,5-persentilene.

**Hvorfor bootstrap og ikke t-test?** Omsetning per kjøper er skjev og nullinflatert (mange
kjøper billig, noen få dyrt), så normaltilnærmingen bak en t-test er upålitelig. Bootstrap gjør
ingen fordelingsantakelse — den lar dataenes egen form generere usikkerheten. Resultat:
−20,6 NOK, KI [−27,0, −14,3], som ekskluderer 0 → fallet er statistisk klart.

### 2.4 SRM kji-kvadrat (50/50-balanse)

**Hva.** En Pearson goodness-of-fit med 1 frihetsgrad som sammenligner observerte gruppe-
størrelser mot en 50/50-splitt.

  E = (n_c + n_v)/2,  X² = (n_c − E)²/E + (n_v − E)²/E.

Under H0 (korrekt splitt) er X² ~ χ²₁, så p = P(χ²₁ > X²). I koden skrives halen som
`erfc(√(X²/2))` — en lukket form for nettopp denne χ²₁-halen (se 2.5).

**Tolkning.** Her er **høy p bra**: den betyr at tildelingen ser balansert ut. En lav p
(typisk terskel < 0,001, ikke 0,05) ville flagget en randomiserings- eller logge-bug. Her:
X² = 0,07, p = 0,79 → ingen grunn til bekymring. Kalt "observert balanse" fordi vi bare ser
event-observerte brukere, ikke en ren tildelingslogg.

### 2.5 erfc-identiteten (hvorfor `erfc(√(X²/2))` = χ²₁-halen)

erf og normalfordelingen er samme gaussiske integral i ulik skala. Med substitusjonen u = t/√2
får man Φ(z) = ½[1 + erf(z/√2)], altså 1 − Φ(z) = ½·erfc(z/√2), og for to-sidig hale
P(|Z| > z) = erfc(z/√2). Siden en χ²₁-variabel er kvadratet av en standardnormal (χ²₁ = Z²),

  P(χ²₁ > x) = P(|Z| > √x) = erfc(√x/√2) = **erfc(√(x/2)).**

Eksakt identitet, ikke tilnærming — verifisert numerisk mot `scipy.stats.chi2.sf(x, 1)`.

### 2.6 KI–test-dualiteten («trikset» på hypotese-sliden)

**Påstand.** For et (1−α)-konfidensintervall: du forkaster H0: θ = θ₀ på nivå α *hvis og bare
hvis* θ₀ faller utenfor intervallet.

**Bevis (skisse).** Et tosidig nivå-α-KI er nettopp mengden av θ₀-verdier som *ikke* forkastes
av nivå-α-testen: KI = { θ₀ : |θ̂ − θ₀|/SE ≤ z_{α/2} }. Per konstruksjon ligger θ₀ inni KI-et
nøyaktig når teststatistikken er under den kritiske verdien — altså når vi *ikke* forkaster.
Kontrapositivt: θ₀ utenfor KI ⟺ forkast. For en differanse er θ₀ = 0, så regelen blir:
forkast ⟺ 0 utenfor KI. Det er nettopp logikken i siste kolonne på hypotese-sliden, og hvorfor
klikkrate (0 inni [−0,2, +0,6]) ikke forkastes mens de andre gjør det.

---

## DEL 3 — Strukturlæring i dybden

### 3.1 Hvorfor likelihooden blir som den blir for dette problemet

Vi modellerer de fire nøstede flaggene (visning, klikk, kurv, kjøp) som et **kjede-
Bayesnett** visning → klikk → kurv → kjøp. Spørsmålet er hvorfor sannsynlighetene blir
nettopp empiriske betingede frekvenser. Det følger av tre ledd:

**(a) Kjederegelen / faktorisering.** Et Bayesnett sier at fellesfordelingen faktoriserer som
produktet av hver node gitt sine foreldre (K&F kap. 3):

  P(visning, klikk, kurv, kjøp) = P(visning)·P(klikk|visning)·P(kurv|klikk)·P(kjøp|kurv).

Her er visning konstant (= 1 for alle), så P(klikk|visning) = P(klikk). Faktoriseringen er
nettopp det som gjør at den samlede modellen er et produkt av små, lokale ledd.

**(b) Likelihooden dekomponerer.** For N uavhengige (bruker, produkt)-par er log-likelihooden
en sum over par av log av fellessannsynligheten. Setter du inn faktoriseringen fra (a), bytter
sum og produkt plass, og log-likelihooden **dekomponerer i én uavhengig term per kant**:

  ℓ(θ) = Σ_par log P(par) = ℓ_klikk(θ_klikk) + ℓ_kurv|klikk(θ) + ℓ_kjøp|kurv(θ).

Hvert ledd er log-likelihooden til en lokal binomisk/multinomisk modell. Dette er grunnen til
at man kan estimere hvert steg for seg (K&F sek. 17.2): den globale likelihooden er summen av
lokale likelihooder som ikke deler parametre.

**(c) MLE av en tabell-CPD = empirisk betinget frekvens.** Maksimerer du ett lokalt ledd, f.eks.
P(kurv=1 | klikk=1) = θ, er det en ren binomisk likelihood θ^{a}(1−θ)^{b} der a = antall par med
klikk=1 og kurv=1, b = antall med klikk=1 og kurv=0. Deriverer du log-likelihooden og setter lik
null, får du

  θ̂ = a/(a+b) = M[klikk=1, kurv=1] / M[klikk=1].

Altså: **MLE-en av en tabell-CPD ER bare den empiriske betingede frekvensen** — telleren over
nevneren. Det er derfor `_fit_step_probabilities` og håndberegningen i fallback-grenen gir
nøyaktig samme tall.

**(d) Bunnlinjen ved kjederegelen.** P(kjøp) = P(klikk)·P(kurv|klikk)·P(kjøp|kurv), fordi
nestingen nuller ut grenene der forelderen ikke ble nådd (P(kurv|klikk=0) = 0). Derfor er
"reach purchase"-raten produktet av de tre stegene — ingen message passing nødvendig. (Dette
er kjederegel, kap. 3 — *ikke* clique-tree-kalibrering, kap. 10. Funksjonen het tidligere
feilaktig `click_tree_cpt`; den heter nå `chain_transition_cpts`.)

### 3.2 PC-algoritmen — steg for steg

PC (Spirtes–Glymour–Scheines) lærer grafstrukturen fra betingede uavhengighetstester. Vi kjører
den med G²/`gsq`-testen per slice, på de variable stadiene (visning er konstant og utelukkes).

**Steg 1 — start fullt.** Begynn med det komplette urettede grafet: hver node koblet til hver.

**Steg 2 — tynn ut skjelettet.** For hvert par (X, Y), søk etter en betingingsmengde S (først
tom, så størrelse 1, 2, …) slik at X ⟂ Y | S. Finnes en slik S, **fjern kanten** X–Y og husk S
som "separasjonsmengden" sepset(X,Y). Her: klikk og kjøp blir uavhengige gitt kurv, så
klikk–kjøp-kanten fjernes. Igjen står skjelettet klikk – kurv – kjøp.

**Steg 3 — orienter v-strukturer (immoralities).** For hver urettet sti X – Z – Y der X og Y
*ikke* er naboer: hvis Z **ikke** er i sepset(X,Y), orientér som kollisjon X → Z ← Y. En slik
"immorality" er en kollider der foreldrene er ugifte (ikke koblet). Intuisjonen: X og Y er
marginalt uavhengige men blir *avhengige* gitt Z — det signaturen til en kollider. (I vår kjede
finnes ingen kollider, så ingen v-struktur oppstår.)

**Steg 4 — propagér med Meek-reglene.** Orientér gjenværende kanter så langt det går *uten* å
lage nye kolliderere eller sykler:
  - **R1:** hvis X → Z og Z – Y med X, Y ikke-naboer, orientér Z → Y (ellers ny kollider).
  - **R2:** hvis X → Z → Y og X – Y, orientér X → Y (ellers sykel).
  - **R3:** hvis X – Z, X – W, X – Y med Z → Y ← W (Z, W ikke-naboer), orientér X → Y.

**Resultat / tolkning.** Det som ikke kan orienteres fra data forblir urettet — observasjons-
tester identifiserer struktur bare opp til ekvivalens. En enkel kjede X – Y kommer derfor tilbake
urettet (klikk → kurv og kurv → klikk er I-ekvivalente). Retningen i selve trakten kommer fra
domenekunnskap (tidsrekkefølgen visning → klikk → kurv → kjøp), ikke fra PC. PC bekrefter
*hvilke kanter* som finnes — og at det ikke er noen klikk→kjøp-snarvei.

### 3.3 Hvorfor de tre orienteringsreglene + immoralities?

Kjernen er at to grafer er **Markov-ekvivalente** (umulige å skille fra observasjonsdata) hvis
og bare hvis de har samme skjelett *og* samme v-strukturer. Derfor:
- **V-strukturer (immoralities) først:** de er det eneste som er identifiserbart fra
  uavhengigheter alene (X ⟂ Y men X ̸⟂ Y | Z), så de orienteres direkte.
- **Meek-reglene (R1–R3) etterpå:** de tvinger fram de orienteringene som er *implisert* av at
  vi ikke har lov å lage nye v-strukturer eller sykler. Alt annet forblir urettet, fordi begge
  retninger gir samme observerbare uavhengigheter.

### 3.4 G² / mutual information — hvorfor de henger sammen

`gsq`-testen bruker G² = 2·Σ O·ln(O/E). Det er en eksakt identitet at **G² = 2N·MI** (MI i
nats), fordi O/N = p̂(a,b) og E/N = p̂(a)p̂(b), så hvert ledd i G² er 2N ganger MI-leddet. Altså:
- **MI** = effektstørrelse (avhengighetsstyrke i bits/nats), uavhengig av N.
- **G² = 2N·MI** = teststatistikk med kjent χ²-nullfordeling → gir p-verdien.
MI svarer "hvor sterk", G² svarer "signifikant gitt N". I §3.1-tabellen i rapporten er begge
med, men de er to sider av samme tall.

---

## DEL 4 — Diskusjonsseksjon

Dette er de metodiske diskusjonene som ligger bak valgene — verdt å kunne forsvare muntlig.

**1. Hvorfor får vi poole i z-testen?** Pooling antar ikke at ratene er like i virkeligheten;
den brukes bare *under nullhypotesen*, der like rater (og dermed lik varians) er sant per
definisjon. Vi måler den observerte forskjellen mot "null-verdenen" der armene er identiske.
Pooled for testen, upooled for KI-et.

**2. Nesting-funnet (datakvalitet).** Et tidlig "events er gjensidig utelukkende"-inntrykk var
en feil fra å lese rå event-co-occurrence. `event_type` lagrer bare det *dypeste* stadiet per
(bruker, produkt), så flaggene er nøstet ved konstruksjon (kjøp ⇒ kurv ⇒ klikk ⇒ visning). På
(bruker, produkt)-granularitet med `deepest_stage`-tersklene er P(kurv=1 | klikk=0) = 0 eksakt —
det er umulig å ha kurv uten klikk. (Et tilsynelatende brudd dukket bare opp da man feilaktig
aggregerte rå events på bruker-nivå på tvers av produkter.)

**3. Per kjøper vs per eksponert bruker (bootstrap).** To ulike spørsmål: *per kjøper* (−20,6
NOK, KI ekskluderer 0) spør "bruker hver kjøper mindre?" — ja, klart. *Per eksponert bruker*
(−2,2 NOK, KI straddler 0) spør "holder total omsetning per person vist seg?" — uavklart, fordi
flere kjøpere omtrent oppveier billigere kurver. Decken bruker per-kjøper som guardrail-tall
(klart negativt). Verdt å huske: per-eksponert-bruker er den egentlige bunnlinjen for *total*
omsetning, så monitorering bør følge begge.

**4. "Clique tree" vs kjede.** Funksjonen som regner stegsannsynlighetene gjør MLE av tabell-
CPD-er + kjederegel, *ikke* clique-tree-inferens (K&F kap. 10). Navnet `click_tree_cpt` var
villedende (lignet "clique tree"), og er rettet til `chain_transition_cpts`. Dokumentasjonen er
ryddet tilsvarende.

**5. MI: nyttig eller overflødig?** Som beslutningsregel for kanter tilfører marginal MI
ingenting utover χ²-testen (de er 2N-skalering av hverandre). Som *effektstørrelse* er MI nyttig
nettopp fordi p-verdiene er mettet på ~0 og ikke lenger skiller kantene — MI rangerer styrken.
Men marginal MI kan ikke erstatte betinget PC-test: klikk og kjøp har høy *marginal* MI (via
kurv) og ser ut som en kant, helt til man betinger på kurv.

**6. Encoding-bugen.** `Path.write_text()` uten `encoding="utf-8"` brukte OS-standarden, som på
Windows er cp1252 og ikke kan skrive `→`/`−`. På Linux/Mac (UTF-8 som standard) skjulte feilen
seg. Fikset med eksplisitt `encoding="utf-8"` på alle skrive-kall — en ekte kode-bug, ikke
miljøet.

---

## DEL 5 — Tolkning av alle metrikker

| Metrikk | Hva den er | Tolkning / hvorfor den betyr noe |
|---|---|---|
| **Kjøpskonvertering** | andel eksponerte brukere som kjøper | Primær KPI / OEC. +13,5 pp = hovedgevinsten. |
| **MDE** | minste effekt testen kan fange (≈ 6 pp) | Nedre deteksjonsgrense; sier om et null-resultat er ekte eller underpowered. |
| **Lagt-i-kurv-rate** | andel som legger i kurv | Sekundær; +5,9 pp viser hvor i trakten effekten sitter. |
| **Klikkrate** | andel som klikker | Sekundær; +0,2 pp, ikke signifikant (mettet på ~99 %). |
| **Revenue per kjøper** | snitt-omsetning blant de som kjøpte | Sikringsmål; −20,6 NOK (KI ekskluderer 0) = den reelle risikoen. |
| **Revenue per eksponert bruker** | omsetning delt på alle eksponerte | Egentlig bunnlinje for total omsetning; −2,2 NOK, KI straddler 0 (uavklart). |
| **Snittpris (kjøpt)** | gjennomsnittspris på kjøpte varer | −35 %; forklarer hvorfor per-kjøper-omsetningen faller. |
| **Kjøp per kjøper** | antall kjøp per kjøpende bruker | Stiger; varianten flytter folk inn i høyere kjøpstall. |
| **HHI-konsentrasjon** | Herfindahl-indeks for produktmiks | −10,3 %; *lavere er bredere* — avkrefter frykt for smal miks. |
| **Unike kjøpte produkter** | antall distinkte produkter kjøpt | +11,8 %; bredere katalog-dekning. |
| **Effektivt produktantall** | 1/HHI, "antall reelt aktive produkter" | +11,5 %; bekrefter bredere, ikke smalere, miks. |
| **SRM χ² / p** | balansetest mot 50/50 | Sanity; høy p (0,79) = balansen holder, lisensierer analysen. |
| **P(kjøp \| kurv) per priskategori** | kurv-til-kjøp-rate per priskategori | Kobler konverteringsløftet til prisfallet (sterkest i billige produkter). |

---

*Manuskript generert som følge av case-arbeidet. Alle tall stammer fra `main_analysis/` og
`analyses/`; figurene fra `presentation/regenerate_deck_figures.py`. Statistiske utledninger
stod tidligere i koden og er flyttet hit for lesbarhet.*
