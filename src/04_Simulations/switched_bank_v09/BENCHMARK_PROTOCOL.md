# Benchmarkprotokoll v1.0d: binär kontra icke-binär kapacitansviktning

**Status:** verifieringskontroller passerade; redo för låsning. Ingen switched-bank-optimering har körts.
**Modellbas:** den committade switched-bank-v09-modellen, dess tester, manuskriptets avsnitt IV–VI och R-003B@1.0 med dess giltighetsvillkor.

## 1. Syfte och jämförelse

Jämför sex switchgrenar organiserade som tre shuntbanker med två grenar i varje. Båda familjerna använder samma topologi, komponentmodeller, kapacitansbudgetar, parasitvärden, tillåtna induktanser, lastdomän, frekvenser, robusthetsprov och sökbudget. Endast fördelningen av varje banks inkrementella ON-kapacitans skiljer sig.

En tillståndskod är sex oberoende switchbitar; det finns 2^6 = 64 nominella koder per kandidat. Kodräkning är inte samma sak som antalet elektriskt distinkta eller täckningsförbättrande tillstånd.

## 2. Gemensam kretsmodell

Använd modellens befintliga ordning och portkonvention:

`P(Y1,k) · S(Z1) · P(Y2,k) · S(Z2) · P(Y3,k)`

med `[V1,I1]^T = [[A,B],[C,D]] [VL,IL]^T` och lastström in i lasten. För varje gren används den befintliga ON-modellen `1/(Ron + RC + 1/(jωC_on))` och OFF-modellen `Goff + jωCoff`; induktorerna använder `ωL/Q + jωL`. Modellen ska lämnas matematiskt oförändrad. Ingen interpolation av uppmätta data ingår i v1.0c.

### 2.1 Kapacitansfamiljer och delmängd

Kapitansvikterna avser inkrementell kapacitans `ΔCi = C_on,i − C_off,i`, inte `C_on` ensamt.

- **Gemensam bankbudget:** `ΔC1 + ΔC2 = 1.80 pF` i var och en av de tre bankerna.
- **Binär familj:** `(ΔC1, ΔC2) = (0.60, 1.20) pF`, alltså 1:2 inom varje bank.
- **Icke-binär familj:** två fria positiva variabler per bank, `ΔC1 = x_b`, `ΔC2 = 1.80 pF − x_b`, med `0.36 ≤ x_b ≤ 1.44 pF`. Detta är den tillåtna slutna sökmängden; vikterna är strikt positiva.
- Varje gren får samma `Coff` som dess motsvarande switchplats i den syntetiska fixturen. `C_on = Coff + ΔC`; det är därmed samma off-state modell och jämförbar fysisk branch-position mellan familjer.
- `ΔC1=0.60 pF`, `ΔC2=1.20 pF` uppfyller summa- och intervallvillkoren i varje bank. Den binära mängden är följaktligen en punktmängd inuti den icke-binära tillåtna mängden, bank för bank och därmed över alla samtidiga begränsningar. Inga ytterligare viktkopplingar, diskreta komponentserier eller binärfamiljsundantag får införas utan protokollrevision.

Modellens befintliga fixtur med olika banktotaler används inte som optimeringskandidat: den är ett syntetiskt regressionstest. Gemensam total inkrementell kapacitans i detta protokoll är 5.40 pF över de tre bankerna.

### 2.2 Övriga komponentbegränsningar

| Storhet | Låst benchmarkvärde eller regel |
|---|---|
| Källa | `Zs = 50 + j0 Ω`; källspänning valfri icke-noll RMS, eftersom T normaliseras med tillgänglig effekt |
| Induktorer | `0.5 ≤ L1,L2 ≤ 5.0 nH`, kontinuerliga optimeringsvariabler gemensamma för familjerna |
| Induktor-Q | `Q1=20`, `Q2=25`, konstant över benchmarkfrekvenserna; syntetiskt |
| `Ron` | Syntetiska per-switchvärden enligt fixturen; begränsas till `0.45–0.70 Ω` i framtida hårdvarukvalificering |
| `RC` | Syntetiska per-switchvärden enligt fixturen; intervall `0.15–0.22 Ω` |
| `Coff` | Syntetiska per-switchvärden enligt fixturen; intervall `0.025–0.070 pF` |
| `Goff` | Syntetiska per-switchvärden enligt fixturen; intervall `0.8–1.2 μS` |
| ON-kapacitans | `Coff + ΔC`, där `ΔC` följer familjens bankvillkor; strikt positiv |
| Positivitet/passivitet | `L>0`, `Q>0`, `C_on>0`, `Ron,RC,Coff,Goff ≥ 0`, alla parametrar ändliga; endast passiva komponentmodeller |
| Övrigt | Ingen spännings-/strömstress, switchtid, koppling eller självresonans modelleras i v1.0c |

