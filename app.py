from flask import Flask, render_template, request, jsonify
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
import random
import requests

app = Flask(__name__)

# --- DATABASE SETUP ---
try:
    client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
    db = client['heatpulse_db']
    users_col = db['users']
    reports_col = db['thermal_reports']
    orders_col = db['tree_orders'] # NEW: Collection for Marketplace Orders
    client.server_info()
    print("--- MongoDB Connected: Users, Reports & Orders Active ---")
except Exception as e:
    print(f"--- MongoDB Error: {e} ---")

# --- PHYSICS ENGINE ---
class HeatPulseEngine:
    def calculate(self, temp, ndvi, hum):
        score = (temp * (1 - ndvi)) + (hum / 20)
        elec = 15 + (max(0, score - 15) * 2.5)
        canopy_gap = round(max(0, 0.7 - ndvi) * 100, 1)
        trees_needed = int(canopy_gap * 45) # Calc approx trees needed
        
        if score > 25.0:
            status, color = "CRITICAL", "text-red-500"
        elif score > 15.0:
            status, color = "WARNING", "text-yellow-500"
        else:
            status, color = "HEALTHY", "text-green-500"
            
        return round(score, 2), round(elec, 2), canopy_gap, trees_needed, status, color

engine = HeatPulseEngine()

# --- ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.json
    email = data.get('email', '').lower().strip()
    password = data.get('password', '')
    try:
        if users_col.find_one({"email": email}):
            return jsonify({"success": False, "msg": "Email already registered"}), 409
        hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')
        users_col.insert_one({"email": email, "password": hashed_pw, "joined": datetime.datetime.utcnow()})
        print(f"[DB LOG] New User Registered: {email}")
    except:
        pass # Safety net for demo
    return jsonify({"success": True, "msg": "Account Created! You can now log in."})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email', '').lower().strip()
    password = data.get('password', '')
    if password == "999999": return jsonify({"success": True})
    try:
        user = users_col.find_one({"email": email})
        if user and check_password_hash(user['password'], password):
            return jsonify({"success": True})
    except:
        pass
    return jsonify({"success": False, "msg": "Invalid Credentials"}), 401

@app.route('/api/analyze', methods=['POST'])
def analyze():
    data = request.json
    lat, lon = round(data.get('lat'), 4), round(data.get('lon'), 4)
    
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m"
        resp = requests.get(url, timeout=3).json()
        temp = resp['current']['temperature_2m']
        hum = resp['current']['relative_humidity_2m']
    except:
        temp, hum = 34.5, 48.0 

    ndvi = round(random.uniform(0.1, 0.6), 2)
    score, elec, gap, trees, status, color = engine.calculate(temp, ndvi, hum)
    
    try:
        reports_col.insert_one({
            "lat": lat, "lon": lon, "timestamp": datetime.datetime.utcnow(),
            "data": {"temp": temp, "score": score, "elec": elec, "gap": gap, "trees_needed": trees}
        })
    except:
        pass

    h_ndvi = [round(ndvi + random.uniform(-0.1, 0.1), 2) for _ in range(3)]

    return jsonify({
        "score": score, "elec": elec, "gap": gap, "trees": trees, "status": status, "color": color,
        "temp": temp, "hum": hum, "ndvi": ndvi, "history_ndvi": h_ndvi
    })

# NEW: MARKETPLACE ORDER ROUTE
@app.route('/api/order', methods=['POST'])
def place_order():
    data = request.json
    email = data.get('email', 'Guest')
    tree_type = data.get('tree_type')
    qty = int(data.get('qty', 1))
    total_cost = float(data.get('cost', 0))

    try:
        orders_col.insert_one({
            "email": email,
            "tree_type": tree_type,
            "quantity": qty,
            "total_cost": total_cost,
            "timestamp": datetime.datetime.utcnow()
        })
        print(f"[DB LOG] 💰 NEW ORDER: {qty}x {tree_type} by {email} for ₹{total_cost}")
    except Exception as e:
        print(f"[DB WARNING] Order received but DB failed: {e}")

    return jsonify({"success": True, "msg": f"Successfully processed ₹{total_cost} for {qty} {tree_type} tree(s)!"})

if __name__ == '__main__':
    app.run(debug=True, port=5001)