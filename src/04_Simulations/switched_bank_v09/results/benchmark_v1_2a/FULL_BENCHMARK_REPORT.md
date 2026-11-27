# Full benchmark v1.2a

Protokollstyrd syntetisk jämförelse; rapporten gör inga anspråk på global optimalitet, kontinuerligt certifierad täckning eller uppmätt hårdvaruprestanda.

## Genomförande

- 40 officiella körningar: 20 parade frön 101–120 × binary/nonbinary.
- DE-utvärderingar: 35,712 totalt; 384–960 per körning; maxgränsen 960 hölls i alla körningar. Binary: 17,920. Nonbinary: 17,792.
- Samma låsta träningsmängd, tre frekvenser och 64 switchkoder; validering kördes först efter att DE slutvektorn var låst.
- Ogiltiga kandidater: 0. Förväntade numeriska fel: 0.

## J över de 20 körningarna

| Mått | Familj | Medel | Median | Min | Max | Spridning |
|---|---|---:|---:|---:|---:|---:|
| J_train | binary | 0.951704209 | 0.951711234 | 0.951595241 | 0.951712903 | 0.000117663 |
| J_train | nonbinary | 0.952309781 | 0.952405393 | 0.951861685 | 0.952487203 | 0.000625518 |
| J_validation | binary | 0.951533083 | 0.951536635 | 0.951450226 | 0.951564368 | 0.000114142 |
| J_validation | nonbinary | 0.952180096 | 0.952297113 | 0.951519035 | 0.952478030 | 0.000958995 |

### Parade skillnader (nonbinary − binary)

| Mått | Medel | Median | Min | Max | Spridning |
|---|---:|---:|---:|---:|---:|
| J_train | 0.000605572 | 0.000693609 | 0.000150867 | 0.000875854 | 0.000724987 |
| J_validation | 0.000647013 | 0.000763792 | -0.000021828 | 0.001027804 | 0.001049632 |

## Resultat per frekvens

| GHz | J_train binary medel | J_train nonbinary medel | Parade ΔJ_train medel [min, max] | J_val binary medel | J_val nonbinary medel | Parade ΔJ_val medel [min, max] |
|---:|---:|---:|---:|---:|---:|---:|
| 0.9 | 0.951709850 | 0.952318813 | 0.000608963 [0.000150867, 0.000820857] | 0.951573763 | 0.952280293 | 0.000706530 [0.000292313, 0.000981054] |
| 1.0 | 0.953052630 | 0.953585975 | 0.000533345 [-0.000839138, 0.001015643] | 0.952972275 | 0.953753202 | 0.000780928 [-0.000367658, 0.001124548] |
| 1.1 | 0.951704592 | 0.952386562 | 0.000681970 [0.000284603, 0.000963769] | 0.951533083 | 0.952228733 | 0.000695650 [-0.000021828, 0.001057312] |

## Träningsvalda bästa kandidater

### binary

- Frö 110; normaliserad vektor: `[0.11570036971667441, 0.7666638263826737]`.
- Fysiskt: L1=1.020652 nH, L2=3.949987 nH; (ΔC1, ΔC2) per bank i pF: `[(0.6, 1.2), (0.6, 1.2), (0.6, 1.2)]`.
- J_train=0.951712903; per frekvens `[0.9517130251766187, 0.9530568597036063, 0.9517129033260333]`.
- Motsvarande J_validation=0.951536943; per frekvens `[0.9515776489774761, 0.9529765335327081, 0.9515369432300189]`.

### nonbinary

- Frö 102; normaliserad vektor: `[0.0015226227801600212, 0.844168966870018, 0.9292587389296059, 0.6636193080399604, 0.311842212873653]`.
- Fysiskt: L1=0.506852 nH, L2=4.298760 nH; (ΔC1, ΔC2) per bank i pF: `[(1.3635994380439742, 0.4364005619560258), (1.0767088526831572, 0.7232911473168427), (0.6967895899035453, 1.1032104100964548)]`.
- J_train=0.952487203; per frekvens `[0.9524965978823289, 0.9540726368582206, 0.9524872026962697]`.
- Motsvarande J_validation=0.952286025; per frekvens `[0.9523936662991208, 0.9540039154891969, 0.952286024928671]`.

## Tillstånd och robusthetsanalys

| Familj | Distinkta ABCD-tillstånd av 64 | Frekvens/kod-par med valideringsbidrag | Unika bidragande koder | Robusthetsdrag | J_val median | 5:e percentil | Minimum |
|---|---:|---:|---:|---:|---:|---:|---:|
| binary | 64 | 116 | 43 | 200 | 0.950249231 | 0.945854580 | 0.942826725 |
| nonbinary | 64 | 124 | 47 | 200 | 0.950803979 | 0.945270568 | 0.940701293 |

Tillståndsekvivalens använde `abs(A,D)=1e-10`, `abs(B)=1e-8 Ω`, `abs(C)=1e-10 S`, relativ tolerans `1e-8`. Valideringsfördelningar för bästa kod per frekvens, kodvisa bästa punkter, bidragande koder, träningsrandens minimum och samtliga robusthetsdrag finns i JSON-rapporten.

### Separat binär inbäddningsreferens

Binary-kandidaten från frö 110 inbäddades separat i nonbinary-familjen. Skillnaderna blev exakt ΔJ_train=0.0 och ΔJ_validation=0.0. Denna kontroll ingår inte i råa DE-jämförelser.

## Reproducerbarhet och kontroller

- Git commit: `9bc2c0eff270b3fe19cb072ba6bed4fe0eef85ce`.
- Miljö: Python 3.14.0, NumPy 2.5.5, SciPy 1.18.1; macOS-27.2.1-arm64-arm-64bit-Mach-O (arm64).
- benchmark_config.json SHA-256: `83eb765dc0fb5b8803e8bc07c4ea4a69f2e4808fc1a623f51f1ffb664fec40d7`.
- Alla 40 körningsfiler finns, inklusive parametervektorer och kandidathistorik, J_train per frekvens, J_validation per frekvens, nfev och extern räknare, stopporsak, tider, felräkning och fel-logg.
- 41 switched-bank-tester och 43 consistency_engine-tester passerade. `git diff --check` passerade. Låsta källfiler är oförändrade.
- Två förväntade SciPy-varningar gäller att 10 000 Sobol-punkter inte är en tvåpotens; konfigurationen och protokollet låser uttryckligen `.random(10000)`.
- En första, icke-final budgetrevisionsserie med 19 checkpoints sparades i `aborted_attempt_01/`; den innehöll extra efteroptimerad J_train-omräkning och är uttryckligen exkluderad från officiella totalsiffror. Den officiella serien kördes om korrekt.

## Filer

- `FULL_BENCHMARK_REPORT.json`: komplett analys, per-frekvensstatistik, 40 parvisa skillnader, 400 robusthetsdrag och tillståndsdata.
- `binary_seed_101.json` … `binary_seed_120.json` och `nonbinary_seed_101.json` … `nonbinary_seed_120.json`: atomärt sparade individuella körningar.
- `aborted_attempt_01/`: bevarad, ej officiell första revisionsserie.