De fasta switchvärdena används i båda familjerna, med samma bank/bit-positioner. Intervallen är kvalificeringsgränser för en senare uppmätt komponentmodell; sökningen ska inte byta switchpositionernas parametrar. Den syntetiska modellen är därför en kontrollerad algoritmisk jämförelse, inte en prognos för tillverkad hårdvara.

## 3. Lastdomän och frekvenser

Lastdomänen är den slutna hyperboliska bollen `Ω={Z: ρH(Z,Z0)≤R}` i höger halvplan, med `Z0=50+j0 Ω`, `R=0.5` och `ρH(z1,z2)=2 artanh |(z1−z2)/(z1+conj(z2))|`. Använd Cayleykoordinater `w=t exp(jθ)`, `Z=Z0(1+w)/(1−w)`, `0≤t≤tR=tanh(R/2)`, `0≤θ<2π`.

Eftersom `|w|=|(Z−Z0)/(Z+Z0)|`, gäller `ρH(Z,Z0)=2 artanh|w|`; därför ligger varje genererad punkt i Ω när `|w|≤tR`. Eftersom `tR<1` är nämnaren inte noll och `Re(Z)=Re(Z0)(1−|w|²)/|1−w|²>0`. Ω är kompakt som kontinuerlig Cayleybild av den slutna kompakta disken `|w|≤tR`.

Fast frekvensmängd, stigande ordning: `{0.9, 1.0, 1.1} GHz`. Tillståndskoden `k` väljs separat för varje observerad frekvens `f` och last `Z`; styrenheten känner båda innan kodval. Frekvensen är yttre värsta-fallsdimension i J.

## 4. Effektmål och diskret skattning

För kandidatparametrar `p`, definiera

`J(p)=min_f min_{Z∈Ω} max_s T_s(Z,f;p)`, där `s=k∈K` är switchkod vid det fixerade paret `(Z,f)`.

Detta är `min_(f,Z) max_k T_k(Z,f;p)`: frekvens och last är motståndare, därefter väljer styrenheten bästa kod för just den frekvensen och lasten. Vid framtida parameterurval maximeras J separat inom respektive familj. `T` beräknas med modellens ABCD-uttryck för transducer-effekt. Täckningströskeln för rapporterade R-003B-bollar är `ηmin=0.5`; den ingår inte i J.

Träningsmängden är ett exakt deterministiskt polärt nät i hyperbolisk geodesisk radie: centrum `Z0` plus 20 koncentriska ringar `ρ_m=mR/20`, `m=1,…,20`, vardera med 64 vinklar `θ_j=2πj/64`, `j=0,…,63`. Punkterna genereras i ordning `(m,j)` efter centrum. Totalen är 1 281 punkter, inklusive 64 punkter på yttersta randen; randpunkterna redovisas även separat. Varje ringpunkt avbildas med `t_m=tanh(ρ_m/2)`, `w=t_m exp(jθ_j)`, `Z=Z0(1+w)/(1−w)`. Därmed ligger alla punkter i Ω och de yttersta 64 har `ρH=R`.

För ändlig punktmängd `Q` och frekvens `f`, sätt `J_Q,f(p)=min_{Z∈Q} max_{k∈K}T_k(Z,f;p)` och `J_Q(p)=min_{f∈F}J_Q,f(p)`. Då är `J_train=J_Ωtrain` och `J_val=J_Ωval`; rapportera även respektive frekvensspecifika `J_Q,f`. Alla maximeringar över kod sker separat för varje `(Z,f)`.

Nätets jämna steg i hyperbolisk radie/vinkel är inte jämn area. Hyperboliskt areamått är `dA=sinh(ρ)dρdθ`; jämn euklidisk areafördelning i Cayley-w-disken har `P(t≤x)=(x/tR)^2`, medan hyperbolisk area ger `P(t≤x)=(1+x²)/(1−x²)−1` dividerat med `cosh(R)−1`. Dessa radiella viktningar skiljer sig. Träningsmåttet är diskret och inte ett kontinuerligt certifikat.

