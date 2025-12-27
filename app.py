from flask import Flask, render_template, request, url_for, Response
import sqlite3
from twilio.rest import Client

app = Flask(__name__)

# --- Twilio SMS settings (use your real values) ---
TWILIO_ACCOUNT_SID = "AC5e7080ddcbaedf4ec1942fd84f59b8a4"
TWILIO_AUTH_TOKEN = "b82944ec16c30e6861e58aa7f1368952"
TWILIO_FROM_NUMBER = "+919881646686"  # Twilio number must be in E.164 format, no spaces [web:193]

sms_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
# -----------------------------------------------


def get_db_connection():
    conn = sqlite3.connect("camps.db")
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/patient")
def patient():
    # Read preferences from query parameters
    city_pref = request.args.get("city", "").strip()
    cost_pref = request.args.get("cost_type", "").strip()
    test_keyword = request.args.get("test_keyword", "").strip()

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM camps")
    rows = cur.fetchall()
    conn.close()

    # Simple scoring model
    scored_camps = []
    for row in rows:
        score = 0

        # City match: +3 points
        if city_pref and row["city"]:
            if city_pref.lower() in row["city"].lower():
                score += 3

        # Cost match: +2 points
        if cost_pref and row["cost_type"]:
            if row["cost_type"].lower().startswith(cost_pref.lower()):
                score += 2

        # Test keyword match: +4 points
        if test_keyword and row["tests_offered"]:
            if test_keyword.lower() in row["tests_offered"].lower():
                score += 4

        score += 1  # base score

        scored_camps.append((score, row))

    scored_camps.sort(key=lambda x: x[0], reverse=True)
    camps_sorted = [item[1] for item in scored_camps]

    return render_template(
        "patient.html",
        camps=camps_sorted,
        city=city_pref,
        cost_type=cost_pref,
        test_keyword=test_keyword,
    )


@app.route("/organizer", methods=["GET", "POST"])
def organizer():
    if request.method == "POST":
        # Read basic fields
        camp_name = request.form.get("camp_name", "").strip()
        organizer_name = request.form.get("organizer_name", "").strip()
        city = request.form.get("city", "").strip()
        pincode = request.form.get("pincode", "").strip()
        cost_type = request.form.get("cost_type", "").strip()
        address = request.form.get("address", "").strip()

        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()

        contact_phone = request.form.get("contact_phone", "").strip()
        contact_email = request.form.get("contact_email", "").strip()

        map_link = request.form.get("map_link", "").strip()
        transport_info = request.form.get("transport_info", "").strip()

        # Collect all selected tests (checkbox names all start with "test_")
        selected_tests = []
        for key, value in request.form.items():
            if key.startswith("test_"):
                selected_tests.append(value)
        tests_offered = ", ".join(selected_tests)

        # Insert into database only if camp_name is not empty
        if camp_name:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO camps (
                    camp_name, organizer_name, city, pincode, cost_type, address,
                    start_date, end_date, start_time, end_time,
                    contact_phone, contact_email, tests_offered,
                    map_link, transport_info
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    camp_name,
                    organizer_name,
                    city,
                    pincode,
                    cost_type,
                    address,
                    start_date,
                    end_date,
                    start_time,
                    end_time,
                    contact_phone,
                    contact_email,
                    tests_offered,
                    map_link,
                    transport_info,
                ),
            )
            conn.commit()
            conn.close()

            return render_template("organizer.html", message="Camp saved successfully!")

        return render_template("organizer.html", message="Please enter at least a camp name.")

    # GET request
    return render_template("organizer.html", message=None)


