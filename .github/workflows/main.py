import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import os

# Створюємо папку для результатів
if not os.path.exists('output'):
    os.makedirs('output')

print("1. Підключення до БД...")
con = sqlite3.connect('KrevetkaData.db')

# --- (Тут твій код нормалізації, якщо таблиць ще немає) ---
# Для надійності пропишемо це знову, щоб скрипт був автономним
df_raw = pd.read_sql("SELECT * FROM KrevetkaData", con)
df_raw.columns = ['user_id', 'activity_date', 'game_activity_name', 'total_seconds', 'game_name', 'language', 'has_older_device_model', 'age']
df_users = df_raw[['user_id', 'language', 'has_older_device_model', 'age']].drop_duplicates()
df_activity = df_raw[['user_id', 'activity_date', 'game_activity_name', 'total_seconds', 'game_name']]
df_users.to_sql('users', con, if_exists='replace', index=False)
df_activity.to_sql('activity', con, if_exists='replace', index=False)
print("   БД нормалізовано.")

# --- Аналітика: DAU ---
print("2. Розрахунок DAU...")
dau_query = """
SELECT activity_date, COUNT(DISTINCT user_id) as dau_users
FROM activity GROUP BY activity_date ORDER BY activity_date
"""
dau_sql = pd.read_sql(dau_query, con)
dau_sql['activity_date'] = pd.to_datetime(dau_sql['activity_date'])

plt.figure(figsize=(10, 5))
sns.lineplot(x=dau_sql["activity_date"], y=dau_sql['dau_users'], color="red")
plt.title("DAU - Daily User Activity")
plt.grid(True, alpha=0.3)
# Зберігаємо файл замість show()
plt.savefig('output/dau_chart.png')
print("   Графік DAU збережено в output/dau_chart.png")
plt.close()

# --- ML: Підготовка даних ---
print("3. Підготовка даних для ML (Feature Engineering в SQL)...")
ml_query = """
SELECT 
    u.user_id, u.age, u.language, u.has_older_device_model,
    COUNT(DISTINCT a.activity_date) as n_days_active,
    COUNT(DISTINCT a.game_activity_name) as activity_variety,
    MIN(a.activity_date) as first_activity,
    MAX(a.activity_date) as last_activity
FROM users u
JOIN activity a ON u.user_id = a.user_id
GROUP BY u.user_id
"""
ml_df = pd.read_sql(ml_query, con)

ml_df['last_activity'] = pd.to_datetime(ml_df['last_activity'])
ml_df['first_activity'] = pd.to_datetime(ml_df['first_activity'])
max_date = ml_df['last_activity'].max()
ml_df['churn'] = (((max_date - ml_df['last_activity']).dt.days > 7) & ((ml_df['last_activity'] - ml_df['first_activity']).dt.days >= 7)).astype(int)
ml_df['language'] = LabelEncoder().fit_transform(ml_df['language'])

# --- ML: Навчання ---
print("4. Навчання моделі...")
features = ['age', 'language', 'has_older_device_model', 'activity_variety', 'n_days_active']
X = ml_df[features]
y = ml_df['churn']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(X_train, y_train)
acc = rf.score(X_test, y_test)
print(f"   Точність моделі: {acc:.2%}")

# Важливість факторів
importances = pd.Series(rf.feature_importances_, index=features).sort_values(ascending=False)
plt.figure(figsize=(7, 5))
sns.barplot(x=importances.values, y=importances.index, palette="Blues_r")
plt.title(f"Feature Importance (Accuracy: {acc:.2%})")
plt.savefig('output/feature_importance.png')
print("   Графік ML збережено в output/feature_importance.png")
plt.close()

con.close()
print("Готово! Всі результати в папці output/")