# Telecom Customer Churn Prediction System

## Project Overview
Telecom Customer Churn Prediction is a web-based application developed using Python, Flask, MySQL, HTML, CSS, JavaScript, and Machine Learning.

The system predicts whether a telecom customer is likely to leave the service and helps administrators monitor customer churn risk.

## Features

### Customer Module
- Customer Registration and Login
- Secure Password Hashing
- Customer Dashboard
- Profile Management
- Churn Prediction
- Prediction Result and Risk Analysis

### Admin Module
- Secure Admin Login
- Admin Dashboard
- Customer Management
- Activate and Deactivate Customer Accounts
- Churn Monitoring
- Bulk Customer Churn Prediction
- Churn Risk Analysis and Visualization

## Technologies Used
- Python
- Flask
- MySQL
- HTML5
- CSS3
- JavaScript
- Chart.js
- Pandas
- NumPy
- Scikit-learn
- Joblib

## Project Structure
- `app.py` – Main Flask application
- `config.py` – Application configuration
- `database.py` – Database connection
- `model/` – Trained ML model
- `static/` – CSS and JavaScript files
- `templates/` – HTML templates
- `requirements.txt` – Python dependencies

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/ANILPAL-AP/Customer-Churn-Prediction.git
   ```

2. Open the project directory:
   ```bash
   cd Customer-Churn-Prediction
   ```

3. Create a virtual environment:
   ```bash
   python -m venv venv
   ```

4. Activate the environment:
   ```bash
   venv\Scripts\activate
   ```

5. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

6. Configure the required environment variables in a `.env` file.

7. Run the application:
   ```bash
   python app.py
   ```

## Environment Variables

Configure these variables before running the application:

- `SECRET_KEY`
- `DB_HOST`
- `DB_USER`
- `DB_PASSWORD`
- `DB_NAME`
- `DB_PORT`

## Deployment
The application can be deployed using Render with a remotely accessible MySQL database.

## Disclaimer
Churn predictions are machine learning-based estimates and should not be treated as guaranteed customer behavior.

## Developer
**Anil Kumar Pal**

B.Tech – Computer Science Engineering

AKS University, Satna
