
import os
import logging
from pathlib import Path

import pandas as pd
import joblib

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from config import Config
from database import get_db_connection

# ==========================================
# Flask Configuration
# ==========================================

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(
        os.getenv("SESSION_COOKIE_SECURE", "False").lower() == "true"
    ),
    PERMANENT_SESSION_LIFETIME=1800
)

logging.basicConfig(level=logging.INFO)
# ==========================================
# Project Paths
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model" / "churn_model.pkl"


# ==========================================
# Load ML Model
# ==========================================

model_data = joblib.load(MODEL_PATH)

model = model_data["model"]
threshold = float(model_data["threshold"])

app.logger.info("ML Model Loaded Successfully")


# ==========================================
# Home
# ==========================================

@app.route("/")
def home():

    if session.get("customer_id"):
        return redirect(url_for("customer_dashboard"))

    if session.get("admin_id"):
        return redirect(url_for("admin_dashboard"))

    return redirect(url_for("customer_login"))


# ==========================================
# Customer Registration
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def customer_register():

    if request.method == "POST":

        connection = None
        cursor = None

        try:
            full_name = request.form["full_name"].strip()
            email = request.form["email"].strip().lower()
            mobile_number = request.form["mobile_number"].strip()
            gender = request.form["gender"]
            age = int(request.form["age"])
            city = request.form["city"].strip()
            password = request.form["password"]
            confirm_password = request.form["confirm_password"]

            if not all([
                full_name, email, mobile_number,
                gender, city, password
            ]):
                raise ValueError("All fields are required.")

            if age < 18 or age > 100:
                raise ValueError("Age must be between 18 and 100.")

            if password != confirm_password:
                raise ValueError("Passwords do not match.")

            if len(password) < 8:
                raise ValueError(
                    "Password must contain at least 8 characters."
                )

            password_hash = generate_password_hash(password)

            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT customer_id
                FROM customers
                WHERE email = %s OR mobile_number = %s
                """,
                (email, mobile_number)
            )

            if cursor.fetchone():
                raise ValueError(
                    "Email or mobile number already registered."
                )

            cursor.execute(
                """
                INSERT INTO customers
                (
                    customer_code, full_name, email,
                    mobile_number, password_hash, gender,
                    age, senior_citizen, partner, dependents,
                    city, account_status
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, 'active'
                )
                """,
                (
                    "TEL" + os.urandom(5).hex().upper(),
                    full_name,
                    email,
                    mobile_number,
                    password_hash,
                    gender,
                    age,
                    1 if age >= 60 else 0,
                    "No",
                    "No",
                    city
                )
            )

            customer_id = cursor.lastrowid

            # Default Services
            cursor.execute(
                """
                INSERT INTO customer_services
                (
                    customer_id,
                    phone_service,
                    multiple_lines,
                    international_calling,
                    internet_service,
                    online_security,
                    online_backup,
                    device_protection,
                    tech_support,
                    streaming_tv,
                    streaming_movies
                )
                VALUES (
                    %s, 'No', 'No phone service', 'No', 'No',
                    'No internet service', 'No internet service',
                    'No internet service', 'No internet service',
                    'No internet service', 'No internet service'
                )
                """,
                (customer_id,)
            )

            # Default Subscription
            cursor.execute(
                """
                INSERT INTO customer_subscriptions
                (
                    customer_id,
                    current_recharge_plan,
                    contract,
                    monthly_charges,
                    total_charges,
                    tenure,
                    paperless_billing,
                    payment_method
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    customer_id,
                    "Not Selected",
                    "Month-to-month",
                    0.00,
                    0.00,
                    0,
                    "No",
                    "Electronic check"
                )
            )

            # Default Usage
            cursor.execute(
                """
                INSERT INTO customer_usage
                (
                    customer_id,
                    monthly_data_usage_gb,
                    monthly_call_minutes,
                    monthly_sms_usage,
                    recharge_frequency
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (customer_id, 0, 0, 0, 0)
            )

            connection.commit()

            flash(
                "Registration successful. Please login.",
                "success"
            )

            return redirect(url_for("customer_login"))

        except ValueError as error:

            if connection:
                connection.rollback()

            flash(str(error), "danger")

        except Exception:

            if connection:
                connection.rollback()

            app.logger.exception("Registration failed.")

            flash(
                "Registration failed. Please try again.",
                "danger"
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("auth/register.html")


# ==========================================
# Customer Login
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def customer_login():

    if request.method == "POST":

        connection = None
        cursor = None

        try:
            email = request.form["email"].strip().lower()
            password = request.form["password"]

            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT *
                FROM customers
                WHERE email = %s
                """,
                (email,)
            )

            customer = cursor.fetchone()

            if not customer:
                flash("Invalid email or password.", "danger")
                return render_template("auth/login.html")

            if not check_password_hash(
                customer["password_hash"], password
            ):
                flash("Invalid email or password.", "danger")
                return render_template("auth/login.html")

            if customer["account_status"] != "active":
                flash("Your account is inactive.", "danger")
                return render_template("auth/login.html")

            session.clear()
            session["customer_id"] = customer["customer_id"]
            session["customer_name"] = customer["full_name"]

            return redirect(url_for("customer_dashboard"))

        except Exception:

            app.logger.exception("Customer login failed.")

            flash(
                "Login failed. Please try again.",
                "danger"
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("auth/login.html")


# ==========================================
# Customer Logout
# ==========================================

@app.route("/customer/logout")
def customer_logout():

    session.clear()

    flash("Logged out successfully.", "success")

    return redirect(url_for("customer_login"))


# ==========================================
# Admin Login
# ==========================================

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        connection = None
        cursor = None

        try:
            username = request.form["username"].strip()
            password = request.form["password"]

            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT *
                FROM admins
                WHERE username = %s
                """,
                (username,)
            )

            admin = cursor.fetchone()

            if not admin or not check_password_hash(
                admin["password_hash"], password
            ):
                flash("Invalid admin credentials.", "danger")
                return render_template("admin/login.html")

            if admin["account_status"] != "active":
                flash("Admin account is inactive.", "danger")
                return render_template("admin/login.html")

            session.clear()
            session["admin_id"] = admin["admin_id"]
            session["admin_name"] = admin["full_name"]

            return redirect(url_for("admin_dashboard"))

        except Exception:

            app.logger.exception("Admin login failed.")

            flash(
                "Admin login failed. Please try again.",
                "danger"
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("admin/login.html")


# ==========================================
# Admin Logout
# ==========================================

@app.route("/admin/logout")
def admin_logout():

    session.clear()

    flash("Admin logged out successfully.", "success")

    return redirect(url_for("admin_login"))


# ==========================================
# Customer Dashboard
# ==========================================

@app.route("/customer/dashboard")
def customer_dashboard():

    if not session.get("customer_id"):
        return redirect(url_for("customer_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        customer_id = session["customer_id"]

        cursor.execute(
            """
            SELECT *
            FROM customers
            WHERE customer_id = %s
            """,
            (customer_id,)
        )

        customer = cursor.fetchone()

        if not customer:
            session.clear()

            flash(
                "Customer account not found.",
                "danger"
            )

            return redirect(url_for("customer_login"))

        cursor.execute(
            """
            SELECT *
            FROM customer_subscriptions
            WHERE customer_id = %s
            """,
            (customer_id,)
        )

        subscription = cursor.fetchone()

        cursor.execute(
            """
            SELECT *
            FROM customer_services
            WHERE customer_id = %s
            """,
            (customer_id,)
        )

        services = cursor.fetchone()

        return render_template(
            "customer/dashboard.html",
            customer=customer,
            subscription=subscription,
            services=services
        )

    except Exception:

        app.logger.exception("Customer dashboard failed.")

        flash(
            "Unable to load dashboard.",
            "danger"
        )

        return redirect(url_for("customer_login"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# Customer Telecom Profile
# ==========================================

@app.route("/customer/profile", methods=["GET", "POST"])
def customer_profile():

    if not session.get("customer_id"):
        return redirect(url_for("customer_login"))

    connection = None
    cursor = None

    if request.method == "POST":

        try:
            customer_id = session["customer_id"]

            senior_citizen = int(request.form["SeniorCitizen"])
            partner = request.form["Partner"]
            dependents = request.form["Dependents"]

            phone_service = request.form["PhoneService"]
            multiple_lines = request.form["MultipleLines"]

            internet_service = request.form["InternetService"]
            online_security = request.form["OnlineSecurity"]
            online_backup = request.form["OnlineBackup"]
            device_protection = request.form["DeviceProtection"]
            tech_support = request.form["TechSupport"]
            streaming_tv = request.form["StreamingTV"]
            streaming_movies = request.form["StreamingMovies"]

            tenure = int(request.form["tenure"])
            contract = request.form["Contract"]
            monthly_charges = float(request.form["MonthlyCharges"])
            total_charges = float(request.form["TotalCharges"])
            paperless_billing = request.form["PaperlessBilling"]
            payment_method = request.form["PaymentMethod"]

            if senior_citizen not in (0, 1):
                raise ValueError("Invalid senior citizen value.")

            if tenure < 0 or tenure > 100:
                raise ValueError(
                    "Tenure must be between 0 and 100."
                )

            if monthly_charges < 0 or total_charges < 0:
                raise ValueError("Charges cannot be negative.")

            if phone_service == "No":
                multiple_lines = "No phone service"

            if internet_service == "No":

                online_security = "No internet service"
                online_backup = "No internet service"
                device_protection = "No internet service"
                tech_support = "No internet service"
                streaming_tv = "No internet service"
                streaming_movies = "No internet service"

            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """
                UPDATE customers
                SET senior_citizen = %s,
                    partner = %s,
                    dependents = %s
                WHERE customer_id = %s
                """,
                (
                    senior_citizen,
                    partner,
                    dependents,
                    customer_id
                )
            )

            cursor.execute(
                """
                UPDATE customer_services
                SET phone_service = %s,
                    multiple_lines = %s,
                    internet_service = %s,
                    online_security = %s,
                    online_backup = %s,
                    device_protection = %s,
                    tech_support = %s,
                    streaming_tv = %s,
                    streaming_movies = %s
                WHERE customer_id = %s
                """,
                (
                    phone_service,
                    multiple_lines,
                    internet_service,
                    online_security,
                    online_backup,
                    device_protection,
                    tech_support,
                    streaming_tv,
                    streaming_movies,
                    customer_id
                )
            )

            cursor.execute(
                """
                UPDATE customer_subscriptions
                SET contract = %s,
                    monthly_charges = %s,
                    total_charges = %s,
                    tenure = %s,
                    paperless_billing = %s,
                    payment_method = %s
                WHERE customer_id = %s
                """,
                (
                    contract,
                    monthly_charges,
                    total_charges,
                    tenure,
                    paperless_billing,
                    payment_method,
                    customer_id
                )
            )

            connection.commit()

            flash(
                "Telecom profile saved successfully!",
                "success"
            )

            return redirect(url_for("customer_dashboard"))

        except ValueError as error:

            if connection:
                connection.rollback()

            flash(str(error), "danger")

        except Exception:

            if connection:
                connection.rollback()

            app.logger.exception(
                "Customer profile update failed."
            )

            flash(
                "Unable to save telecom profile.",
                "danger"
            )

        finally:

            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("customer/profile.html")


# ==========================================
# Admin Customer Management
# ==========================================

@app.route("/admin/customers")
def admin_customers():

    if not session.get("admin_id"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        search = request.args.get("search", "").strip()

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if search:

            query = """
                SELECT customer_id, customer_code, full_name,
                       email, mobile_number, account_status
                FROM customers
                WHERE full_name LIKE %s
                   OR email LIKE %s
                   OR mobile_number LIKE %s
                ORDER BY customer_id DESC
            """

            value = f"%{search}%"

            cursor.execute(
                query,
                (value, value, value)
            )

        else:

            cursor.execute("""
                SELECT customer_id, customer_code, full_name,
                       email, mobile_number, account_status
                FROM customers
                ORDER BY customer_id DESC
            """)

        customers = cursor.fetchall()

        return render_template(
            "admin/dashboard.html",
            customers=customers,
            search=search
        )

    except Exception:

        app.logger.exception(
            "Admin customer management failed."
        )

        flash(
            "Unable to load customers.",
            "danger"
        )

        return redirect(url_for("admin_dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# Admin Activate / Deactivate Customer
# ==========================================

@app.route(
    "/admin/customer/<int:customer_id>/toggle",
    methods=["POST"]
)
def admin_toggle_customer(customer_id):

    if not session.get("admin_id"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE customers
            SET account_status =
                CASE
                    WHEN account_status = 'active'
                    THEN 'inactive'
                    ELSE 'active'
                END
            WHERE customer_id = %s
            """,
            (customer_id,)
        )

        if cursor.rowcount == 0:

            flash(
                "Customer not found.",
                "danger"
            )

        else:

            connection.commit()

            flash(
                "Customer status updated successfully.",
                "success"
            )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Customer status update failed."
        )

        flash(
            "Unable to update customer status.",
            "danger"
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_customers"))


# ==========================================
# Admin Dashboard
# ==========================================

@app.route("/admin/dashboard")
def admin_dashboard():

    if not session.get("admin_id"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Total Customers
        cursor.execute("""
            SELECT COUNT(*) AS total_customers
            FROM customers
        """)

        total_customers = cursor.fetchone()["total_customers"]

        # Active Customers
        cursor.execute("""
            SELECT COUNT(*) AS active_customers
            FROM customers
            WHERE account_status = 'active'
        """)

        active_customers = cursor.fetchone()["active_customers"]

        # Inactive Customers
        cursor.execute("""
            SELECT COUNT(*) AS inactive_customers
            FROM customers
            WHERE account_status = 'inactive'
        """)

        inactive_customers = cursor.fetchone()["inactive_customers"]

        # Latest Prediction Per Customer
        risk_counts = {
            "High": 0,
            "Medium": 0,
            "Low": 0
        }

        cursor.execute("""
            SELECT cp.risk_level, COUNT(*) AS total
            FROM churn_predictions cp
            INNER JOIN (
                SELECT customer_id,
                       MAX(prediction_id) AS latest_id
                FROM churn_predictions
                GROUP BY customer_id
            ) latest
            ON cp.prediction_id = latest.latest_id
            GROUP BY cp.risk_level
        """)

        for row in cursor.fetchall():

            if row["risk_level"] in risk_counts:
                risk_counts[row["risk_level"]] = row["total"]

        # Churn Summary: Latest Prediction Per Customer
        cursor.execute("""
            SELECT
                COUNT(*) AS total,

                COALESCE(SUM(
                    CASE
                        WHEN cp.churn_prediction = 'Yes'
                        THEN 1 ELSE 0
                    END
                ), 0) AS churn_yes,

                COALESCE(SUM(
                    CASE
                        WHEN cp.churn_prediction = 'No'
                        THEN 1 ELSE 0
                    END
                ), 0) AS churn_no

            FROM churn_predictions cp

            INNER JOIN (
                SELECT customer_id,
                       MAX(prediction_id) AS latest_id
                FROM churn_predictions
                GROUP BY customer_id
            ) latest

            ON cp.prediction_id = latest.latest_id
        """)

        churn_summary = cursor.fetchone()

        total_churn_customers = churn_summary["total"]
        churn_yes = churn_summary["churn_yes"]
        churn_no = churn_summary["churn_no"]

        churn_rate = (
            round(
                (churn_yes / total_churn_customers) * 100,
                1
            )
            if total_churn_customers > 0
            else 0
        )

        # Recent Customers
        cursor.execute("""
            SELECT
                customer_id,
                customer_code,
                full_name,
                email,
                account_status,
                created_at
            FROM customers
            ORDER BY customer_id DESC
            LIMIT 5
        """)

        recent_customers = cursor.fetchall()

        return render_template(
            "admin/dashboard.html",
            total_customers=total_customers,
            active_customers=active_customers,
            inactive_customers=inactive_customers,
            recent_customers=recent_customers,
            risk_counts=risk_counts,
            churn_yes=churn_yes,
            churn_no=churn_no,
            total_churn_customers=total_churn_customers,
            churn_rate=churn_rate
        )

    except Exception:

        app.logger.exception("Admin dashboard failed.")

        flash(
            "Unable to load admin dashboard.",
            "danger"
        )

        return redirect(url_for("admin_login"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# Admin Churn Monitoring
# ==========================================

@app.route("/admin/churn")
def admin_churn():

    if not session.get("admin_id"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        search = request.args.get("search", "").strip()
        risk = request.args.get("risk", "").strip()

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                c.customer_id,
                c.customer_code,
                c.full_name,
                c.email,
                cp.churn_prediction,
                cp.churn_probability,
                cp.threshold_value,
                cp.risk_level,
                cp.created_at

            FROM churn_predictions cp

            INNER JOIN customers c
                ON cp.customer_id = c.customer_id

            INNER JOIN (
                SELECT customer_id,
                       MAX(prediction_id) AS latest_id
                FROM churn_predictions
                GROUP BY customer_id
            ) latest

            ON cp.prediction_id = latest.latest_id

            WHERE 1=1
        """

        params = []

        if search:

            query += """
                AND (
                    c.customer_code LIKE %s
                    OR c.full_name LIKE %s
                    OR c.email LIKE %s
                )
            """

            value = f"%{search}%"

            params.extend([
                value,
                value,
                value
            ])

        if risk in ("High", "Medium", "Low"):

            query += " AND cp.risk_level = %s"
            params.append(risk)

        query += " ORDER BY cp.created_at DESC"

        cursor.execute(query, tuple(params))

        predictions = cursor.fetchall()

        return render_template(
            "admin/churn.html",
            predictions=predictions,
            search=search,
            risk=risk
        )

    except Exception:

        app.logger.exception(
            "Admin churn monitoring failed."
        )

        flash(
            "Unable to load churn records.",
            "danger"
        )

        return redirect(url_for("admin_dashboard"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ==========================================
# Run Churn Prediction for All Customers
# ==========================================

@app.route(
    "/admin/run-all-predictions",
    methods=["POST"]
)
def admin_run_all_predictions():

    if not session.get("admin_id"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Fetch Active Customer Features
        cursor.execute("""
            SELECT
                c.customer_id,
                c.gender,
                c.senior_citizen AS SeniorCitizen,
                c.partner AS Partner,
                c.dependents AS Dependents,

                cs.phone_service AS PhoneService,
                cs.multiple_lines AS MultipleLines,
                cs.internet_service AS InternetService,
                cs.online_security AS OnlineSecurity,
                cs.online_backup AS OnlineBackup,
                cs.device_protection AS DeviceProtection,
                cs.tech_support AS TechSupport,
                cs.streaming_tv AS StreamingTV,
                cs.streaming_movies AS StreamingMovies,

                sub.tenure,
                sub.contract AS Contract,
                sub.paperless_billing AS PaperlessBilling,
                sub.payment_method AS PaymentMethod,
                sub.monthly_charges AS MonthlyCharges,
                sub.total_charges AS TotalCharges

            FROM customers c

            INNER JOIN customer_services cs
                ON c.customer_id = cs.customer_id

            INNER JOIN customer_subscriptions sub
                ON c.customer_id = sub.customer_id

            WHERE c.account_status = 'active'

            ORDER BY c.customer_id
        """)

        customers = cursor.fetchall()

        if not customers:

            flash(
                "No active customer records found.",
                "warning"
            )

            return redirect(url_for("admin_dashboard"))

        # Exact 19 Model Features
        feature_columns = [
            "gender",
            "SeniorCitizen",
            "Partner",
            "Dependents",
            "tenure",
            "PhoneService",
            "MultipleLines",
            "InternetService",
            "OnlineSecurity",
            "OnlineBackup",
            "DeviceProtection",
            "TechSupport",
            "StreamingTV",
            "StreamingMovies",
            "Contract",
            "PaperlessBilling",
            "PaymentMethod",
            "MonthlyCharges",
            "TotalCharges"
        ]

        df = pd.DataFrame(customers)

        X = df[feature_columns]

        # Predict Churn Probability
        yes_index = list(model.classes_).index("Yes")

        probabilities = model.predict_proba(X)[:, yes_index]

        inserted_count = 0
        updated_count = 0

        # Save or Update: One Latest Row Per Customer
        for customer, probability in zip(
            customers,
            probabilities
        ):

            customer_id = customer["customer_id"]

            probability_percent = float(probability * 100)

            prediction = (
                "Yes"
                if probability >= threshold
                else "No"
            )

            if probability_percent >= 70:
                risk_level = "High"

            elif probability_percent >= 40:
                risk_level = "Medium"

            else:
                risk_level = "Low"

            # Find Existing Prediction
            cursor.execute(
                """
                SELECT prediction_id
                FROM churn_predictions
                WHERE customer_id = %s
                ORDER BY prediction_id DESC
                LIMIT 1
                """,
                (customer_id,)
            )

            existing_prediction = cursor.fetchone()

            if existing_prediction:

                # Update Existing Latest Prediction
                cursor.execute(
                    """
                    UPDATE churn_predictions
                    SET
                        churn_prediction = %s,
                        churn_probability = %s,
                        threshold_value = %s,
                        risk_level = %s,
                        created_at = CURRENT_TIMESTAMP
                    WHERE prediction_id = %s
                    """,
                    (
                        prediction,
                        round(probability_percent, 2),
                        threshold,
                        risk_level,
                        existing_prediction["prediction_id"]
                    )
                )

                updated_count += 1

            else:

                # Insert Only For New Customer
                cursor.execute(
                    """
                    INSERT INTO churn_predictions
                    (
                        customer_id,
                        churn_prediction,
                        churn_probability,
                        threshold_value,
                        risk_level
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        customer_id,
                        prediction,
                        round(probability_percent, 2),
                        threshold,
                        risk_level
                    )
                )

                inserted_count += 1

        connection.commit()

        flash(
            f"Prediction completed! New: {inserted_count}, "
            f"Updated: {updated_count}",
            "success"
        )

    except Exception:

        if connection:
            connection.rollback()

        app.logger.exception(
            "Bulk churn prediction failed."
        )

        flash(
            "Prediction failed. Please check application logs.",
            "danger"
        )

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return redirect(url_for("admin_churn"))


# ==========================================
# Health Check
# ==========================================

@app.route("/health")
def health():

    return {
        "status": "healthy",
        "model_loaded": True
    }, 200


# ==========================================
# Run Application
# ==========================================

if __name__ == "__main__":

    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )