import sqlite3

# Create database connection
connection = sqlite3.connect("camps.db")
cursor = connection.cursor()

# ------------------------------
# Create CAMPS table
# ------------------------------
cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS camps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        camp_name TEXT NOT NULL,
        organizer_name TEXT,
        city TEXT,
        pincode TEXT,
        cost_type TEXT,
        address TEXT,
        start_date TEXT,
        end_date TEXT,
        start_time TEXT,
        end_time TEXT,
        contact_phone TEXT,
        contact_email TEXT,
        tests_offered TEXT,
        map_link TEXT,
        transport_info TEXT
    );
    """
)

# ------------------------------
# Create BOOKINGS table
# ------------------------------
cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        camp_id INTEGER NOT NULL,
        patient_name TEXT NOT NULL,
        patient_phone TEXT NOT NULL,
        preferred_date TEXT,
        preferred_time TEXT,
        
        FOREIGN KEY (camp_id) REFERENCES camps(id)
    );
    """
)

# Save and close
connection.commit()
connection.close()
