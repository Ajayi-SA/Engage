# Project Code Bundle
Transforming Digital Healthcare with AI-Assisted Recommendation Systems for Personalized Patient Engagement

This bundle contains all code written for the project: the data/model pipeline, the Engage
prototype application, and the scripts used to generate the Word document deliverables.

## Requirements
- Python 3.10+ with: `pandas`, `numpy`, `scikit-learn`, `matplotlib`
  (`pip install pandas numpy scikit-learn matplotlib`)
- Node.js with the `docx` npm package, for `document_generation/`
  (`npm install docx`)
- The Synthea sample data CSVs (patients.csv, conditions.csv, careplans.csv, medications.csv,
  procedures.csv, encounters.csv, etc.) in a `synthea_data/` folder alongside `data_pipeline/`.
- A modern browser to open `Engage_Prototype.html` (no server required).
- (Optional, for automated testing) `pip install playwright && playwright install chromium`

## 1. data_pipeline/  \u2014 model training & evaluation
Run in order from a working directory containing `synthea_data/`:

| Script | Purpose |
|---|---|
| `step1_build_catalog.py` | Combines care plans, medications, and procedures into one 418-item intervention catalog. |
| `step2_patient_profiles.py` | Builds normalised patient profile vectors (demographics + 201-condition history). |
| `step3_item_features.py` | Builds item content-feature vectors (condition + source-type) sharing the patient profile's feature space. |
| `step4_train_test_split.py` | Builds the 80/20 leave-out split and binary patient\u2013item interaction matrix. |
| `step5_cbf_model.py` | Computes Content-Based Filtering scores (cosine similarity). |
| `step6_cf_model.py` | Computes Collaborative Filtering scores (15-nearest-neighbour, user-based). |
| `metrics.py` | Precision@K / Recall@K / NDCG@K / Hit Ratio@K implementation (imported by step7). |
| `step7_hybrid_and_evaluate.py` | Tunes the Hybrid \u03b1 via 5-fold CV, then evaluates all three models at K = 5, 10, 20. Writes `final_results.csv`. |
| `step8_charts.py` | Generates all EDA and evaluation figures used in Chapter IV. |
| `step9_export_app_data.py` | Exports the JSON payload (`app_data.json`) consumed by the Engage prototype. |
| `step10_additional_results.py` | Generates the supplementary analysis used in the Supporting Document (score distribution, coverage analysis, top-10 recommended interventions). |
| `step11_diagrams.py` | Generates the System Architecture and Project Lifecycle diagrams. |

Each script reads the `.pkl` / `.npy` files written by the previous ones, so run them in the
order listed the first time.

## 2. prototype/  \u2014 the Engage application
| File | Purpose |
|---|---|
| `app_template.html` | HTML structure + full CSS design system, with `__APP_DATA__` / `__APP_JS__` placeholders. |
| `app_logic.js` | All application logic: role gate, Care Team console, Patient app, cold-start recommendation engine, local persistence. |
| `app_data.json` | Data payload produced by `step9_export_app_data.py` (113 patients, 418-item catalog, precomputed model scores, condition vocabulary). |
| `build_prototype.py` | Assembles the three files above into the final single-file `Engage_Prototype.html`. Run this after any change to the template, logic, or data. |
| `test_care_team.py` | Automated Playwright test: Care Team roster, recommendations, compare engines, system insights, patient enrollment. |
| `test_patient_path.py` | Automated Playwright test: patient sign-in, self-service intake, engagement actions, local-storage persistence. |
| `verify_app.py` | Basic smoke-test screenshots across the main views. |

To rebuild the prototype after editing:
```
python3 build_prototype.py
python3 test_care_team.py
python3 test_patient_path.py
```

## 3. document_generation/ \u2014 Word document builders
Each script uses the Node `docx` package to generate one deliverable. Run with `node <file>`.

| Script | Produces |
|---|---|
| `build_chapter4.js` | Chapter IV \u2014 Results and Discussion (data analysis, model implementation, evaluation, limitations). |
| `build_chapter5.js` | Chapter V \u2014 Summary, Conclusion, and Recommendations. |
| `build_supporting_doc.js` | The Supporting/Supplementary Material document (literature review, architecture, screenshots, V&V, ethics, etc.). Expects the figures referenced inside it (from `step8`, `step10`, `step11`, and the prototype screenshots) to be present in a `supp_shots/` / `figs/` folder as referenced in the script. |

## Suggested run order (from scratch)
1. `data_pipeline/step1` through `step9` (produces the trained models and `app_data.json`)
2. `prototype/build_prototype.py` (produces `Engage_Prototype.html`)
3. `prototype/test_care_team.py` and `test_patient_path.py` (verifies the prototype)
4. `data_pipeline/step10` and `step11` (produces supplementary figures/diagrams)
5. `document_generation/*.js` (produces the three Word documents)
