import pandas as pd
import numpy as np

item_catalog = pd.read_pickle('item_catalog.pkl')
profile = pd.read_pickle('patient_profiles.pkl')

cond_cols = [c for c in profile.columns if c.startswith('COND__')]
top_conditions = [c.replace('COND__','') for c in cond_cols]

# Map each item's REASONDESCRIPTION to the same condition-category space used for patients
def map_reason(desc):
    # Return None (no clinical mapping) if there's no reason or it falls outside the
    # known condition vocabulary; these items get an all-zero condition vector and are
    # still distinguished via their SOURCE_TYPE features.
    if pd.isna(desc) or desc not in top_conditions:
        return None
    return desc

item_catalog['REASON_CAT'] = item_catalog['REASONDESCRIPTION'].apply(map_reason)

mapped = item_catalog.dropna(subset=['REASON_CAT']).set_index('ITEM_ID')['REASON_CAT']
item_cond = pd.get_dummies(mapped)
item_cond.columns = ['COND__' + c for c in item_cond.columns]
# reindex to the patient profile's full condition-column space AND to all catalog items
# (items with no clinical mapping get all zeros in these columns)
item_cond = item_cond.reindex(index=item_catalog['ITEM_ID'], columns=cond_cols, fill_value=0)

# source-type multi-hot (careplan/medication/procedure) as additional content features
source_dummies = pd.get_dummies(item_catalog.set_index('ITEM_ID')['SOURCE_TYPE'], prefix='SRC')

item_features = item_cond.join(source_dummies, how='left').fillna(0)

print('Item feature matrix shape:', item_features.shape)
print('Items with a mapped clinical condition:',
      (item_cond.sum(axis=1) > 0).sum(), '/', len(item_features))

item_features.to_pickle('item_features.pkl')
print('Saved item_features.pkl')
