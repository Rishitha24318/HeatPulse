from pymongo import MongoClient

def run_diagnostics():
    try:
        # Connect to MongoDB
        client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
        db = client['heatpulse_db']
        
        # Ping the server to ensure it's connected
        client.server_info()
        
        print("\n" + "="*50)
        print("🟢 HEATPULSE MASTER DATABASE DIAGNOSTICS 🟢")
        print("="*50)

        # --- 1. REGISTERED USERS ---
        print("\n[👤 REGISTERED USERS]")
        users = list(db.users.find())
        if not users:
            print("   No users registered yet.")
        else:
            for user in users:
                # Using .get() prevents crashes if a field is missing
                email = user.get('email', 'Unknown')
                joined = user.get('joined', 'N/A')
                print(f"   📧 Email: {email} | Joined: {joined}")

        # --- 2. THERMAL CALCULATIONS ---
        print("\n[🌡️ LATEST THERMAL CALCULATIONS (LIVE API)]")
        reports = list(db.thermal_reports.find().sort("timestamp", -1).limit(5))
        if not reports:
            print("   No thermal reports generated yet.")
        else:
            for report in reports:
                d = report.get('data', {})
                print(f"   📍 Coord: {report.get('lat')}, {report.get('lon')} | Temp: {d.get('temp')}°C | Heat Score: {d.get('score')} | Trees Needed: {d.get('trees_needed', 'N/A')}")

        # --- 3. E-COMMERCE ORDERS ---
        print("\n[💰 LATEST TREE ORDERS (MARKETPLACE)]")
        orders = list(db.tree_orders.find().sort("timestamp", -1).limit(5))
        if not orders:
            print("   No orders placed yet.")
        else:
            for order in orders:
                print(f"   👤 Buyer: {order.get('email', 'Guest')}")
                print(f"   🛒 Ordered: {order.get('quantity')}x {order.get('tree_type')}")
                print(f"   💳 Total Paid: ₹{order.get('total_cost')}")
                print("   " + "-" * 40)
                
        print("\n" + "="*50 + "\n")

    except Exception as e:
        print(f"\n❌ DATABASE ERROR: {e}")
        print("Please ensure MongoDB is running in the background.")

if __name__ == "__main__":
    run_diagnostics()    git credential-manager-core configure    git credential-manager-core configure