import sqlite3
import bcrypt
import os

db_path = os.path.join(os.path.dirname(__file__), 'database', 'votesphere.db')

# Generate a fresh correct hash for 'admin123'
new_hash = bcrypt.hashpw(b'admin123', bcrypt.gensalt(12)).decode()

conn = sqlite3.connect(db_path)

# Update the admin password
conn.execute(
    "UPDATE users SET password=? WHERE email='admin@votesphere.gov'",
    (new_hash,)
)
conn.commit()

# Verify it worked
row = conn.execute(
    "SELECT email, password, role FROM users WHERE email='admin@votesphere.gov'"
).fetchone()

if row:
    email, stored_hash, role = row
    match = bcrypt.checkpw(b'admin123', stored_hash.encode())
    print(f"[OK] Admin found: {email} | Role: {role}")
    print(f"[OK] Password 'admin123' matches hash: {match}")
else:
    # Admin not in DB at all — insert fresh
    print("[WARN] Admin user not found — inserting fresh admin account...")
    conn.execute(
        "INSERT INTO users (name, email, password, aadhaar, voter_id, role) VALUES (?,?,?,?,?,?)",
        ('Admin User', 'admin@votesphere.gov', new_hash, '000000000000', 'ADMIN0001', 'admin')
    )
    conn.commit()
    print("[OK] Admin user created successfully.")

conn.close()
print("\nDone! Now restart the Flask server and login with:")
print("  Email   : admin@votesphere.gov")
print("  Password: admin123")
