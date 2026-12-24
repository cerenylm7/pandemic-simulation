#!/usr/bin/env python3


import pandas as pd
import numpy as np


def string_to_numeric(value):

    if pd.isna(value):
        return np.nan

    if isinstance(value, str):
        value = value.strip()

        if value.startswith('>') or value.startswith('<'):
            try:
                return float(value[1:])
            except:
                return np.nan

        try:
            return float(value)
        except:
            return np.nan

    return value


def covid_veri_onisleme(df):

    df = df.copy()


    numeric_columns = df.select_dtypes(include=['object']).columns
    for col in numeric_columns:
        if col not in ['Death']:  # Death binary, ona dokunma
            df[col] = df[col].apply(string_to_numeric)


    if 'Age' in df.columns:
        def age_to_numeric(age):
            if isinstance(age, str):
                if '>80' in age:
                    return 85
                elif '>70' in age:
                    return 75
                elif '>60' in age:
                    return 65
                elif '0-60' in age:
                    return 45
                else:
                    return 65
            return age

        df['Age'] = df['Age'].apply(age_to_numeric)


    numeric_columns = df.select_dtypes(include=[np.number]).columns
    for col in numeric_columns:
        df[col] = df[col].fillna(0)


    categorical_columns = df.select_dtypes(include=['object']).columns
    for col in categorical_columns:
        if col not in ['Death']:
            df[col] = df[col].fillna('Unknown')

    return df