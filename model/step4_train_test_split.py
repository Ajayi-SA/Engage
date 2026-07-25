import pandas as pd
import numpy as np

np.random.seed(42)

patient_item = pd.read_pickle('patient_item.pkl')
item_catalog = pd.read_pickle('item_catalog.pkl')

patients = sorted(patient_item['PATIENT'].unique())
items = sorted(item_catalog['ITEM_ID'].unique())
p_idx = {p: i for i, p in enumerate(patients)}
i_idx = {it: j for j, it in enumerate(items)}

TEST_FRAC = 0.20

train_rows, test_rows = [], []
for pat, grp in patient_item.groupby('PATIENT'):
    it_list = grp['ITEM_ID'].tolist()
    n = len(it_list)
    if n < 5:
        # too few interactions to meaningfully hold anything out -> all train
        train_rows.extend([(pat, it) for it in it_list])
        continue
    n_test = max(1, int(round(n * TEST_FRAC)))
    shuffled = np.random.permutation(it_list)
    test_items = shuffled[:n_test]
    train_items = shuffled[n_test:]
    train_rows.extend([(pat, it) for it in train_items])
    test_rows.extend([(pat, it) for it in test_items])

train_df = pd.DataFrame(train_rows, columns=['PATIENT','ITEM_ID'])
test_df = pd.DataFrame(test_rows, columns=['PATIENT','ITEM_ID'])

print('Train interactions:', len(train_df), ' Test interactions:', len(test_df))
print('Patients contributing to test set:', test_df['PATIENT'].nunique(), '/', len(patients))
print(f"Actual overall test fraction: {len(test_df) / (len(train_df)+len(test_df)):.3f}")

# Build binary interaction matrix U (train only) -> m patients x n items
U_train = np.zeros((len(patients), len(items)), dtype=np.float32)
for pat, it in train_df.itertuples(index=False):
    U_train[p_idx[pat], i_idx[it]] = 1.0

test_sets = {pat: set(grp['ITEM_ID']) for pat, grp in test_df.groupby('PATIENT')}

import pickle
with open('split_data.pkl','wb') as f:
    pickle.dump({
        'patients': patients, 'items': items, 'p_idx': p_idx, 'i_idx': i_idx,
        'U_train': U_train, 'train_df': train_df, 'test_df': test_df, 'test_sets': test_sets
    }, f)
print('Saved split_data.pkl')
print('U_train density:', (U_train.sum() / U_train.size))
