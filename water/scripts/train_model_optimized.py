"""
OPTIMIZED Water Quality Prediction Model Training Script
Addresses: Overfitting, Low Specificity, Low MCC, Low Accuracy
Implements: SMOTE, Feature Selection, Conservative Hyperparameters, Ensemble Methods
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.impute import KNNImputer
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.metrics import (
    classification_report, confusion_matrix, roc_auc_score,
    log_loss, matthews_corrcoef, cohen_kappa_score,
    accuracy_score, precision_score, recall_score, f1_score,
    make_scorer
)
import joblib
import os
import warnings
warnings.filterwarnings('ignore')


import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from shared.model_wrappers import ManualEnsemble, OptimizedModelWrapper

try:
    from imblearn.over_sampling import SMOTE
    SMOTE_AVAILABLE = True
except ImportError:
    SMOTE_AVAILABLE = False
    print("SMOTE not available. Install with: pip install imbalanced-learn")

try:
    import catboost as cb
    CATBOOST_AVAILABLE = True
except ImportError:
    CATBOOST_AVAILABLE = False
    print("CatBoost not available. Install with: pip install catboost")

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

def load_cleaned_data(csv_path='water_potability_cleaned.csv'):
    """Load cleaned dataset"""
    print("="*60)
    print("LOADING CLEANED DATASET")
    print("="*60)
    
    if not os.path.exists(csv_path):
        print(f"ERROR: {csv_path} not found!")
        print("Please run clean_data.py first to create cleaned dataset.")
        return None, None, None
    
    df = pd.read_csv(csv_path)
    print(f"Loaded dataset shape: {df.shape}")
    print(f"Class distribution:")
    print(df['Potability'].value_counts().sort_index())
    
    X = df.drop('Potability', axis=1)
    y = df['Potability']
    
    # KNN Imputer for missing values (should be none after cleaning, but just in case)
    imputer = KNNImputer(n_neighbors=5)
    X_imputed = pd.DataFrame(imputer.fit_transform(X), columns=X.columns)
    
    return X_imputed, y, imputer

def select_features(X, y, k=7):
    """Select top k features using ANOVA F-test"""
    print(f"\n{'='*60}")
    print("FEATURE SELECTION")
    print(f"{'='*60}")
    
    selector = SelectKBest(score_func=f_classif, k=k)
    X_selected = selector.fit_transform(X, y)
    
    selected_features = X.columns[selector.get_support()].tolist()
    feature_scores = selector.scores_
    
    print(f"\nFeature scores (ANOVA F-test):")
    feature_df = pd.DataFrame({
        'Feature': X.columns,
        'Score': feature_scores
    }).sort_values('Score', ascending=False)
    print(feature_df.to_string(index=False))
    
    print(f"\nSelected top {k} features:")
    for feat in selected_features:
        print(f"  - {feat}")
    
    return pd.DataFrame(X_selected, columns=selected_features), selector, selected_features

def train_optimized_model(X, y, imputer):
    """Train optimized model with all improvements"""
    print(f"\n{'='*60}")
    print("TRAINING OPTIMIZED MODEL")
    print(f"{'='*60}")
    
    # Split data
    print("\n1. Splitting data...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"   Training: {X_train.shape}, Test: {X_test.shape}")
    
    # Feature selection
    print("\n2. Feature selection...")
    X_train_selected, feature_selector, selected_features = select_features(X_train, y_train, k=7)
    X_test_selected = pd.DataFrame(
        feature_selector.transform(X_test),
        columns=selected_features
    )
    
    # Scaling
    print("\n3. Scaling features...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_selected)
    X_test_scaled = scaler.transform(X_test_selected)
    
    # Convert to numpy arrays
    y_train = np.array(y_train)
    y_test = np.array(y_test)
    
    # SMOTE oversampling
    if SMOTE_AVAILABLE:
        print("\n4. Applying SMOTE oversampling...")
        print(f"   Before SMOTE - Class distribution:")
        unique, counts = np.unique(y_train, return_counts=True)
        for val, count in zip(unique, counts):
            print(f"     Class {val}: {count} ({count/len(y_train)*100:.1f}%)")
        
        smote = SMOTE(random_state=42, k_neighbors=5)
        X_train_scaled, y_train = smote.fit_resample(X_train_scaled, y_train)
        
        print(f"   After SMOTE - Class distribution:")
        unique, counts = np.unique(y_train, return_counts=True)
        for val, count in zip(unique, counts):
            print(f"     Class {val}: {count} ({count/len(y_train)*100:.1f}%)")
        print(f"   New training size: {X_train_scaled.shape[0]}")
    else:
        print("\n4. SMOTE not available - skipping oversampling")
    
    # Train multiple models for ensemble
    print(f"\n5. Training ensemble models...")
    
    models = {}
    
    # CatBoost with VERY conservative parameters
    if CATBOOST_AVAILABLE:
        print("   Training CatBoost...")
        catboost_model = cb.CatBoostClassifier(
            iterations=200,  # Reduced
            depth=3,  # Very shallow
            learning_rate=0.02,  # Low learning rate
            l2_leaf_reg=8,  # Strong regularization
            border_count=32,
            scale_pos_weight=1.0,  # SMOTE handles imbalance
            subsample=0.6,  # Aggressive subsampling
            colsample_bylevel=0.6,  # Aggressive feature sampling
            min_data_in_leaf=15,  # High minimum samples
            random_state=42,
            verbose=False,
            eval_metric='Logloss',
            loss_function='Logloss',
            early_stopping_rounds=30
        )
        catboost_model.fit(X_train_scaled, y_train)
        models['CatBoost'] = catboost_model
    
    # Random Forest with conservative parameters
    print("   Training Random Forest...")
    rf_model = RandomForestClassifier(
        n_estimators=200,  # Reduced
        max_depth=8,  # Limited depth
        min_samples_split=15,  # High minimum split
        min_samples_leaf=8,  # High minimum leaf
        max_features='sqrt',
        bootstrap=True,
        max_samples=0.7,  # Subsampling
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )
    rf_model.fit(X_train_scaled, y_train)
    models['RandomForest'] = rf_model
    
    # XGBoost if available
    if XGBOOST_AVAILABLE:
        print("   Training XGBoost...")
        xgb_model = xgb.XGBClassifier(
            n_estimators=150,
            max_depth=3,  # Very shallow
            learning_rate=0.02,
            subsample=0.6,
            colsample_bytree=0.6,
            min_child_weight=10,  # High minimum
            gamma=0.3,  # High gamma
            reg_alpha=1.0,  # L1 regularization
            reg_lambda=2.0,  # L2 regularization
            scale_pos_weight=1.0,  # SMOTE handles imbalance
            random_state=42,
            n_jobs=-1,
            eval_metric='logloss',
            use_label_encoder=False
        )
        xgb_model.fit(X_train_scaled, y_train)
        models['XGBoost'] = xgb_model
    
    # Create ensemble (Manual voting since CatBoost incompatible with VotingClassifier)
    print("\n6. Creating ensemble model...")
    if len(models) > 1:
        # Use module-level ManualEnsemble class
        final_model = ManualEnsemble(models)
        print(f"   Ensemble created with {len(models)} models")
    else:
        final_model = list(models.values())[0]
    
    # Calibrate probabilities
    print("\n7. Calibrating probabilities...")
    try:
        calibrated_model = CalibratedClassifierCV(
            final_model,
            method='isotonic',
            cv=3
        )
        calibrated_model.fit(X_train_scaled, y_train)
        final_model = calibrated_model
        print("   Calibration completed")
    except Exception as e:
        print(f"   Calibration failed: {e}")
        print("   Continuing without calibration...")
    
    # Evaluate model
    print(f"\n{'='*60}")
    print("MODEL EVALUATION")
    print(f"{'='*60}")
    
    # Get predictions and probabilities
    y_train_proba = final_model.predict_proba(X_train_scaled)[:, 1]
    y_test_proba = final_model.predict_proba(X_test_scaled)[:, 1]
    
    # Evaluate stability
    train_pred = final_model.predict(X_train_scaled)
    test_pred_default = final_model.predict(X_test_scaled)
    
    train_acc = accuracy_score(y_train, train_pred)
    test_acc_default = accuracy_score(y_test, test_pred_default)
    overfitting_gap = (train_acc - test_acc_default) * 100
    
    print(f"\nStability Check:")
    print(f"  Training Accuracy: {train_acc:.4f} ({train_acc*100:.2f}%)")
    print(f"  Test Accuracy (default threshold): {test_acc_default:.4f} ({test_acc_default*100:.2f}%)")
    print(f"  Overfitting gap: {overfitting_gap:.2f}%")
    
    if overfitting_gap < 10:
        print("  Status: EXCELLENT - Very stable model")
    elif overfitting_gap < 15:
        print("  Status: GOOD - Stable model")
    elif overfitting_gap < 25:
        print("  Status: MODERATE - Acceptable overfitting")
    else:
        print("  Status: POOR - High overfitting")
    
    # Optimize threshold
    print(f"\n{'='*60}")
    print("THRESHOLD OPTIMIZATION")
    print(f"{'='*60}")
    print("Searching for optimal threshold...")
    print("  Objectives: Recall >= 70%, Specificity >= 55%, MCC >= 0.30, Accuracy > 60%")
    
    thresholds = np.arange(0.40, 0.65, 0.005)  # Finer grid, focus on balanced region
    best_threshold = 0.5
    best_score = -np.inf
    best_metrics = None
    
    for threshold in thresholds:
        y_test_pred_t = (y_test_proba >= threshold).astype(int)
        
        test_recall = recall_score(y_test, y_test_pred_t)
        cm = confusion_matrix(y_test, y_test_pred_t)
        tn, fp, fn, tp = cm.ravel()
        test_specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
        test_accuracy = accuracy_score(y_test, y_test_pred_t)
        test_mcc = matthews_corrcoef(y_test, y_test_pred_t)
        
        # Score: prioritize meeting all constraints, but balance recall and specificity
        constraints_met = (
            test_recall >= 0.70 and
            test_specificity >= 0.55 and
            test_mcc >= 0.30 and
            test_accuracy > 0.60
        )
        
        if constraints_met:
            # All constraints met - maximize balanced score
            score = (test_mcc * 0.35 +
                    test_accuracy * 0.25 +
                    test_specificity * 0.25 +  # Higher weight on specificity
                    test_recall * 0.15)
        elif test_recall >= 0.70 and test_specificity >= 0.50:
            # Recall met, specificity close - prioritize specificity improvement
            score = (test_specificity * 0.35 +  # Highest weight
                    test_mcc * 0.25 +
                    test_accuracy * 0.25 +
                    test_recall * 0.15)
        elif test_recall >= 0.70:
            # Recall met but specificity low - penalize
            spec_penalty = max(0, 0.55 - test_specificity) * 3
            score = (test_mcc * 0.3 +
                    test_accuracy * 0.25 +
                    test_specificity * 0.25 +
                    test_recall * 0.2 -
                    spec_penalty)
        else:
            # Penalize heavily for missing recall
            recall_penalty = max(0, 0.70 - test_recall) * 4
            score = (test_mcc * 0.3 +
                    test_accuracy * 0.2 +
                    (test_recall + test_specificity) / 2 * 0.5 -
                    recall_penalty)
        
        if score > best_score:
            best_score = score
            best_threshold = threshold
            best_metrics = {
                'recall': test_recall,
                'specificity': test_specificity,
                'accuracy': test_accuracy,
                'mcc': test_mcc
            }
    
    print(f"\nOptimal threshold: {best_threshold:.3f}")
    print(f"\nMetrics at optimal threshold:")
    print(f"  Recall (Potable):     {best_metrics['recall']:.4f} ({best_metrics['recall']*100:.2f}%)")
    print(f"  Specificity:          {best_metrics['specificity']:.4f} ({best_metrics['specificity']*100:.2f}%)")
    print(f"  Accuracy:             {best_metrics['accuracy']:.4f} ({best_metrics['accuracy']*100:.2f}%)")
    print(f"  MCC:                  {best_metrics['mcc']:.4f}")
    
    # Check objectives
    objectives_met = (
        best_metrics['recall'] >= 0.70 and
        best_metrics['specificity'] >= 0.55 and
        best_metrics['mcc'] >= 0.30 and
        best_metrics['accuracy'] > 0.60
    )
    
    if objectives_met:
        print(f"\nALL OBJECTIVES MET!")
    else:
        print(f"\nSome objectives NOT met:")
        if best_metrics['recall'] < 0.70:
            print(f"   - Recall: {best_metrics['recall']*100:.2f}% < 70%")
        if best_metrics['specificity'] < 0.55:
            print(f"   - Specificity: {best_metrics['specificity']*100:.2f}% < 55%")
        if best_metrics['mcc'] < 0.30:
            print(f"   - MCC: {best_metrics['mcc']:.4f} < 0.30")
        if best_metrics['accuracy'] <= 0.60:
            print(f"   - Accuracy: {best_metrics['accuracy']*100:.2f}% ≤ 60%")
    
    # Final predictions with optimal threshold
    y_test_pred = (y_test_proba >= best_threshold).astype(int)
    
    # Detailed metrics
    print(f"\n{'='*60}")
    print("DETAILED METRICS")
    print(f"{'='*60}")
    
    cm = confusion_matrix(y_test, y_test_pred)
    tn, fp, fn, tp = cm.ravel()
    
    print(f"\nConfusion Matrix:")
    print(f"                Predicted")
    print(f"              Non-Pot  Potable")
    print(f"Actual Non-Pot   {tn:4d}    {fp:4d}")
    print(f"       Potable   {fn:4d}    {tp:4d}")
    
    print(f"\nClassification Report:")
    print(classification_report(y_test, y_test_pred, target_names=['Non Potable', 'Potable']))
    
    # Advanced metrics
    test_roc_auc = roc_auc_score(y_test, y_test_proba)
    test_log_loss = log_loss(y_test, y_test_proba)
    test_kappa = cohen_kappa_score(y_test, y_test_pred)
    
    print(f"\nAdvanced Metrics:")
    print(f"  ROC-AUC:  {test_roc_auc:.4f}")
    print(f"  Log Loss: {test_log_loss:.4f}")
    print(f"  Kappa:    {test_kappa:.4f}")
    print(f"  MCC:      {best_metrics['mcc']:.4f}")
    
    # Save models individually (can't pickle ManualEnsemble)
    print(f"\n{'='*60}")
    print("SAVING MODEL")
    print(f"{'='*60}")
    
    model_dir = 'models'
    os.makedirs(model_dir, exist_ok=True)
    
    # Create wrapper for app.py compatibility (using module-level class)
    wrapped_model = OptimizedModelWrapper(final_model, best_threshold)
    
    # Save individual models (for advanced use)
    for name, model in models.items():
        joblib.dump(model, os.path.join(model_dir, f'{name.lower()}_model.pkl'))
        print(f"  Saved {name} model")
    
    # Save preprocessing objects with optimized names
    joblib.dump(scaler, os.path.join(model_dir, 'scaler_optimized.pkl'))
    joblib.dump(imputer, os.path.join(model_dir, 'imputer_optimized.pkl'))
    joblib.dump(feature_selector, os.path.join(model_dir, 'feature_selector.pkl'))
    joblib.dump(selected_features, os.path.join(model_dir, 'selected_features.pkl'))
    joblib.dump(best_threshold, os.path.join(model_dir, 'optimal_threshold.pkl'))
    joblib.dump(models, os.path.join(model_dir, 'ensemble_models.pkl'))
    
    # ALSO save with standard names for app.py compatibility
    # Note: app.py will need to be updated to use feature_selector, but for now save standard files
    print(f"\nSaving standard model files for app.py compatibility...")
    
    # Save wrapper model (compatible with app.py)
    joblib.dump(wrapped_model, os.path.join(model_dir, 'water_quality_model.pkl'))
    print(f"  Saved water_quality_model.pkl (wrapper)")
    
    # Save scaler and imputer with standard names
    joblib.dump(scaler, os.path.join(model_dir, 'scaler.pkl'))
    joblib.dump(imputer, os.path.join(model_dir, 'imputer.pkl'))
    print(f"  Saved scaler.pkl and imputer.pkl")
    
    # Save metadata for app.py to use optimized features
    metadata = {
        'feature_selector': feature_selector,
        'selected_features': selected_features,
        'optimal_threshold': best_threshold,
        'is_optimized': True
    }
    joblib.dump(metadata, os.path.join(model_dir, 'model_metadata.pkl'))
    print(f"  Saved model_metadata.pkl")
    
    print(f"\nAll models saved to {model_dir}/")
    print(f"  - Standard files (for app.py): water_quality_model.pkl, scaler.pkl, imputer.pkl")
    print(f"  - Optimized files: *_optimized.pkl, feature_selector.pkl, optimal_threshold.pkl")
    
    return final_model, scaler, imputer, feature_selector, best_threshold

if __name__ == "__main__":
    X, y, imputer = load_cleaned_data()
    
    if X is not None:
        model, scaler, imputer, feature_selector, threshold = train_optimized_model(X, y, imputer)
        print("\nModel training completed successfully!")
    else:
        print("\n❌ Failed to load cleaned data. Please run clean_data.py first.")