@app.route("/export_camps_csv")
def export_camps_csv():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM camps")
    rows = cur.fetchall()
    conn.close()

    # Derived test tags for ML-friendly flags
    imaging_keywords = ["ECG", "X-ray", "Ultrasonography", "2D-Echo"]
    cancer_keywords = ["Breast cancer", "Cervical cancer", "Oral cancer"]
    child_keywords = ["Child growth", "Antenatal", "Anemia screening for children", "Pregnancy"]

    csv_lines = []
    header = [
        "id",
        "camp_name",
        "organizer_name",
        "city",
        "pincode",
        "cost_type",
        "address",
        "start_date",
        "end_date",
        "start_time",
        "end_time",
        "contact_phone",
        "contact_email",
        "tests_offered",
        "map_link",
        "transport_info",
        "num_tests",
        "has_imaging",
        "has_cancer_screening",
        "has_child_mother",
    ]
    csv_lines.append(",".join(header))

    for r in rows:
        tests = r["tests_offered"] or ""
        test_list = [t.strip().lower() for t in tests.split(",")] if tests else []

        num_tests = len([t for t in test_list if t])
        has_imaging = int(any(any(keyword.lower() in t for keyword in imaging_keywords) for t in test_list))
        has_cancer = int(any(any(keyword.lower() in t for keyword in cancer_keywords) for t in test_list))
        has_child = int(any(any(keyword.lower() in t for keyword in child_keywords) for t in test_list))

        values = [
            str(r["id"]),
            f"\"{r['camp_name'] or ''}\"",
            f"\"{r['organizer_name'] or ''}\"",
            f"\"{r['city'] or ''}\"",
            f"\"{r['pincode'] or ''}\"",
            f"\"{r['cost_type'] or ''}\"",
            f"\"{r['address'] or ''}\"",
            str(r["start_date"] or ""),
            str(r["end_date"] or ""),
            str(r["start_time"] or ""),
            str(r["end_time"] or ""),
            f"\"{r['contact_phone'] or ''}\"",
            f"\"{r['contact_email'] or ''}\"",
            f"\"{r['tests_offered'] or ''}\"",
            f"\"{r['map_link'] or ''}\"",
            f"\"{r['transport_info'] or ''}\"",
            str(num_tests),
            str(has_imaging),
            str(has_cancer),
            str(has_child),
        ]
        csv_lines.append(",".join(values))

    csv_data = "\n".join(csv_lines)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=camps_export.csv"},
    )


@app.route("/prebook/<int:camp_id>", methods=["GET", "POST"])
def prebook(camp_id):
    conn = get_db_connection()
    cur = conn.cursor()

    # Get camp info (used for both GET and POST)
    cur.execute("SELECT * FROM camps WHERE id = ?", (camp_id,))
    camp = cur.fetchone()

    if not camp:
        conn.close()
        return "Camp not found", 404

    message = None

    if request.method == "POST":
        patient_name = request.form.get("patient_name", "").strip()
        patient_phone = request.form.get("patient_phone", "").strip()
        preferred_date = request.form.get("preferred_date", "").strip()
        preferred_time = request.form.get("preferred_time", "").strip()

        if patient_name and patient_phone:
            # Save booking into 'bookings' table
            cur.execute(
                """
                INSERT INTO bookings (camp_id, patient_name, patient_phone, preferred_date, preferred_time)
                VALUES (?, ?, ?, ?, ?)
                """,
                (camp_id, patient_name, patient_phone, preferred_date, preferred_time),
            )
            conn.commit()

            # Prepare SMS text with map_link
            camp_name = camp["camp_name"]
            start_date = camp["start_date"] or ""
            end_date = camp["end_date"] or ""
            map_link = camp["map_link"] or ""

            sms_body = (
                f"Dear {patient_name}, your pre-booking for '{camp_name}' is received. "
                f"Dates: {start_date} to {end_date}. Location: {map_link}"
            )

            try:
                sms_client.messages.create(
                    body=sms_body,
                    from_=TWILIO_FROM_NUMBER,
                    to=patient_phone,
                )
                message = "Pre-booking saved and SMS sent to your mobile."
            except Exception:
                message = "Pre-booking saved, but SMS could not be sent. Please check your mobile number."
        else:
            message = "Please enter your name and mobile number."

    conn.close()
    return render_template("prebook.html", camp=camp, message=message)


if __name__ == "__main__":
    app.run(debug=True)
