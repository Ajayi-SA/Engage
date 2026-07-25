import pandas as pd
import numpy as np
import pickle, json, re

with open('split_data.pkl','rb') as f:
    sd = pickle.load(f)
patients_ids, items_ids = sd['patients'], sd['items']
p_idx, i_idx = sd['p_idx'], sd['i_idx']
U_train = sd['U_train']

CBF = np.load('cbf_scores.npy')
CF = np.load('cf_scores.npy')
HYB = np.load('hybrid_scores.npy')

item_catalog = pd.read_pickle('item_catalog.pkl').set_index('ITEM_ID')
profile = pd.read_pickle('patient_profiles.pkl').reindex(patients_ids)
cond_cols = [c for c in profile.columns if c.startswith('COND__')]

patients_csv = pd.read_csv('synthea_data/patients.csv').set_index('Id')
conditions = pd.read_csv('synthea_data/conditions.csv')
train_df = sd['train_df']

def clean_name(n):
    return re.sub(r'\d+$', '', str(n))

def age_of(pid):
    bd = pd.to_datetime(patients_csv.loc[pid, 'BIRTHDATE'])
    return round((pd.Timestamp('2026-07-01') - bd).days / 365.25, 1)

# --- Patient records ---
patients_out = []
for pid in patients_ids:
    row = patients_csv.loc[pid]
    conds = conditions[conditions['PATIENT'] == pid]['DESCRIPTION'].unique().tolist()
    train_items = train_df[train_df['PATIENT'] == pid]['ITEM_ID'].tolist()
    current_care = []
    for it in train_items:
        if it in item_catalog.index:
            r = item_catalog.loc[it]
            current_care.append({
                'item_id': it,
                'desc': r['DESCRIPTION'],
                'type': r['SOURCE_TYPE']
            })
    patients_out.append({
        'id': pid,
        'name': f"{clean_name(row['FIRST'])} {clean_name(row['LAST'])}",
        'age': age_of(pid),
        'gender': row['GENDER'],
        'race': row['RACE'],
        'ethnicity': row['ETHNICITY'],
        'marital': row['MARITAL'] if pd.notna(row['MARITAL']) else 'Unknown',
        'conditions': conds,
        'n_conditions': len(conds),
        'current_care': current_care,
        'n_current_care': len(current_care)
    })

# --- Item catalog (for lookups) ---
items_out = {}
for it, r in item_catalog.iterrows():
    items_out[it] = {
        'desc': r['DESCRIPTION'],
        'type': r['SOURCE_TYPE'],
        'reason': r['REASONDESCRIPTION'] if pd.notna(r['REASONDESCRIPTION']) else None
    }

# --- Recommendations per patient per model (top 8, excluding already-received items) ---
TOP_N = 8
model_matrices = {'cbf': CBF, 'cf': CF, 'hybrid': HYB}
recommendations = {}

patient_cond_matrix = profile[cond_cols].values  # for CBF rationale matching
item_cond_lookup = pd.read_pickle('item_features.pkl').reindex(items_ids)[cond_cols].values

for pid in patients_ids:
    row_i = p_idx[pid]
    recs_for_patient = {}
    for model_name, M in model_matrices.items():
        scores = M[row_i].copy()
        scores[U_train[row_i] > 0] = -np.inf
        ranking = np.argsort(scores)[::-1][:TOP_N]
        recs = []
        for rank, j in enumerate(ranking, start=1):
            if scores[j] == -np.inf:
                continue
            item_id = items_ids[j]
            entry = {
                'rank': rank,
                'item_id': item_id,
                'desc': items_out[item_id]['desc'],
                'type': items_out[item_id]['type'],
                'score': round(float(scores[j]), 4)
            }
            if model_name == 'cbf':
                # rationale: shared condition categories between patient and item
                shared = np.where((patient_cond_matrix[row_i] > 0) & (item_cond_lookup[j] > 0))[0]
                shared_conds = [cond_cols[k].replace('COND__', '') for k in shared]
                entry['matched_conditions'] = shared_conds[:3]
            recs.append(entry)
        recs_for_patient[model_name] = recs
    recommendations[pid] = recs_for_patient

# --- Overall metrics table (from earlier evaluation) ---
results_df = pd.read_csv('final_results.csv')
metrics_table = results_df.to_dict(orient='records')

with open('hybrid_alpha.pkl','rb') as f:
    hyb_meta = pickle.load(f)

alpha_curve = [{'alpha': round(float(a), 2), 'ndcg': round(float(v), 4)}
               for a, v in sorted(hyb_meta['alpha_avg'].items())]

# Condition vocabulary (same space used for patient/item condition vectors) + each item's
# mapped reason index into that vocabulary, so brand-new patients can get a live,
# faithful cosine-similarity CBF score computed entirely client-side (no server, no retraining).
condition_vocab = [c.replace('COND__', '') for c in cond_cols]
cond_index = {name: i for i, name in enumerate(condition_vocab)}

items_reason_idx = {}
for it, r in item_catalog.iterrows():
    reason = r['REASONDESCRIPTION']
    items_reason_idx[it] = cond_index.get(reason, None) if pd.notna(reason) else None

for it in items_out:
    items_out[it]['reason_idx'] = items_reason_idx.get(it, None)

payload = {
    'patients': patients_out,
    'items': items_out,
    'recommendations': recommendations,
    'metrics_table': metrics_table,
    'alpha_curve': alpha_curve,
    'best_alpha': hyb_meta['best_alpha'],
    'catalog_size': len(items_ids),
    'catalog_breakdown': item_catalog['SOURCE_TYPE'].value_counts().to_dict(),
    'n_patients': len(patients_ids),
    'n_train_interactions': int(len(train_df)),
    'condition_vocab': condition_vocab,
}

with open('app_data.json', 'w') as f:
    json.dump(payload, f)

size_kb = len(json.dumps(payload)) / 1024
print(f"Exported app_data.json  (~{size_kb:.1f} KB)")
print("Patients:", len(patients_out))
print("Sample patient record:", json.dumps(patients_out[0], indent=2)[:600])
