import pandas as pd
import numpy as np
import pickle
from sklearn.metrics.pairwise import cosine_similarity

with open('split_data.pkl','rb') as f:
    sd = pickle.load(f)
patients, items = sd['patients'], sd['items']
p_idx, i_idx = sd['p_idx'], sd['i_idx']
U_train = sd['U_train']
train_df = sd['train_df']

profile = pd.read_pickle('patient_profiles.pkl').reindex(patients)
item_features = pd.read_pickle('item_features.pkl').reindex(items)

cond_cols = [c for c in profile.columns if c.startswith('COND__')]
assert all(c in item_features.columns for c in cond_cols)

# --- Patient side of the shared CBF space: patient's own clinical condition profile
# (equation 1: C_i component of P_i) + their historical mix of intervention types
# (captured only from TRAIN interactions, to avoid leaking test labels) ---
patient_cond = profile[cond_cols].values

type_map = {}
item_cat = pd.read_pickle('item_catalog.pkl').set_index('ITEM_ID')['SOURCE_TYPE']
for src in ['careplan','medication','procedure']:
    type_map[src] = np.array([1.0 if item_cat.get(it) == src else 0.0 for it in items])

patient_type_pref = np.zeros((len(patients), 3))
for pat, grp in train_df.groupby('PATIENT'):
    counts = grp['ITEM_ID'].map(item_cat).value_counts()
    total = counts.sum()
    row = p_idx[pat]
    for k, src in enumerate(['careplan','medication','procedure']):
        patient_type_pref[row, k] = counts.get(src, 0) / total if total else 0

patient_cbf_vec = np.hstack([patient_cond, patient_type_pref])  # (m, 204+3)

item_cond = item_features[cond_cols].values
item_src = item_features[['SRC_careplan','SRC_medication','SRC_procedure']].values
item_cbf_vec = np.hstack([item_cond, item_src])  # (n, 204+3)

CBF_scores = cosine_similarity(patient_cbf_vec, item_cbf_vec)  # (m, n)
CBF_scores = np.nan_to_num(CBF_scores)

print('CBF score matrix shape:', CBF_scores.shape)
print('CBF score stats -> min:', CBF_scores.min(), 'max:', CBF_scores.max(), 'mean:', CBF_scores.mean())

np.save('cbf_scores.npy', CBF_scores)
print('Saved cbf_scores.npy')
