# Fiskalizācijas sistēmas prototips

Bakalaura darba prototips, kas demonstrē  ierosinātā fiskalā risinājuma arhitektūru konceptuālā līmenī. Prototips sastāv no četriem moduļiem, kas komunicē savā starpā caur HTTP saskarni.

## Moduļi

| Modulis               | Valoda | Ports | Apraksts                         |
|-----------------------|--------|-------|----------------------------------|
| `fiscal_data_server/` | Python | 5000  | Fiskālo dokumentu glabātuve      |
| `ivid/`               | Python | 4000  | Valdības fiskālā iestāde         |
| `fp/`                 | Python | 3000  | Fiskālā programma                |
| `fp_rust/`            |  Rust  | 3001  | Fiskālā programma (Rust versija) |

## Programmēšanas valodu prasības

- Python 3.11+
- Rust (tikai `fp_rust` modulim) — https://rustup.rs

## Uzstādīšana

Lai darbinātu moduļus, vispirms ir nepieicešams uzinstalēt nepieciešamās Python bibliotēkas. To var ērti izdarīt, palaižot attiecīgo komandu no projekta saknes direktorijas:

```
pip install -r requirements.txt
```

Rust modulim:

```
cd fp_rust
cargo build --release
cd ..
```

## Sagaidāmo moduļu palaišana

Katrs modulis jāpalaiž atsevišķā terminālī. Secība ir svarīga.

**1. Fiskālo datu serveris**
```
python fiscal_data_server/main.py
```

**2. i.VID**
```
python ivid/main.py
```

**3. Fiskālā programma**
```
python fp/main.py
```

*(Rust alternatīva — ports 3001)*
```
fp_rust/target/release/fp_rust
```

Svarīgi, ka sākotnēji tiek izlemts kuru fiskālo programmas veidu darbināt. Abiem variantiem ir atšķirīgi porti, taču nav ieteicams vienlaicīgi tos darbināt, jo ir paredzēts, ka vienlaikus ir aktīvs fiskālais datu serveris, i.VID un viena no fiskālajām programmatūrām. Faktiski vienlaikus ir jādarbojas trīs moduļiem, neskatoties uz to, ka kopā ir izstrādāti četri moduļi.

## Arhitektūras demonstrācija ar diviem scenārijiem

Kad visi trīs paredzētie moduļi darbojas, var darbināt scenārijus (ieteicams pārliecināties, ka pos_simulator.py skriptā tiek norādīts pareizais fiskālās programmatūras moduļa ports. Portu numuri ir šī apraksta sākumā):

**Pamata scenārijs** — reģistrē kases aparātu, nosūta pirmo dokumentu un čeku, pēctam notiek validācija:
```
python pos_simulator.py
```

**Datu manipulācijas scenārijs** — modificē čeka dokumentu, kurš glabājas fiskālajā datu serverī un parāda, ka manipulācija tiek atklāta:
```
python tamper.py
```

> SVARĪGI: `tamper.py` paredz, ka `pos_simulator.py` jau ir izpildīts un eksistē dokuments nr. 2.

## Autors
Bakalaura darbs: TIEŠSAISTES FISKĀLĀ VALSTS INFORMĀCIJAS SISTĒMA

Kristofers Elvis Kirilovičs, kk22100

Zinātniskais vadītājs: Mg. sc. ing. Kārlis Mālnieks