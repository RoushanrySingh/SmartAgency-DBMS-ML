from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sqlite3
import os
import random

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "../database/database.db")

# ================= HOME =================
@app.route("/")
def home():
    return "SmartAgency Backend Running 🚀"

# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    root_path = os.path.abspath(os.path.join(BASE_DIR, ".."))
    return send_from_directory(root_path, "dashboard.html")

# ================= INIT DATABASE =================
@app.route("/init-db")
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.executescript("""
    DROP TABLE IF EXISTS users;
    DROP TABLE IF EXISTS agencies;
    DROP TABLE IF EXISTS packages;
    DROP TABLE IF EXISTS coupons;
    DROP TABLE IF EXISTS bookings;

    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        password TEXT,
        is_premium INTEGER DEFAULT 0,
        is_admin INTEGER DEFAULT 0,
        referral_code TEXT
    );

    CREATE TABLE agencies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        rating REAL
    );

    CREATE TABLE packages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agency_id INTEGER,
        destination TEXT,
        price INTEGER
    );

    CREATE TABLE coupons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT,
        discount_percent INTEGER,
        is_premium_only INTEGER DEFAULT 0
    );

    CREATE TABLE bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        package_id INTEGER
    );
    """)

    conn.commit()
    conn.close()
    return "Database initialized successfully!"

# ================= SAMPLE DATA =================
@app.route("/add-sample-data")
def add_sample():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("INSERT INTO agencies (name, rating) VALUES ('TravelGo', 4.5)")
    cursor.execute("INSERT INTO agencies (name, rating) VALUES ('HolidayHub', 4.2)")

    destinations = ["Goa","Delhi","Mumbai","Jaipur","Kerala"]

    for dest in destinations:
        price1 = random.randint(10000,20000)
        price2 = random.randint(12000,22000)
        cursor.execute("INSERT INTO packages (agency_id,destination,price) VALUES (1,?,?,?)".replace("?,?,?","?,?"),(dest,price1))
        cursor.execute("INSERT INTO packages (agency_id,destination,price) VALUES (2,?,?,?)".replace("?,?,?","?,?"),(dest,price2))

    cursor.execute("INSERT INTO coupons (code,discount_percent,is_premium_only) VALUES ('FEST10',10,0)")
    cursor.execute("INSERT INTO coupons (code,discount_percent,is_premium_only) VALUES ('PREMIUM20',20,1)")

    cursor.execute("INSERT INTO users (name,email,password,is_premium,is_admin,referral_code) VALUES ('Roushan','r@gmail.com','123',1,1,'REF123')")
    cursor.execute("INSERT INTO users (name,email,password,is_premium,is_admin,referral_code) VALUES ('User2','u@gmail.com','123',0,0,'REF456')")

    conn.commit()
    conn.close()
    return "Sample data added successfully!"

# ================= REGISTER =================
@app.route("/register", methods=["POST"])
def register():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("INSERT INTO users (name,email,password,referral_code) VALUES (?,?,?,?)",
                   (data["name"],data["email"],data["password"],data["referral"]))

    conn.commit()
    conn.close()
    return {"message":"User registered successfully"}

# ================= LOGIN =================
@app.route("/login", methods=["POST"])
def login():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("SELECT id,is_admin FROM users WHERE email=? AND password=?",
                   (data["email"],data["password"]))

    user = cursor.fetchone()
    conn.close()

    if user:
        return {"message":"Login successful","user_id":user[0],"is_admin":user[1]}
    return {"message":"Invalid credentials"}

# ================= COMPARE ALL =================
@app.route("/compare-all")
def compare_all():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("SELECT DISTINCT destination FROM packages")
    destinations = cursor.fetchall()

    result = []

    for dest in destinations:
        cursor.execute("SELECT price FROM packages WHERE destination=?", (dest[0],))
        prices = [row[0] for row in cursor.fetchall()]
        if prices:
            result.append({
                "destination": dest[0],
                "cheapest": min(prices),
                "highest": max(prices),
                "saved": max(prices)-min(prices)
            })

    conn.close()
    return jsonify(result)

# ================= BOOK PACKAGE =================
@app.route("/book/<int:user_id>/<int:package_id>")
def book(user_id,package_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO bookings (user_id,package_id) VALUES (?,?)",(user_id,package_id))
    conn.commit()
    conn.close()
    return {"message":"Booking successful!"}

# ================= FREQUENT REWARD =================
@app.route("/frequent-reward/<int:user_id>")
def frequent_reward(user_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM bookings WHERE user_id=?",(user_id,))
    count = cursor.fetchone()[0]
    conn.close()

    if count>=5:
        return {"status":"Frequent Customer","bookings_done":count,"extra_discount":"15%"}
    return {"status":"Not Eligible","bookings_done":count}

# ================= APPLY COUPON =================
@app.route("/apply-coupon/<int:user_id>/<code>/<int:price>")
def apply_coupon(user_id,code,price):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("SELECT is_premium FROM users WHERE id=?",(user_id,))
    user = cursor.fetchone()

    cursor.execute("SELECT discount_percent,is_premium_only FROM coupons WHERE code=?",(code,))
    coupon = cursor.fetchone()

    conn.close()

    if not user or not coupon:
        return {"message":"Invalid request"}

    discount,premium_only = coupon
    if premium_only==1 and user[0]==0:
        return {"message":"Premium users only"}

    final_price = price - (price*discount/100)
    return {"final_price":final_price}

# ================= REFERRAL =================
@app.route("/use-referral/<code>")
def referral(code):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE referral_code=?",(code,))
    user = cursor.fetchone()
    conn.close()

    if user:
        return {"message":"Referral applied successfully","reward":500}
    return {"message":"Invalid referral code"}

# ================= ADD DESTINATION (ADMIN) =================
@app.route("/admin/add-destination", methods=["POST"])
def add_destination():
    data = request.json
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO packages (agency_id,destination,price) VALUES (1,?,?,?)".replace("?,?,?","?,?"),(data["destination"],data["price"]))
    conn.commit()
    conn.close()
    return {"message":"Destination added"}

# ================= ML RECOMMEND =================
@app.route("/recommend/<int:budget>")
def recommend(budget):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT id,destination,price FROM packages WHERE price<=?",(budget,))
    data = cursor.fetchall()
    conn.close()
    return jsonify(data)

if __name__=="__main__":
    app.run(debug=True)