## 5. Validering och robusthet

Valideringsmängden består av exakt 10 000 inre punkter med hyperbolisk areafördelning. Generera Sobolpar `(a_i,b_i)∈[0,1)^2`; transformera `ρ_i=arcosh(1+a_i(cosh R−1))`, `θ_i=2πb_i`, `w_i=tanh(ρ_i/2)exp(jθ_i)`, `Z_i=Z0(1+w_i)/(1−w_i)`. Detta är arealikformigt eftersom `P(ρ≤r)=(cosh r−1)/(cosh R−1)` och vinkeln är likformig. Sobolvärden ligger i `[0,1)`, så `ρ_i<R`; valideringspunkterna är strikt inre. Randpunkter ingår inte bland de 10 000; de 64 deterministiska träningsrandpunkterna redovisas separat och används inte för parameterurval.

Låst generator: CPython 3.14.0, NumPy 2.5.5 och SciPy 1.18.1; `scipy.stats.qmc.Sobol(d=2,scramble=True,bits=32,rng=numpy.random.Generator(numpy.random.PCG64(271828)))`, följt av exakt `.random(10000)` i genererad ordning. Scramble är SciPy:s LMS plus digital shift. Eftersom 10 000 inte är en tvåpotens åberopas inte Sobols `random_base2`-balansgaranti. OS/arkitektur och beroendemanifest sparas.

Verifieringsskriptet `verify_benchmark.py` genererade sekvensen i två separata processer. De ordnade Sobolparen var bitvis identiska; båda körningarna gav SHA-256 `22dcb168c910131a4ea522f5198942e4bea092db96a2ecc021101a02b0a9f543` efter serialisering som little-endian IEEE-754 binary64. De transformerade ordnade `(Re Z, Im Z)`-koordinaternas SHA-256, serialiserade på samma sätt i radordning, är `6a1ef40786e8f148ce3c4732a3f72c7e2cc2e43a709398b7797b92f1b26fb8a1`. Miljö: CPython 3.14.0, NumPy 2.5.5, SciPy 1.18.1, macOS 27.2.1 arm64; Sobolens dtype `float64`, lastkoordinaternas dtype `complex128`, antal 10 000. Kontroll av `0≤a,b<1`, ändlighet, `ρ<R` och `ρH(Z_i,Z0)≤R+1e−12` passerade; minsta/största genererade ρ var `0.004989621593150895` / `0.49999506153181755`. Ω_val får inte användas för parameter-, restart- eller hyperparameterurval eller stoppbeslut.

Komponentrobusthet rapporteras efter nominellt urval: 200 parade drag med PCG64-frön `314159,…,314358`, samma indexerade perturbationer för båda familjerna. För varje drag skapas `Generator(PCG64(seed))`; generera 34 standardnormaler i fast ordning `L1,L2,Q1,Q2`, därefter varje sexvektor `Ron`, `RC`, `Coff`, `Goff` i den ordningen och till sist sex `ΔC` i bitordning. Klipp standardnormalerna till `[-3,3]`. Transformera komponenten `x` som `μ_x(1+CV_x z)`; `ΔC` utgår från kandidatens greninkrement och normaliseras sedan per bank till exakt banktotal. Samma seed ger samma standardnormalvektor för båda familjerna. För varje drag beräknas `J_val=min_f min_{Z∈Ω_val} max_k T_k`. Ingen efterkalibrering. Variationerna är syntetiska, inte uppmätta toleranser.

## 6. Likvärdig framtida optimeringsbudget

Ingen optimering körs i denna protokolluppgift. Framtida optimerare: `scipy.optimize.differential_evolution` i SciPy 1.18.1, Storn–Price `best1bin`, minimera `−J_train`, `mutation=0.5`, `recombination=0.7`, `tol=0`, `atol=0`, `polish=False`, `updating="immediate"`, `workers=1`, `vectorized=False`. Parametervektorn är normaliserad till `[0,1]^d`: binär `d=2` (L1,L2); icke-binär `d=5` (L1,L2 och tre bankandelar). L avbildas linjärt till `[0.5,5.0] nH`; bankandel `r=0.2+0.6q` ger `ΔC1=1.8pF·r`, `ΔC2=1.8pF·(1−r)`.

