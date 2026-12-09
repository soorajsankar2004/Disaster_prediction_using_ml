import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import pickle

data = pd.read_csv("Algerian_forest_fires_dataset_UPDATE.csv", header=1)
data.dropna(inplace=True)
data.drop([122], inplace=True)
data['month'] = pd.to_datetime(data['month'], format='%B').dt.month
data['day'] = pd.to_datetime(data['day'], format='%A').dt.weekday
data['Classes'] = data['Classes'].str.strip()
data['Classes'] = np.where(data['Classes'] == 'fire', 1, 0)
X = data.drop(['Classes'], axis=1)
y = data['Classes']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
rf_classifier = RandomForestClassifier(n_estimators=100, random_state=42)
rf_classifier.fit(X_train_scaled, y_train)
y_pred = rf_classifier.predict(X_test_scaled)
accuracy = accuracy_score(y_test, y_pred)
print("Accuracy:", accuracy)
print("Classification Report:\n", classification_report(y_test, y_pred))
conf_matrix = confusion_matrix(y_test, y_pred)
print("Confusion Matrix:\n", conf_matrix)
with open('random_forest_model.pkl', 'wb') as file:
    pickle.dump(rf_classifier, file)
print("Model saved successfully!")
