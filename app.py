from flask import *
import pymysql
import os
import requests
import datetime
import base64
from requests.auth import HTTPBasicAuth
from flask_cors import CORS 


app = Flask(__name__)
CORS(app) 
app.config["UPLOAD_FOLDER"] = "static/images"

# ==========================
# USER SIGNUP
# ==========================
@app.route("/api/signup", methods=["POST"])
def signup():
    username = request.form["username"]
    email = request.form["email"]
    phone = request.form["phone"]
    password = request.form["password"]

    connection = pymysql.connect(host="mysql-jmwolobi.alwaysdata.net", user="jmwolobi", password="modcom2026", database="jmwolobi_hustlehubkenya")
    cursor = connection.cursor()

    sql = "INSERT INTO users (username,email,phone,password) VALUES (%s,%s,%s,%s)"
    data = (username, email, phone, password)
    cursor.execute(sql, data)
    connection.commit()
    connection.close()

    return jsonify({"message": "Sign up successful"})

# ==========================
# USER LOGIN
# ==========================
@app.route("/api/login", methods=["POST"])
def login():
    email = request.form["email"]
    password = request.form["password"]

    connection = pymysql.connect(host="mysql-jmwolobi.alwaysdata.net", user="jmwolobi", password="modcom2026", database="jmwolobi_hustlehubkenya")
    cursor = connection.cursor(pymysql.cursors.DictCursor)

    sql = "SELECT user_id, username, email, phone FROM users WHERE email=%s AND password=%s"
    data = (email, password)
    cursor.execute(sql, data)

    if cursor.rowcount == 0:
        connection.close()
        return jsonify({"message": "Invalid credentials"})
    else:
        user = cursor.fetchone()
        connection.close()
        # Return user object for React localStorage
        return jsonify({"message": "Login successful", "user": user})

# ==========================
# POST JOB (Updated with application_fee)
# ==========================
@app.route("/api/post_job", methods=["POST"])
def post_job():
    user_id = request.form["user_id"]
    job_title = request.form["job_title"]
    job_description = request.form["job_description"]
    # Capture the application fee from the form
    application_fee = request.form.get("application_fee", 0) 
    job_image = request.files.get("job_image")

    if job_image:
        image_name = job_image.filename
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], image_name)
        job_image.save(file_path)
    else:
        image_name = None

    connection = pymysql.connect(host="mysql-jmwolobi.alwaysdata.net", user="jmwolobi", password="modcom2026", database="jmwolobi_hustlehubkenya")
    cursor = connection.cursor()

    # Updated SQL to include application_fee
    sql = "INSERT INTO jobs (job_title, job_description, job_image, application_fee) VALUES (%s,%s,%s,%s)"
    data = (job_title, job_description,image_name, application_fee)
    cursor.execute(sql, data)
    connection.commit()
    connection.close()

    return jsonify({"message": "Job posted successfully"})

# ==========================
# GET JOBS
# ==========================
@app.route("/api/get_jobs", methods=["GET"])
def get_jobs():
    connection = pymysql.connect(host="mysql-jmwolobi.alwaysdata.net", user="jmwolobi", password="modcom2026", database="jmwolobi_hustlehubkenya")
    cursor = connection.cursor(pymysql.cursors.DictCursor)

    # Fetching all columns including application_fee
    sql = "SELECT * FROM jobs ORDER BY job_id DESC"
    cursor.execute(sql)

    if cursor.rowcount == 0:
        connection.close()
        return jsonify([]) # Return empty array if no jobs
    else:
        jobs = cursor.fetchall()
        connection.close()
        return jsonify(jobs)

# ==========================
# APPLY JOB
# ==========================
@app.route("/api/apply_job", methods=["POST"])
def apply_job():
    user_id = request.form["user_id"]
    job_id = request.form["job_id"]

    connection = pymysql.connect(host="mysql-jmwolobi.alwaysdata.net", user="jmwolobi", password="modcom2026", database="jmwolobi_hustlehubkenya")
    cursor = connection.cursor()

    sql = "INSERT INTO applications (job_id, user_id) VALUES (%s,%s)"
    data = (job_id, user_id)
    cursor.execute(sql, data)
    connection.commit()
    connection.close()

    return jsonify({"message": "Applied successfully"})


# ==========================
# CONTACT US api
# ==========================

@app.route('/api/contact', methods=['POST'])
def contact_form_route():
    # 1. Capture the JSON data from the request
    data = request.json
    
    
    name = data.get('name')
    email = data.get('email')
    subject = data.get('subject')
    message = data.get('message')

    # 3. Simple validation check
    if not name or not email or not message:
        return jsonify({"error": "Please provide name, email, and message"}), 400

    
    return jsonify({"message": "Success! Your message has been received."})

# ==========================
# MPESA PAYMENT(stk_push)
# ==========================

# M-Pesa Credentials (Get these from Safaricom Developer Portal)
CONSUMER_KEY = "YOUR_CONSUMER_KEY"
CONSUMER_SECRET = "YOUR_CONSUMER_SECRET"
BUSINESS_SHORTCODE = "174379"  # Default Sandbox Shortcode
PASSKEY = "bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919"

def get_access_token():
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    r = requests.get(api_url, auth=HTTPBasicAuth(CONSUMER_KEY, CONSUMER_SECRET))
    return r.json()['access_token']

@app.route("/api/stk_push", methods=["POST"])
def stk_push():
    data = request.json
    phone = data.get("phone")
    amount = data.get("amount")
    
    # Format phone to 254...
    if phone.startswith("0"):
        phone = "254" + phone[1:]

    access_token = get_access_token()
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password = base64.b64encode((BUSINESS_SHORTCODE + PASSKEY + timestamp).encode()).decode()

    headers = {"Authorization": f"Bearer {access_token}"}
    
    payload = {
        "BusinessShortCode": BUSINESS_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone,
        "PartyB": BUSINESS_SHORTCODE,
        "PhoneNumber": phone,
        "CallBackURL": "https://yourdomain.com/callback", # Your live URL
        "AccountReference": "HustleHub",
        "TransactionDesc": "Job Application Fee"
    }

    response = requests.post("https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/query", json=payload, headers=headers)
    return jsonify(response.json())
# =========================
# RUN APP
# ==========================
# if __name__ == "__main__":
#     if not os.path.exists("static/images"):
#         os.makedirs("static/images")
#     app.run(debug=True, port=5000)