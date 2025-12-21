"""
Data cleaning script for water potability dataset
Removes outliers, handles missing values, and prepares clean dataset
"""
import pandas as pd
import numpy as np
from scipy import stats

def clean_water_potability_data(input_file='water_potability.csv', output_file='water_potability_cleaned.csv'):
    """
    Clean the water potability dataset:
    1. Remove outliers using IQR method
    2. Handle missing values intelligently
    3. Remove duplicate rows
    4. Validate data ranges
    """
    print("="*60)
    print("DATA CLEANING PROCESS")
    print("="*60)
    
    # Load data
    print("\n1. Loading data...")
    df = pd.read_csv(input_file)
    print(f"   Original shape: {df.shape}")
    print(f"   Original missing values:")
    print(df.isnull().sum())
    
    # Remove duplicates
    print("\n2. Removing duplicate rows...")
    initial_count = len(df)
    df = df.drop_duplicates()
    duplicates_removed = initial_count - len(df)
    print(f"   Removed {duplicates_removed} duplicate rows")
    print(f"   Remaining rows: {len(df)}")
    
    # Separate features and target
    feature_cols = ['ph', 'Hardness', 'Solids', 'Chloramines', 'Sulfate', 
                    'Conductivity', 'Organic_carbon', 'Trihalomethanes', 'Turbidity']
    X = df[feature_cols].copy()
    y = df['Potability'].copy()
    
    # Remove outliers using IQR method for each feature
    print("\n3. Removing outliers using IQR method...")
    initial_rows = len(X)
    outliers_removed = 0
    
    for col in feature_cols:
        Q1 = X[col].quantile(0.25)
        Q3 = X[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 2.5 * IQR  # More conservative (2.5 instead of 1.5)
        upper_bound = Q3 + 2.5 * IQR
        
        # Count outliers
        col_outliers = ((X[col] < lower_bound) | (X[col] > upper_bound)).sum()
        if col_outliers > 0:
            print(f"   {col}: {col_outliers} outliers detected")
        
        # Remove outliers
        X = X[(X[col] >= lower_bound) & (X[col] <= upper_bound)]
    
    outliers_removed = initial_rows - len(X)
    print(f"   Total outliers removed: {outliers_removed}")
    print(f"   Remaining rows: {len(X)}")
    
    # Align y with cleaned X
    y = y.loc[X.index]
    
    # Handle missing values with median (more robust than mean)
    print("\n4. Handling missing values...")
    missing_before = X.isnull().sum().sum()
    print(f"   Missing values before imputation: {missing_before}")
    
    # Use median for imputation (more robust to outliers)
    for col in feature_cols:
        if X[col].isnull().sum() > 0:
            median_val = X[col].median()
            X[col].fillna(median_val, inplace=True)
            print(f"   {col}: Filled {X[col].isnull().sum()} missing values with median {median_val:.2f}")
    
    missing_after = X.isnull().sum().sum()
    print(f"   Missing values after imputation: {missing_after}")
    
    # Validate data ranges (sanity checks for water quality parameters)
    print("\n5. Validating data ranges...")
    validations = {
        'ph': (0, 14),  # pH should be between 0-14
        'Hardness': (0, 500),  # Reasonable hardness range
        'Solids': (0, 50000),  # Total dissolved solids
        'Chloramines': (0, 20),  # Chloramines in mg/L
        'Sulfate': (0, 1000),  # Sulfate in mg/L
        'Conductivity': (0, 1000),  # Electrical conductivity
        'Organic_carbon': (0, 50),  # Organic carbon in mg/L
        'Trihalomethanes': (0, 200),  # THMs in μg/L
        'Turbidity': (0, 10)  # Turbidity in NTU
    }
    
    invalid_rows = pd.Series([False] * len(X), index=X.index)
    for col, (min_val, max_val) in validations.items():
        if col in X.columns:
            invalid = (X[col] < min_val) | (X[col] > max_val)
            if invalid.sum() > 0:
                print(f"   {col}: {invalid.sum()} values outside range [{min_val}, {max_val}]")
                invalid_rows |= invalid
    
    if invalid_rows.sum() > 0:
        print(f"   Removing {invalid_rows.sum()} rows with invalid values")
        X = X[~invalid_rows]
        y = y.loc[X.index]
    
    # Create cleaned dataframe
    df_cleaned = X.copy()
    df_cleaned['Potability'] = y.values
    
    # Reset index
    df_cleaned = df_cleaned.reset_index(drop=True)
    
    # Final statistics
    print("\n6. Final dataset statistics:")
    print(f"   Final shape: {df_cleaned.shape}")
    print(f"   Class distribution:")
    print(df_cleaned['Potability'].value_counts().sort_index())
    print(f"   Class percentages:")
    print(df_cleaned['Potability'].value_counts(normalize=True).sort_index() * 100)
    
    # Save cleaned dataset
    df_cleaned.to_csv(output_file, index=False)
    print(f"\n✅ Cleaned dataset saved to: {output_file}")
    
    return df_cleaned

if __name__ == "__main__":
    clean_water_potability_data()