Kör alla 20 parade frön `101–120` i stigande ordning. Per frö initieras en `64×d` population med `qmc.Sobol(d=d,scramble=True,bits=32,rng=Generator(PCG64(seed))).random_base2(6)`; skicka matrisen som `init` till DE. DE får en separat `Generator(PCG64(seed))`. Kör högst 14 generationer: `(1+14)×64=960` anrop per frö och högst 19 200 per familj. Stoppa ett frö efter fem hela generationer i följd där förbättringen av bästa giltiga J_train är strikt mindre än `1e−5`, eller när SciPy:s nollspridningsregel med `tol=atol=0` utlöses; samtliga 20 frön körs om inte användaren avbryter. Ingen väggtidscap används; faktisk tid rapporteras. Inom generationer bestäms uppdateringsordning och exakta energilikheter av den versionslåsta SciPy-implementationen och dess RNG-ström.

Varje objektutvärderingsförsök räknas mot budgeten, även ogiltiga parametrar, exceptions, NaN/Inf eller passivitetsfel. Sådan kandidat får `+1` som minimeringsvärde (giltiga `−J∈[−(1+1e−10),0]`), loggas med orsak och blir aldrig incumbent. Om ett frö saknar giltig kandidat rapporteras det som misslyckat utan fabricerat resultat; gå vidare till nästa frö. Avbrutet ofullständigt anrop räknas också som försök. Mellan slutkandidater väljs lägsta `−J_train`; vid skillnad ≤`1e−12` vinner lexikografiskt minsta normaliserade parametervektor, därefter lägsta frö. Körningen är deterministisk endast med låst miljö, seriell exekvering och samma plattform. Global optimalitet garanteras inte.

Budgetregressionen i `verify_benchmark.py` använder endast en syntetisk, trivial målfunktion och kör två gånger per kombination av dimension `{2,5}` och frö `{101,120}`. Samtliga dubblerade körningar gav identiska x, målfunktionsvärde och anropsantal. Anropsantal var 576 (d=2, båda frön), 896 (d=5, frö 101) och 960 (d=5, frö 120); SciPy `nfev` matchade räknaren. `polish=False`, så inga polish-anrop tillkommer. Ingen kretsmodell importerades.

## 7. Tillståndsräkning och obligatorisk rapportering

Rapportera per familj och slutlig kandidat:

1. `J_train` och `J_val`.
2. Nominella kodantal (förväntat 64).
3. Numeriskt distinkta tillstånd: representativ ABCD-gruppering över samtliga tre frekvenser med modellens toleranser (`abs A,D=1e-10`, `abs B=1e-8 Ω`, `abs C=1e-10 S`, `rel=1e-8`); redovisa också toleranserna.
4. Täckningsförbättrande tillstånd per frekvens. Definiera `G_fk(Z)=T_k(Z,f)−max_{j≠k}T_j(Z,f)`. Ett par `(f,k)` räknas om `G_fk>1e−10` vid minst en valideringspunkt. Redovisa antal bästa punkter per `(f,k)` och unika koder poolade över frekvens separat.
5. Fördelning av `T_best,f(Z)=max_k T_k(Z,f)` separat per frekvens: minimum, 1:a, 5:e, 50:e, 95:e, 99:e percentil och medelvärde över valideringspunkterna. Redovisa även minsta frekvensspecifika valideringsvärde; poola aldrig frekvenser.
6. Robusthetsfördelning över variationer: median, 5:e percentil och minimum för `J_val` per drag.
7. Väggtid, antal fullständiga funktionsutvärderingar, antal kandidatpunkter som avvisats av begränsningar, metod och frön.

Nominella koder, numerisk ABCD-ekvivalens och empiriskt täckningsbidrag får inte blandas ihop. Empiriska förbättringsräkningar är inte ett bevis för nödvändighet eller global täckningsoptimalitet.

## 8. Osäkerhet och numeriska regler

Beräkningar använder IEEE-754 dubbelprecision. Inmatade värden måste vara ändliga; passivitetsvillkor och R-003B:s `T_max≤1` kontrolleras med tolerans `1e-10`. `J` är dimensionslös; jämförelse mellan kandidater sker med `1e-5` stoppgräns. Kodmatriser gruppering använder toleranserna i avsnitt 7. Rutnäts-/valideringsdubbletter använder angiven koordinattolerans. Spara rådata med tillräckliga siffror för reproduktion och redovisa både maximal direkt-ABCD mot faktorerad-effekt residual där den kontrollen ingår.

