# Telecom Customer Churn Prediction

A Machine Learning Based Web Application to Predict Customer Churn in the Telecom Industry.

## Project Overview

Telecom Customer Churn Prediction is a machine learning project that predicts whether a customer is likely to leave a telecom service provider.

The project uses a trained Random Forest classification model and a Flask-based web application to generate churn predictions based on customer information.

## Features

- Customer information input form
- Machine Learning based churn prediction
- Churn probability calculation
- Customer risk indication
- Simple and user-friendly interface
- No database required

## Technologies Used

- Python
- Flask
- Scikit-learn
- Pandas
- NumPy
- HTML
- CSS
- Joblib

## Machine Learning Model

**Algorithm:** Random Forest Classifier

The model is trained using a Telecom Customer Churn dataset.

### Model Performance

| Metric | Score |
|---|---:|
| Accuracy | 75.39% |
| Precision (Churn) | 52.57% |
| Recall (Churn) | 71.70% |
| F1-Score (Churn) | 60.66% |

## Project Structure

```text
Customer_Churn_Prediction/
│
├── model/
│   └── churn_model.pkl
│
├── templates/
│   └── index.html
│
├── static/
│   └── style.css
│
├── app.py
├── requirements.txt
└── .gitignore
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/ANILPAL-AP/Customer-Churn-Prediction.git
```

### 2. Open Project Directory

```bash
cd Customer-Churn-Prediction
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Application

```bash
python app.py
```

### 5. Open in Browser

```text
http://127.0.0.1:5000
```

## How It Works

1. Enter customer details.
2. Submit the information.
3. The Flask application processes the input.
4. The trained Random Forest model predicts customer churn.
5. The application displays the prediction and probability.

## Future Improvements

- Improve model performance.
- Add customer data storage.
- Develop an analytics dashboard.
- Compare different machine learning algorithms.

## Disclaimer

This project is developed for educational and demonstration purposes only. Predictions are estimates based on the training dataset and are not guaranteed real-world outcomes.

## Author

Developed as a College Minor Project.

**Project:** Telecom Customer Churn Prediction
