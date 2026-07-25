import pandas as pd
import numpy as np

DATA = 'synthea_data'

cp = pd.read_csv(f'{DATA}/careplans.csv')
med = pd.read_csv(f'{DATA}/medications.csv')
proc = pd.read_csv(f'{DATA}/procedures.csv')

# --- Standardize each source into a common schema ---
cp2 = cp.rename(columns={'PATIENT':'PATIENT','CODE':'CODE','DESCRIPTION':'DESCRIPTION',
                          'REASONCODE':'REASONCODE','REASONDESCRIPTION':'REASONDESCRIPTION',
                          'START':'START'})[['PATIENT','CODE','DESCRIPTION','REASONCODE','REASONDESCRIPTION','START']].copy()
cp2['SOURCE_TYPE'] = 'careplan'

med2 = med.rename(columns={'PATIENT':'PATIENT','CODE':'CODE','DESCRIPTION':'DESCRIPTION',
                            'REASONCODE':'REASONCODE','REASONDESCRIPTION':'REASONDESCRIPTION',
                            'START':'START'})[['PATIENT','CODE','DESCRIPTION','REASONCODE','REASONDESCRIPTION','START']].copy()
med2['SOURCE_TYPE'] = 'medication'

proc2 = proc.rename(columns={'PATIENT':'PATIENT','CODE':'CODE','DESCRIPTION':'DESCRIPTION',
                              'REASONCODE':'REASONCODE','REASONDESCRIPTION':'REASONDESCRIPTION',
                              'START':'START'})[['PATIENT','CODE','DESCRIPTION','REASONCODE','REASONDESCRIPTION','START']].copy()
proc2['SOURCE_TYPE'] = 'procedure'

interactions = pd.concat([cp2, med2, proc2], ignore_index=True)
interactions['ITEM_ID'] = interactions['SOURCE_TYPE'] + '_' + interactions['CODE'].astype(str)
interactions['START'] = pd.to_datetime(interactions['START'], errors='coerce', utc=True)

print('Total raw interaction rows:', len(interactions))
print('Unique patients with >=1 interaction:', interactions['PATIENT'].nunique())
print('Unique items (catalog size):', interactions['ITEM_ID'].nunique())

# Item catalog (one row per unique item)
item_catalog = (interactions
                 .sort_values('START')
                 .drop_duplicates('ITEM_ID', keep='first')
                 [['ITEM_ID','SOURCE_TYPE','CODE','DESCRIPTION','REASONCODE','REASONDESCRIPTION']]
                 .reset_index(drop=True))

print('\nItem catalog by source type:')
print(item_catalog['SOURCE_TYPE'].value_counts())

# distinct patient-item pairs (implicit feedback: did patient ever receive this item)
patient_item = interactions[['PATIENT','ITEM_ID','START']].drop_duplicates(['PATIENT','ITEM_ID'])
print('\nDistinct patient-item interaction pairs:', len(patient_item))
print('Avg items per patient:', patient_item.groupby('PATIENT').size().mean().round(2))
print('Median items per patient:', patient_item.groupby('PATIENT').size().median())

interactions.to_pickle('interactions_raw.pkl')
item_catalog.to_pickle('item_catalog.pkl')
patient_item.to_pickle('patient_item.pkl')
print('\nSaved: interactions_raw.pkl, item_catalog.pkl, patient_item.pkl')
