# Call Center Workforce Management Analytics

[![ci](https://github.com/xrpapak/call-center-wfm/actions/workflows/ci.yml/badge.svg)](https://github.com/xrpapak/call-center-wfm/actions/workflows/ci.yml)

**Author:** Christos Papakostas · **Stack:** Python · DuckDB · SQL · Erlang C/A · Streamlit · Tableau

> **Abstract (EN).** A workforce-management analytics project on 1,251 days of call
> center operations (248,373 calls). It replaces ad-hoc staffing formulas with Erlang
> queueing models, attaches confidence intervals to every headline KPI, backtests demand
> forecasts against naive baselines, prices service level in euros, and ships 64
> catalogued business questions that are executed and verified in CI.

---

## Τι κάνει το project

Αφετηρία ήταν ένα ημερήσιο extract με 1.251 γραμμές και εννέα στήλες. Πάνω σε αυτό
χτίστηκε ένα πλήρες pipeline: στοιχειοθέτηση → μοντέλα ουρών → στατιστική επαγωγή →
marts σε SQL → dashboard → αναφορές. Κάθε νούμερο στο README παράγεται από κώδικα που
τρέχει με μία εντολή.

```
data/raw/*.csv
      │  wfm.metrics        καθαρισμός, parsing διαρκειών, KPIs
      ▼
data/processed/daily_enriched.parquet
      │  sql/00_staging → 10_intermediate → 20_marts      (DuckDB)
      ▼
marts + reports/*.csv + reports/questions/Q01..Q64.csv
      │
      ├── dashboard/app.py        Streamlit, 5 tabs
      └── docs/QUESTIONS.md       64 ερωτήματα με απαντήσεις
```

## Γρήγορη εκκίνηση

```bash
make setup       # venv + dependencies
make pipeline    # parquet, marts, 64 απαντήσεις, reports
make test        # 23 tests
make dashboard   # Streamlit στο :8501
```

## Αποτελέσματα

| KPI | Τιμή | Σχόλιο |
|---|---|---|
| Ημέρες / κλήσεις | 1.251 / 248.373 | 27.139 εγκαταλελειμμένες |
| Μέσο SLA (80/20) | **70,87%** | 95% CI 69,80–71,85 |
| Ημέρες που πιάνουν τον στόχο | **36,6%** | δίτιμο test έναντι 80%: p ≈ 4·10⁻²⁴⁴ |
| Μέση εγκατάλειψη | **7,31%** | 95% CI 6,86–7,82 |
| Μέση αναμονή (ASA) | 24,9 δευτ. | μέσος χρόνος ομιλίας 157,6 δευτ. |
| Προσφορά φόρτου | 1,11 Erlangs | υπόθεση 8ωρης λειτουργίας |
| Απαιτούμενο vs εκτιμώμενο προσωπικό | 2,99 vs 2,88 | έλλειμμα 0,11 ατόμων/ημέρα |
| Πληρότητα | 35,0% | χαμηλή — δείκτης υπερστελέχωσης σε ήπιες ημέρες |
| Συσχέτιση αναμονής–SLA | **−0,676** | Spearman, CI −0,708…−0,638 |

**Πρόβλεψη.** Σε rolling-origin backtest 250 ημερών, το Holt-Winters κερδίζει με
WAPE **37,6%** έναντι **53,5%** του naive — δηλαδή η εποχικότητα προσθέτει πραγματική
πληροφορία και δεν είναι διακοσμητική.

**Σενάρια όγκου.** Με congelé προσωπικό, το μέσο SLA πέφτει από 87,9% (×1,0) σε
79,3% (×1,25), 69,6% (×1,5) και 50,2% (×2,0). Το 22,7% των ημερών πιάνει τον στόχο στο
διπλάσιο φόρτο.

**Κόστος.** Με 18 €/ώρα agent, 25 € ανά εγκατάλειψη και 0,40 €/λεπτό αναμονής, το
κόστος βελτιστοποίησης διαφέρει κατά **47.515 €/έτος** σε 250 εργάσιμες ημέρες, με
υπερβολική στελέχωση σε 931 από τις 1.251 ημέρες.

**Ανωμαλίες.** 19 ημέρες με ακραίο SLA (robust z > 3,5), 25 πολυμεταβλητές ανωμαλίες
(Isolation Forest) και 54 σημεία αλλαγής καθεστώτος (CUSUM).

## Διορθώσεις στη μεθοδολογία της πρώτης έκδοσης

Η πρώτη έκδοση είχε πέντε σιωπηλές παραδοχές που δεν στέκουν. Καταγράφονται εδώ γιατί
η αναγνώριση λάθους σε δικό σου παραδοτέο είναι μέρος της δουλειάς.

| Πριν | Πρόβλημα | Τώρα |
|---|---|---|
| `CEIL((talk + wait) / 1800)` ως «required agents» | Διαίρεση δευτερολέπτων με δευτερόλεπτα — δεν είναι αριθμός ατόμων | Erlang C: μικρότερο ακέραιο `c` με `SL(20s) ≥ 80%` |
| `service_level + 0.05` για «+1 agent» | Σταθερό όφελος 5 μ.β. ανεξαρτήτως φόρτου | Πραγματική καμπύλη SLA ανά headcount, μη γραμμική |
| `required_agents - available_agents` | Η στήλη `available_agents` ήταν σταθερά 10 σε όλο το dataset | `implied_agents` ανάγεται ανά ημέρα από το παρατηρούμενο SLA |
| Ανωμαλίες με 2σ | Η κατανομή SLA είναι ασύμμετρη· το 2σ σημαίνει διαφορετικά πράγματα σε κάθε ουρά | Robust z (MAD) + Isolation Forest + CUSUM |
| «Καμία υποστελέχωση στο +50%» | Σύγκριση με σταθερό 10 που δεν προερχόταν από τα δεδομένα | Σενάρια Erlang με ρητή επαναδιαστασιολόγηση |

**Νέο εύρημα: το Erlang C είναι αισιόδοξο κατά 15,0 μ.β.** Στο εκτιμώμενο προσωπικό
των 3 ατόμων, το μοντέλο προβλέπει 85,9% SLA ενώ παρατηρούνται 70,9%. Η διαφορά είναι
αναμενόμενη: το dataset δεν περιέχει after-call work ούτε intraday μεταβλητότητα, δύο
παράγοντες που το M/M/c δεν βλέπει. Τα σενάρια διαβάζονται ως **σχετικά**, όχι απόλυτα.

## Τεχνολογίες

- **DuckDB** ως τοπική αποθήκη analytics — SQL marts χωρίς cloud κόστος, ίδιο SQL με BigQuery.
- **Erlang B / C / A** υλοποιημένα από την αρχή (`wfm/erlang.py`), με το M/M/c+M να λύνεται
  μέσω level-crossing· ελέγχονται με 13 tests, μεταξύ τους η σύγκλιση σε Erlang C όταν το
  ποσοστό εγκατάλειψης είναι μηδέν.
- **statsmodels / scikit-learn** για Holt-Winters, SARIMAX, Isolation Forest.
- **scipy.stats** για bootstrap, δίτιμα tests, Mann-Whitney, rank-biserial.
- **Streamlit + Plotly** για το dashboard, **pytest** για 23 tests, **GitHub Actions** για CI.

## Δομή

```
src/wfm/         erlang.py metrics.py stats.py forecast.py anomaly.py cost.py simulate.py questions.py
sql/             00_staging · 10_intermediate · 20_marts · questions/ (64 ερωτήματα)
dashboard/       app.py
tests/           test_erlang.py · test_pipeline.py
docs/            QUESTIONS.md
pipeline.py      μία εντολή, όλα τα παραπάνω
```

## Περιορισμοί

Το dataset είναι ημερήσια συγκέντρωση χωρίς χρονικές σημάνσεις και χωρίς πλήθος agents.
Τα συμπεράσματα είναι έγκυρα σε επίπεδο ημέρας και σε **σχετικές** συγκρίσεις· δεν
υποκαθιστούν interval-level staffing. Η πλήρης λίστα με το τι δεν μπορεί να απαντηθεί
είναι στο [`docs/QUESTIONS.md`](docs/QUESTIONS.md).

## Επόμενα βήματα

1. Interval-level extract (15 λεπτά) για πραγματικό intraday staffing και adherence.
2. Πλήθος agents ανά ημέρα, ώστε το `implied_agents` να αντικατασταθεί από μέτρηση.
3. After-call work, για να κλείσει το χάσμα calibration των 15 μ.β.
4. dbt-duckdb για lineage και tests στα marts.
