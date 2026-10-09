# TrajStats

**Trajectory-Statistics Guided Supervised Contrastive Learning for Longitudinal IBD Subtype Classification**

---

## Overview

TrajStats is a supervised contrastive learning framework for binary IBD vs. non-IBD classification from longitudinal gut microbiome data. It encodes each patient's variable-length visit sequence into a fixed-size vector of temporal statistics, then trains a contrastive MLP embedding with class-imbalance-aware loss.

Evaluated on the [IBDMDB cohort](https://ibdmdb.org/) under **10 × 5-fold patient-stratified cross-validation**:

| Metric            | Mean  | 95% CI |
| ----------------- | ----- | ------ |
| Accuracy          | 80.0% | ±2.0%  |
| AUROC             | 85.1% | ±2.5%  |
| Balanced Accuracy | 77.0% | ±2.6%  |
| F1 (IBD)          | 86.1% | ±1.5%  |
| AUPRC             | 94.5% | ±1.1%  |

---

## Method

### 1. Trajectory-Statistics Encoding

Each patient's irregular longitudinal record (2–26 visits, 302 bacterial species + 5 clinical features) is compressed into a **1,844-d fixed vector** by computing six temporal statistics per feature: mean, std, OLS slope, end-to-start delta, min, and max. This eliminates visit-count bias without discarding temporal structure.

### 2. Adaptive PCA

The concatenated vector is standardised and reduced via PCA retaining 95% of variance per training fold (~70 components in practice).

### 3. Class-Weighted SupCon MLP

A 3-hidden-layer MLP (`d_pca → 256 → 128 → 64`, GELU, BN, 40% dropout) is trained with **inverse-frequency class-weighted Supervised Contrastive loss** (τ = 0.1), addressing the ~3:1 IBD:nonIBD imbalance.

### 4. Augmentation

Two stochastic views per patient per epoch via random visit dropping + Gaussian CLR noise, with stronger augmentation for the nonIBD minority class.

### 5. Probed Classification

Frozen embeddings are evaluated by a suite of probes (LinearSVC, RBF-SVM, kNN, Logistic Regression), selected per fold by MCC → balanced accuracy → F1.

---

## Dataset

**IBDMDB** — 111 patients (CD: 53, UC: 31, nonIBD: 27), 1,611 samples, 302 bacterial species after filtering.

> Disease-activity indices (calprotectin, HBI, SCCAI) are deliberately **excluded** to avoid label leakage.

---

## Key Results

- Outperforms self-supervised sequence baselines (SimCLR: 57.1%, TS2Vec: 51.8%) that overfit at small N.
- Reaches AUROC comparable to fecal calprotectin (83–90%) without using any inflammation biomarkers.
- LinearSVC probe selected as best in **80% of folds**, suggesting near-linear separability of learned embeddings.
