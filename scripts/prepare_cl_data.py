import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from skbio.stats.composition import clr, multi_replace

# Load data
metadata = pd.read_csv('hmp2_metadata.csv', low_memory=False)

# Filter for Metagenomics samples only
metadata_mgx = metadata[metadata['data_type'] == 'metagenomics'].copy()

# Select relevant columns
cols_to_keep = [
    'External ID', 'Participant ID', 'week_num', 'diagnosis', 'Antibiotics', 
    'site_sub_coll', 'Age at diagnosis', 'Chemotherapy', 
    'Immunosuppressants (e.g. oral corticosteroids)', 
    'General wellbeing', 'Abdominal pain', 'hbi', 'sccai', 
    'General well being over the past 24 hours', 'sex', 'fecalcal'
]
metadata_mgx = metadata_mgx[cols_to_keep].copy()

# Merge the two well-being columns (OR logic)
metadata_mgx['General wellbeing'] = metadata_mgx['General wellbeing'].fillna(metadata_mgx['General well being over the past 24 hours'])

# Drop the redundant column to keep the dataframe clean
metadata_mgx.drop(columns=['General well being over the past 24 hours'], inplace=True)

# Handle Duplicates: Keep the first occurrence per External ID
metadata_mgx = metadata_mgx.drop_duplicates(subset='External ID')
metadata_mgx.set_index('External ID', inplace=True)

# Encode Diagnosis (CD=1, UC=2, nonIBD=3)
# Note: It's often better to keep them as strings for clarity, but I will match your numeric format request
diagnosis_map = {'CD': 1, 'UC': 2, 'nonIBD': 3}
metadata_mgx['diagnosis_code'] = metadata_mgx['diagnosis'].map(diagnosis_map)

# Drop rows where diagnosis is missing or doesn't match the map
metadata_mgx = metadata_mgx.dropna(subset=['diagnosis_code'])

print(f"Metadata Shape: {metadata_mgx.shape}")
print(metadata_mgx['diagnosis'].value_counts())

mgx_raw = pd.read_table('taxonomic_profiles.tsv', low_memory=False)

# Filter for Species level only
mgx = mgx_raw[mgx_raw['#SampleID'].str.contains('s__') & 
              ~mgx_raw['#SampleID'].str.contains('t__') & 
              ~mgx_raw['#SampleID'].str.contains('unclassified')].copy()

mgx['species'] = mgx['#SampleID'].str.split('s__').str[1]
mgx.set_index('species', inplace=True)
mgx.drop(columns=['#SampleID'], inplace=True)
mgx = mgx.T


X_raw = mgx[mgx.columns].fillna(0)

# Abundance > 0.1% (0.001) in at least 2 samples
robust_mask = (X_raw > 0.001).sum(axis=0) >= 2

features_to_keep = X_raw.columns[robust_mask]
X_filtered = X_raw[features_to_keep]

print(f"Original features: {X_raw.shape[1]}")
print(f"Features after robust filtering: {X_filtered.shape[1]}")

# 1. Drop any sample (row) that is completely empty (sum = 0)
empty_samples = X_filtered.sum(axis=1) == 0
if empty_samples.any():
    print(f"Dropping {empty_samples.sum()} empty samples.")
    X_filtered = X_filtered[~empty_samples]
    # Keep metadata aligned
    X_filtered = X_filtered.loc[X_filtered.index]

X_imputed = multi_replace(X_filtered.values)
X_clr_array = clr(X_imputed)

X_imputed_df = pd.DataFrame(X_clr_array, index=X_filtered.index, columns=X_filtered.columns)
data = pd.merge(metadata_mgx, X_imputed_df, left_index=True, right_index=True, how='inner')
data = data.reset_index()
data.rename(columns={data.columns[0]: 'sample_id'}, inplace=True)
data.to_csv("cl_ready_data.csv", index=False)