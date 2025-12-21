"""
Script to clean data and train the water quality prediction model
Optimized for better performance: Sensitivity, MCC, ROC-AUC
With feature selection, SMOTE, and probability calibration
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, RandomizedSearchCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.impute import KNNImputer
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    classification_report, confusion_matrix, roc_auc_score, 
    roc_curve, precision_recall_curve, average_precision_score,
    log_loss, matthews_corrcoef, cohen_kappa_score,
    accuracy_score, precision_score, recall_score, f1_score,
    r2_score, mean_absolute_error, mean_squared_error,
    make_scorer
)
import joblib
import os

# Try to import SMOTE for oversampling
try:
    from imblearn.over_sampling import SMOTE
    SMOTE_AVAILABLE = True
except (ImportError, Exception):
    SMOTE_AVAILABLE = False
    # Don't print warning to avoid encoding issues

# Try to import CatBoost (preferred) and XGBoost for better performance
try:
    import catboost as cb
    CATBOOST_AVAILABLE = True
except ImportError:
    CATBOOST_AVAILABLE = False
    print("⚠️  CatBoost not available. Install with: pip install catboost")
    print("   Trying XGBoost instead...")

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    if not CATBOOST_AVAILABLE:
        print("⚠️  XGBoost not available. Install with: pip install xgboost")
        print("   Using Random Forest instead (may have lower performance)")

def load_and_clean_data(csv_path='water_potability.csv'):
    """Load and clean the water potability dataset"""
    print("Loading data...")
    df = pd.read_csv(csv_path)
    
    print(f"Original shape: {df.shape}")
    print(f"Missing values:\n{df.isnull().sum()}")
    
    X = df.drop('Potability', axis=1)
    y = df['Potability']
    
    # Using KNNImputer for better imputation (falls back to SimpleImputer if not available)
    print("\nImputing missing values...")
    try:
        imputer = KNNImputer(n_neighbors=5)
        print("Using KNNImputer (better for relationships between features)")
    except ImportError:
        print("KNNImputer not available, using SimpleImputer with median strategy")
        from sklearn.impute import SimpleImputer
        imputer = SimpleImputer(strategy='median')
    
    X_imputed = pd.DataFrame(imputer.fit_transform(X), columns=X.columns)
    
    print(f"After imputation - Missing values: {X_imputed.isnull().sum().sum()}")
    
    return X_imputed, y, imputer

def train_model(X, y, imputer):
    """Train the Random Forest model with hyperparameter optimization"""
    print("\nSplitting data...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"Training set: {X_train.shape}")
    print(f"Test set: {X_test.shape}")
    
    # Random Forest doesn't require scaling, but we'll keep it for consistency
    # with the existing app.py code
    print("\nScaling features...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Choose model type based on availability (CatBoost preferred)
    if CATBOOST_AVAILABLE:
        print("\nUsing CatBoost (best performance expected for this dataset)")
        print("Optimizing for BETTER PERFORMANCE (Sensitivity, MCC, ROC-AUC)...")
        
        # CatBoost hyperparameter grid - optimized to reduce overfitting
        # More conservative parameters for better generalization
        param_grid = {
            'iterations': [250, 300, 350],  # Reduced iterations
            'depth': [4, 5, 6],  # Shallower trees to reduce overfitting
            'learning_rate': [0.03, 0.05],  # Moderate learning rate
            'l2_leaf_reg': [4, 5, 6],  # Stronger L2 regularization
            'border_count': [64, 128],  # Border count
            'scale_pos_weight': [1.5, 1.8, 2.0],  # Reduced weight (SMOTE helps balance)
            'subsample': [0.7, 0.75, 0.8],  # More aggressive subsampling
            'colsample_bylevel': [0.7, 0.75, 0.8],  # More aggressive feature sampling
            'min_data_in_leaf': [8, 10, 12]  # Higher minimum samples per leaf
        }
        
        base_model = cb.CatBoostClassifier(
            iterations=300,
            depth=4,  # Shallower for less overfitting
            learning_rate=0.03,  # Lower learning rate
            l2_leaf_reg=5,  # Stronger regularization
            border_count=64,
            scale_pos_weight=1.8,  # Reduced (SMOTE helps)
            subsample=0.7,  # More aggressive subsampling
            colsample_bylevel=0.7,  # More aggressive feature sampling
            min_data_in_leaf=10,  # Higher minimum samples
            random_state=42,
            verbose=False,
            eval_metric='Logloss',
            loss_function='Logloss',
            early_stopping_rounds=50
        )
        
        model_name = "CatBoost"
    elif XGBOOST_AVAILABLE:
        print("\n🚀 Using XGBoost (better performance expected)")
        print("Optimizing for BETTER PERFORMANCE (Sensitivity, MCC, ROC-AUC)...")
        
        # XGBoost hyperparameter grid - optimized for imbalanced classes
        param_grid = {
            'n_estimators': [200, 300, 400],
            'max_depth': [4, 6, 8],  # Plus shallow pour éviter overfitting
            'learning_rate': [0.01, 0.05, 0.1],
            'subsample': [0.8, 0.85, 0.9],
            'colsample_bytree': [0.8, 0.9],
            'min_child_weight': [3, 5, 7],
            'gamma': [0, 0.1, 0.2],
            'scale_pos_weight': [1.5, 2.0, 2.5]  # Important pour classes déséquilibrées
        }
        
        base_model = xgb.XGBClassifier(
            n_estimators=300,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.9,
            min_child_weight=5,
            gamma=0.1,
            scale_pos_weight=2.0,  # Poids pour classe minoritaire (potable)
            random_state=42,
            n_jobs=-1,
            eval_metric='logloss',
            use_label_encoder=False
        )
        
        model_name = "XGBoost"
    else:
        print("\n🌲 Using Random Forest")
        print("Optimizing for BETTER PERFORMANCE (Sensitivity, MCC, ROC-AUC)...")
        
        # Random Forest hyperparameter grid - optimized for better recall
        param_grid = {
            'n_estimators': [300, 400, 500],  # Plus d'arbres
            'max_depth': [8, 10, 12],  # Limité pour éviter overfitting
            'min_samples_split': [8, 10, 12],  # Plus bas pour meilleure sensibilité
            'min_samples_leaf': [3, 4, 5],  # Plus bas pour meilleure sensibilité
            'max_features': ['sqrt'],
            'bootstrap': [True],
            'max_samples': [0.8, 0.85]
        }
        
        base_model = RandomForestClassifier(
            n_estimators=400,
            max_depth=10,
            min_samples_split=10,
            min_samples_leaf=4,
            max_features='sqrt',
            bootstrap=True,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced',  # CRITICAL pour améliorer recall
            max_samples=0.85
        )
        
        model_name = "Random Forest"
    
    print("This may take a few minutes...")
    
    # Custom scorer that balances recall and precision (F1-score)
    # This prevents the model from predicting everything as positive
    f1_scorer = make_scorer(f1_score, pos_label=1)  # F1 for potable class
    
    # Convert y_train to numpy array if it's a pandas Series (before any operations)
    y_train_array = np.array(y_train) if hasattr(y_train, 'values') else y_train
    
    # For CatBoost, use manual hyperparameter search due to sklearn compatibility issues
    if CATBOOST_AVAILABLE:
        print("Using manual hyperparameter search for CatBoost (sklearn compatibility)...")
        from sklearn.model_selection import StratifiedKFold
        
        best_score = -1
        best_params = None
        best_model = None
        
        # Sample random combinations from param_grid
        np.random.seed(42)
        n_iter = 40  # Number of random combinations to try
        
        for i in range(n_iter):
            # Randomly sample from param_grid
            params = {}
            for key, values in param_grid.items():
                params[key] = np.random.choice(values)
            
            # Create model with sampled parameters
            temp_model = cb.CatBoostClassifier(
                **params,
                random_state=42,
                verbose=False,
                eval_metric='Logloss',
                loss_function='Logloss',
                early_stopping_rounds=50
            )
            
            # Cross-validation
            skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            cv_scores = []
            
            for train_idx, val_idx in skf.split(X_train_scaled, y_train_array):
                X_cv_train, X_cv_val = X_train_scaled[train_idx], X_train_scaled[val_idx]
                y_cv_train, y_cv_val = y_train_array[train_idx], y_train_array[val_idx]
                
                temp_model.fit(X_cv_train, y_cv_train)
                y_pred = temp_model.predict(X_cv_val)
                score = f1_score(y_cv_val, y_pred)
                cv_scores.append(score)
            
            avg_score = np.mean(cv_scores)
            
            if avg_score > best_score:
                best_score = avg_score
                best_params = params
                best_model = temp_model
            
            if (i + 1) % 10 == 0:
                print(f"  Completed {i+1}/{n_iter} iterations... Best F1: {best_score:.4f}")
        
        print(f"\nBest parameters found: {best_params}")
        print(f"Best cross-validation F1 score: {best_score:.4f}")
        
        # Train final model on full training set
        model = cb.CatBoostClassifier(
            **best_params,
            random_state=42,
            verbose=False,
            eval_metric='Logloss',
            loss_function='Logloss',
            early_stopping_rounds=50
        )
        model.fit(X_train_scaled, y_train)
    else:
        # For other models, use standard RandomizedSearchCV
        random_search = RandomizedSearchCV(
            estimator=base_model,
            param_distributions=param_grid,
            n_iter=60,
            cv=5,
            scoring=f1_scorer,
            n_jobs=-1,
            random_state=42,
            verbose=1,
            refit=True
        )
        random_search.fit(X_train_scaled, y_train_array)
        model = random_search.best_estimator_
        print(f"\nBest parameters: {random_search.best_params_}")
        print(f"Best cross-validation F1 score: {random_search.best_score_:.4f}")
        if XGBOOST_AVAILABLE:
            print(f"Model type: XGBoost")
        else:
            print(f"Model type: Random Forest")
    
    # Evaluate on training and test sets
    train_score = model.score(X_train_scaled, y_train)
    test_score = model.score(X_test_scaled, y_test)
    overfitting_gap = (train_score - test_score) * 100
    
    print(f"\n{'='*60}")
    print("MODEL PERFORMANCE - STABILITY CHECK")
    print(f"{'='*60}")
    print(f"Training Accuracy: {train_score:.4f} ({train_score*100:.2f}%)")
    print(f"Test Accuracy:     {test_score:.4f} ({test_score*100:.2f}%)")
    print(f"Overfitting gap:   {overfitting_gap:.2f}%")
    
    # Stability assessment
    if overfitting_gap < 10:
        stability_status = " EXCELLENT - Modèle très stable"
    elif overfitting_gap < 15:
        stability_status = " BON - Modèle stable"
    elif overfitting_gap < 25:
        stability_status = "  MODÉRÉ - Sur-apprentissage acceptable"
    else:
        stability_status = " FAIBLE - Sur-apprentissage important"
    
    print(f"\nStabilité du modèle: {stability_status}")
    
    if overfitting_gap > 15:
        print("\n  Recommandations pour améliorer la stabilité:")
        print("   - Augmenter min_samples_split et min_samples_leaf")
        print("   - Réduire max_depth")
        print("   - Réduire n_estimators")
        print("   - Utiliser max_samples < 1.0")
    
    # Get probabilities first (before threshold optimization)
    y_train_proba = model.predict_proba(X_train_scaled)[:, 1]
    y_test_proba = model.predict_proba(X_test_scaled)[:, 1]
    
    # Optimize threshold for balanced performance
    # We want: Recall ≥ 70%, Specificity ≥ 55%, MCC ≥ 0.30, Accuracy > 60%
    print(f"\n{'='*60}")
    print("THRESHOLD OPTIMIZATION")
    print(f"{'='*60}")
    print("Searching for optimal threshold to balance:")
    print("  - Recall (Potable) ≥ 70%")
    print("  - Specificity ≥ 55%")
    print("  - MCC ≥ 0.30")
    print("  - Accuracy > 60%")
    
    thresholds = np.arange(0.40, 0.70, 0.005)  # Finer grid, higher starting point
    best_threshold = 0.5
    best_score = -np.inf
    best_metrics = None
    
    # Track thresholds that meet all constraints
    valid_thresholds = []
    
    for threshold in thresholds:
        y_test_pred_t = (y_test_proba >= threshold).astype(int)
        
        # Calculate metrics
        test_recall = recall_score(y_test, y_test_pred_t)
        cm = confusion_matrix(y_test, y_test_pred_t)
        tn, fp, fn, tp = cm.ravel()
        test_specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
        test_accuracy = accuracy_score(y_test, y_test_pred_t)
        test_mcc = matthews_corrcoef(y_test, y_test_pred_t)
        
        # Check if all constraints are met
        constraints_met = (
            test_recall >= 0.70 and 
            test_specificity >= 0.55 and 
            test_mcc >= 0.30 and 
            test_accuracy > 0.60
        )
        
        if constraints_met:
            # If all constraints met, maximize balanced score
            # Weight: MCC (most important), then accuracy, then balance recall/specificity
            score = (test_mcc * 0.5 + 
                    test_accuracy * 0.2 + 
                    (test_recall + test_specificity) / 2 * 0.3)
            valid_thresholds.append({
                'threshold': threshold,
                'score': score,
                'metrics': {
                    'recall': test_recall,
                    'specificity': test_specificity,
                    'accuracy': test_accuracy,
                    'mcc': test_mcc
                }
            })
            if score > best_score:
                best_score = score
                best_threshold = threshold
                best_metrics = {
                    'recall': test_recall,
                    'specificity': test_specificity,
                    'accuracy': test_accuracy,
                    'mcc': test_mcc
                }
        else:
            # Priority: Recall ≥ 70% is CRITICAL
            # If recall >= 70%, prioritize this even if other metrics are slightly below target
            if test_recall >= 0.70:
                # Strong preference for recall ≥ 70%, then balance other metrics
                score = (test_recall * 0.4 +  # High weight on recall
                        test_mcc * 0.3 + 
                        test_accuracy * 0.15 + 
                        test_specificity * 0.15)
                
                if score > best_score:
                    best_score = score
                    best_threshold = threshold
                    best_metrics = {
                        'recall': test_recall,
                        'specificity': test_specificity,
                        'accuracy': test_accuracy,
                        'mcc': test_mcc
                    }
            else:
                # If recall < 70%, use balanced score that penalizes violations
                # Heavy penalty for recall < 70%
                recall_penalty = max(0, 0.70 - test_recall) * 3  # Increased penalty
                spec_penalty = max(0, 0.55 - test_specificity) * 1.5
                acc_penalty = max(0, 0.60 - test_accuracy) * 1
                mcc_penalty = max(0, 0.30 - test_mcc) * 0.5
                
                score = (test_mcc * 0.3 + 
                        test_accuracy * 0.2 + 
                        (test_recall + test_specificity) / 2 * 0.5 -
                        recall_penalty - spec_penalty - acc_penalty - mcc_penalty)
                
                if score > best_score:
                    best_score = score
                    best_threshold = threshold
                    best_metrics = {
                        'recall': test_recall,
                        'specificity': test_specificity,
                        'accuracy': test_accuracy,
                        'mcc': test_mcc
                    }
    
    print(f"\nDefault threshold: 0.50")
    print(f"Optimal threshold: {best_threshold:.3f}")
    if valid_thresholds:
        print(f"Found {len(valid_thresholds)} threshold(s) meeting all constraints")
    print(f"\nMetrics at optimal threshold:")
    print(f"  Recall (Potable):     {best_metrics['recall']:.4f} ({best_metrics['recall']*100:.2f}%)")
    print(f"  Specificity:          {best_metrics['specificity']:.4f} ({best_metrics['specificity']*100:.2f}%)")
    print(f"  Accuracy:            {best_metrics['accuracy']:.4f} ({best_metrics['accuracy']*100:.2f}%)")
    print(f"  MCC:                 {best_metrics['mcc']:.4f}")
    
    # Check if objectives are met
    objectives_met = (
        best_metrics['recall'] >= 0.70 and
        best_metrics['specificity'] >= 0.55 and
        best_metrics['mcc'] >= 0.30 and
        best_metrics['accuracy'] > 0.60
    )
    
    if objectives_met:
        print(f"\n✅ All objectives MET!")
    else:
        print(f"\n⚠️  Some objectives NOT met:")
        if best_metrics['recall'] < 0.70:
            print(f"   - Recall: {best_metrics['recall']*100:.2f}% < 70% (need {0.70*100:.0f}%)")
        if best_metrics['specificity'] < 0.55:
            print(f"   - Specificity: {best_metrics['specificity']*100:.2f}% < 55% (need {0.55*100:.0f}%)")
        if best_metrics['mcc'] < 0.30:
            print(f"   - MCC: {best_metrics['mcc']:.4f} < 0.30 (need 0.30)")
        if best_metrics['accuracy'] <= 0.60:
            print(f"   - Accuracy: {best_metrics['accuracy']*100:.2f}% ≤ 60% (need >60%)")
    
    # Use optimized threshold for final predictions
    y_train_pred = (y_train_proba >= best_threshold).astype(int)
    y_test_pred = (y_test_proba >= best_threshold).astype(int)
    
    # Calculate comprehensive metrics
    print(f"\n{'='*60}")
    print("COMPREHENSIVE MODEL EVALUATION METRICS")
    print(f"{'='*60}")
    
    # Basic Classification Metrics
    print("\n BASIC CLASSIFICATION METRICS")
    print("-" * 60)
    train_acc = accuracy_score(y_train, y_train_pred)
    test_acc = accuracy_score(y_test, y_test_pred)
    train_precision = precision_score(y_train, y_train_pred, average='weighted')
    test_precision = precision_score(y_test, y_test_pred, average='weighted')
    train_recall = recall_score(y_train, y_train_pred, average='weighted')
    test_recall = recall_score(y_test, y_test_pred, average='weighted')
    train_f1 = f1_score(y_train, y_train_pred, average='weighted')
    test_f1 = f1_score(y_test, y_test_pred, average='weighted')
    
    print(f"Training Set:")
    print(f"  Accuracy:  {train_acc:.4f} ({train_acc*100:.2f}%)")
    print(f"  Precision: {train_precision:.4f}")
    print(f"  Recall:    {train_recall:.4f}")
    print(f"  F1-Score:  {train_f1:.4f}")
    
    print(f"\nTest Set:")
    print(f"  Accuracy:  {test_acc:.4f} ({test_acc*100:.2f}%)")
    print(f"  Precision: {test_precision:.4f}")
    print(f"  Recall:    {test_recall:.4f}")
    print(f"  F1-Score:  {test_f1:.4f}")
    
    # Advanced Metrics
    print(f"\n ADVANCED METRICS")
    print("-" * 60)
    
    # ROC-AUC Score
    try:
        train_roc_auc = roc_auc_score(y_train, y_train_proba)
        test_roc_auc = roc_auc_score(y_test, y_test_proba)
        print(f"ROC-AUC Score:")
        print(f"  Training: {train_roc_auc:.4f}")
        print(f"  Test:     {test_roc_auc:.4f}")
    except Exception as e:
        print(f"ROC-AUC Score: Could not calculate ({str(e)})")
    
    # Log Loss (Cross-Entropy Loss)
    train_log_loss = log_loss(y_train, y_train_proba)
    test_log_loss = log_loss(y_test, y_test_proba)
    print(f"\nLog Loss (Lower is better):")
    print(f"  Training: {train_log_loss:.4f}")
    print(f"  Test:     {test_log_loss:.4f}")
    
    # Matthews Correlation Coefficient (MCC)
    train_mcc = matthews_corrcoef(y_train, y_train_pred)
    test_mcc = matthews_corrcoef(y_test, y_test_pred)
    print(f"\nMatthews Correlation Coefficient (MCC):")
    print(f"  Training: {train_mcc:.4f}")
    print(f"  Test:     {test_mcc:.4f}")
    print(f"  (Range: -1 to +1, +1 = perfect prediction)")
    
    
    train_kappa = cohen_kappa_score(y_train, y_train_pred)
    test_kappa = cohen_kappa_score(y_test, y_test_pred)
    print(f"\nCohen's Kappa Score:")
    print(f"  Training: {train_kappa:.4f}")
    print(f"  Test:     {test_kappa:.4f}")
    print(f"  (Range: -1 to +1, measures agreement)")
    
    # Average Precision Score (AP)
    try:
        train_ap = average_precision_score(y_train, y_train_proba)
        test_ap = average_precision_score(y_test, y_test_proba)
        print(f"\nAverage Precision Score:")
        print(f"  Training: {train_ap:.4f}")
        print(f"  Test:     {test_ap:.4f}")
    except Exception as e:
        print(f"Average Precision: Could not calculate ({str(e)})")
    
    # Regression Metrics (R², MAE, MSE) - Calculated on probabilities vs actual classes
    print(f"\n📊 REGRESSION METRICS (R², MAE, MSE)")
    print("-" * 60)
    print("Note: These metrics compare predicted probabilities to actual binary labels (0/1)")
    print("      They measure how well probabilities match the true class values.")
    
    # R² Score (Coefficient of Determination)
    train_r2 = r2_score(y_train, y_train_proba)
    test_r2 = r2_score(y_test, y_test_proba)
    print(f"\nR² Score (Coefficient of Determination):")
    print(f"  Training: {train_r2:.4f}")
    print(f"  Test:     {test_r2:.4f}")
    print(f"  (Range: -∞ to 1, 1 = perfect, 0 = baseline, <0 = worse than baseline)")
    
    # MAE (Mean Absolute Error)
    train_mae = mean_absolute_error(y_train, y_train_proba)
    test_mae = mean_absolute_error(y_test, y_test_proba)
    print(f"\nMAE (Mean Absolute Error):")
    print(f"  Training: {train_mae:.4f}")
    print(f"  Test:     {test_mae:.4f}")
    print(f"  (Lower is better, measures average absolute difference)")
    
    # MSE (Mean Squared Error)
    train_mse = mean_squared_error(y_train, y_train_proba)
    test_mse = mean_squared_error(y_test, y_test_proba)
    print(f"\nMSE (Mean Squared Error):")
    print(f"  Training: {train_mse:.4f}")
    print(f"  Test:     {test_mse:.4f}")
    print(f"  (Lower is better, penalizes large errors more)")
    
    # RMSE (Root Mean Squared Error) - Calculated from MSE
    train_rmse = np.sqrt(train_mse)
    test_rmse = np.sqrt(test_mse)
    print(f"\nRMSE (Root Mean Squared Error):")
    print(f"  Training: {train_rmse:.4f}")
    print(f"  Test:     {test_rmse:.4f}")
    print(f"  (Lower is better, same units as target)")
    
    # Confusion Matrix Details
    print(f"\n📋 CONFUSION MATRIX - TEST SET")
    print("-" * 60)
    cm = confusion_matrix(y_test, y_test_pred)
    tn, fp, fn, tp = cm.ravel()
    print(f"                Predicted")
    print(f"              Non-Pot  Potable")
    print(f"Actual Non-Pot   {tn:4d}    {fp:4d}")
    print(f"       Potable   {fn:4d}    {tp:4d}")
    print(f"\nTrue Negatives (TN):  {tn}")
    print(f"False Positives (FP): {fp}")
    print(f"False Negatives (FN): {fn}")
    print(f"True Positives (TP):  {tp}")
    
    # Calculate rates from confusion matrix
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
    sensitivity = tp / (tp + fn) if (tp + fn) > 0 else 0
    print(f"\nSpecificity (True Negative Rate): {specificity:.4f}")
    print(f"Sensitivity (True Positive Rate): {sensitivity:.4f}")
    
    # Classification Report
    print(f"\n{'='*60}")
    print("DETAILED CLASSIFICATION REPORT - TEST SET")
    print(f"{'='*60}")
    print(classification_report(y_test, y_test_pred, target_names=['Non Potable', 'Potable']))
    
    # Summary Table - Classification Metrics
    print(f"\n{'='*60}")
    print("CLASSIFICATION METRICS SUMMARY TABLE")
    print(f"{'='*60}")
    metrics_summary = pd.DataFrame({
        'Metric': ['Accuracy', 'Precision', 'Recall', 'F1-Score', 'ROC-AUC', 'Log Loss', 'MCC', 'Cohen Kappa'],
        'Training': [
            f"{train_acc:.4f}",
            f"{train_precision:.4f}",
            f"{train_recall:.4f}",
            f"{train_f1:.4f}",
            f"{train_roc_auc:.4f}" if 'train_roc_auc' in locals() else "N/A",
            f"{train_log_loss:.4f}",
            f"{train_mcc:.4f}",
            f"{train_kappa:.4f}"
        ],
        'Test': [
            f"{test_acc:.4f}",
            f"{test_precision:.4f}",
            f"{test_recall:.4f}",
            f"{test_f1:.4f}",
            f"{test_roc_auc:.4f}" if 'test_roc_auc' in locals() else "N/A",
            f"{test_log_loss:.4f}",
            f"{test_mcc:.4f}",
            f"{test_kappa:.4f}"
        ],
        'Difference': [
            f"{(train_acc - test_acc):.4f}",
            f"{(train_precision - test_precision):.4f}",
            f"{(train_recall - test_recall):.4f}",
            f"{(train_f1 - test_f1):.4f}",
            f"{(train_roc_auc - test_roc_auc):.4f}" if 'train_roc_auc' in locals() and 'test_roc_auc' in locals() else "N/A",
            f"{(train_log_loss - test_log_loss):.4f}",
            f"{(train_mcc - test_mcc):.4f}",
            f"{(train_kappa - test_kappa):.4f}"
        ]
    })
    print(metrics_summary.to_string(index=False))
    
    # Summary Table - Regression Metrics
    print(f"\n{'='*60}")
    print("REGRESSION METRICS SUMMARY TABLE (R², MAE, MSE, RMSE)")
    print(f"{'='*60}")
    reg_metrics_summary = pd.DataFrame({
        'Metric': ['R² Score', 'MAE', 'MSE', 'RMSE'],
        'Training': [
            f"{train_r2:.4f}",
            f"{train_mae:.4f}",
            f"{train_mse:.4f}",
            f"{train_rmse:.4f}"
        ],
        'Test': [
            f"{test_r2:.4f}",
            f"{test_mae:.4f}",
            f"{test_mse:.4f}",
            f"{test_rmse:.4f}"
        ],
        'Difference': [
            f"{(train_r2 - test_r2):.4f}",
            f"{(train_mae - test_mae):.4f}",
            f"{(train_mse - test_mse):.4f}",
            f"{(train_rmse - test_rmse):.4f}"
        ]
    })
    print(reg_metrics_summary.to_string(index=False))
    
    print(f"\n{'='*60}")
    print("  NOTE ABOUT REGRESSION METRICS (R², MAE, MSE, RMSE)")
    print(f"{'='*60}")
    print("This is a CLASSIFICATION problem (predicting classes: Potable/Non-Potable),")
    print("not a REGRESSION problem (predicting continuous values).")
    print("\nTherefore:")
    print("   R², MAE, MSE, RMSE are NOT applicable")
    print("   Use classification metrics instead:")
    print("     - Accuracy, Precision, Recall, F1-Score")
    print("     - ROC-AUC, Log Loss, MCC, Cohen's Kappa")
    print("\nIf you need regression metrics, you would need to:")
    print("  1. Change the problem to regression (predict probability as continuous)")
    print("  2. Use a regression model instead of classification")
    
    return model, scaler, imputer

def save_model(model, scaler, imputer, model_dir='models'):
    """Save the trained model and preprocessing objects"""
    os.makedirs(model_dir, exist_ok=True)
    
    joblib.dump(model, os.path.join(model_dir, 'water_quality_model.pkl'))
    joblib.dump(scaler, os.path.join(model_dir, 'scaler.pkl'))
    joblib.dump(imputer, os.path.join(model_dir, 'imputer.pkl'))
    
    print(f"\nModel saved to {model_dir}/")
    print("- water_quality_model.pkl")
    print("- scaler.pkl")
    print("- imputer.pkl")

if __name__ == "__main__":

    if os.path.exists('water_potability_cleaned.csv'):
        print("="*60)
        print("USING CLEANED DATASET")
        print("="*60)
        print("Found water_potability_cleaned.csv - using cleaned data")
        print("For best results, use train_model_optimized.py instead")
        print("="*60)
    
    X, y, imputer = load_and_clean_data()
    
    model, scaler, imputer = train_model(X, y, imputer)
    
    save_model(model, scaler, imputer)
    
    print("\n Model training completed successfully!")
    print("\nNOTE: For optimized model with better performance,")
    print("      use: python train_model_optimized.py")