R-003B@1.0 får endast åberopas för fixerad frekvens och tillstånd, en linjär passiv tvåport med ändlig giltig ABCD-representation och icke-noll framåtriktad transmission, `|Vs|>0`, `Rs>0`, `Re(ZL)>0` samt `ηmin>0`. Det gäller även att passivitetsvillkoret avser hela positiva-real-lastdomänen. Fixturens modell är strukturellt passiv under sina syntetiska komponentmodeller, men en framtida uppmätt eller approximerad ABCD-modell måste separat kontrolleras för passivitet, giltig representation och frekvensgiltighet. Stickprov ersätter inte detta villkor.

## 9. Framtida rigorös kontinuerlig certifiering

v1.0d implementerar **inte** kontinuerlig täckningscertifiering. Föreslagen framtida metod: vid varje fixerad frekvens, partitionera `Ω` i delceller och beräkna verifierade intervallgränser för varje `T_k` med utåtriktad avrundning/interval-ABCD-propagation. För varje cell, certifiera undre/övre gränser för `max_k T_k`; ta därefter yttre minimum över frekvenser. Fortsätt branch-and-bound tills globalt gap är högst förregistrerad `ε_cert=1e-4` eller till dokumenterad resursgräns. Redovisa gap, cellantal, avrundningsbibliotek och hantering av poler/degenererade ABCD-fall. Om det inte slutförs ska resultatet fortsatt kallas rutnäts-/stickprovsestimat.

## 10. Förregistrering, låsning och revisionspolicy

En körning får börja först när granskaren har låst följande i versionshanterad protokollrevision: topologi och bitmappning, familjedefinitioner och delmängdsbevis, alla komponentbudgetar/intervall/parasitmodeller, `Ω` och radie, frekvenser, train/validation-generatorer och frön, objektfunktion och `T`-definition, toleranser, optimeringsmetod/budget/stoppvillkor, robusthetsmodell samt rapportformat. Hashar för modellversion, konfiguration, optimerare och beroenden sparas med resultaten.

Ändringar efter låsning kräver nytt protokollversions-ID, motivering, tidsstämpel och diff; resultat från olika protokollversioner får inte presenteras som direkt likvärdiga. Endast metadata-/textfel som inte ändrar mängder, begränsningar, data eller beräkningsmetod får korrigeras utan ny benchmarkrevision, och korrigeringen loggas.

## 11. Val, motiv och begränsningar

Radie 0.5 kring 50 Ω är ett syntetiskt lastområde, inte ett uppmätt antennlastmoln. Samma banktotal, switchpositioner, parasiter, Q, topologi och kretsbegränsningar används i båda familjerna. Jämförelsen är rättvis endast inom denna syntetiska, kapacitansbudgeterade kretsmodell. Kapacitanssumma är inte en fysisk areamodell; fysisk areaparitet, fysisk hårdvaruöverlägsenhet och mätprestanda hävdas inte. Fasta parasiter hålls oberoende av valda kapacitansvikter, så resultat gäller under det antagandet. Induktor- och kapacitansintervallen är protokollval, inte uppmätta gränser. Spännings-/strömgränser, switching, brusfaktor, självresonans, koppling, olinjäriteter, processkorrelation och styrenhetskostnader ingår inte. Global optimalitet, kontinuerlig certifiering och hårdvaruvalidering återstår.

## Källor

- `04_Simulations/switched_bank_v09/model.py`, `benchmark_fixture.py`, `test_model.py` och `README.md`.
- `04_Simulations/switched_bank_v09/verify_benchmark.py` utför endast Sobol-, objektivordnings- och syntetiska budgetkontroller; den importerar inte kretsmodellen.
- Manuskriptet `09_Source_Material/Manuscripts/IEEE_Switched_Bank_Matching_Manuscript.docx`, avsnitt IV–VI (källfilen är lokal och lämnas utanför Git enligt arbetsinstruktionen).
- `02_Research_Tracks/ABCD_COVERAGE_V08.md`, R-003B@1.0, samt `03_Results_Registry/RESULTS.md` och `DEPENDENCIES.md` för uttryck och giltighetsvillkor.
