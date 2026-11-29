import sqlite3
from datetime import date, datetime

from flask import Flask, render_template, request, redirect, url_for, jsonify, g
from database import get_connection

app = Flask(__name__)


@app.teardown_appcontext
def close_open_connections(error):
    """Safety net: close any database connection a route left open."""
    for connection in g.pop("open_connections", []):
        connection.close()


def message_page(message, back_url, back_text="Go Back", status=400):
    """Show a styled error page instead of plain text."""
    return render_template(
        "message.html",
        message=message,
        back_url=back_url,
        back_text=back_text
    ), status


@app.route("/")
def home():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("SELECT * FROM students")

        students = cursor.fetchall()

    finally:
        connection.close()

    return render_template(
        "index.html",
        students=students
    )


@app.route("/add", methods=["GET", "POST"])
def add():

    success = None
    error = None

    if request.method == "POST":

        roll_text = request.form.get("roll", "").strip()
        name = request.form.get("name", "").strip()

        if not roll_text or not name:
            error = "Roll number and student name are required"

        else:
            try:
                roll = int(roll_text)

            except ValueError:
                error = "Roll number must be a number"

            else:
                connection = get_connection()

                try:
                    cursor = connection.cursor()

                    cursor.execute("""
                        INSERT INTO students (roll_no, name)
                        VALUES (?, ?)
                    """, (roll, name))

                    connection.commit()

                    success = "Student Added Successfully"

                except sqlite3.IntegrityError:
                    error = "Roll number already exists"

                except sqlite3.Error:
                    error = "Could not add the student. Please try again"

                finally:
                    connection.close()

    return render_template(
        "add.html",
        success=success,
        error=error
    )

@app.route("/manage_marks", methods=["GET", "POST"])
def manage_marks():
    success = request.args.get("success")
    error = request.args.get("error")

    connection = get_connection()
    cursor = connection.cursor()

    # Get all subjects
    cursor.execute("SELECT * FROM subjects")
    subjects = cursor.fetchall()

    # Add marks
    if request.method == "POST":
        try:
            roll_no = int(request.form["roll"])
            subject_id = int(request.form["subject"])
            marks = int(request.form["marks"])

            if marks < 0 or marks > 100:
                error = "Marks must be between 0 and 100"
            else:
                cursor.execute("""
                    INSERT INTO marks (roll_no, subject_id, marks)
                    VALUES (?, ?, ?)
                """, (roll_no, subject_id, marks))

                connection.commit()
                success = "Marks Added Successfully"

        except ValueError:
            error = "Invalid Input"

        except sqlite3.IntegrityError as e:
            if "UNIQUE" in str(e):
                error = "Marks already exist for this subject!"
            else:
                error = "Student or Subject Not Found"

        except sqlite3.Error:
            error = "Could not save the marks. Please try again"

    # Get existing marks
    cursor.execute("""
        SELECT
            marks.mark_id,
            students.roll_no,
            students.name,
            subjects.subject_name,
            marks.marks
        FROM marks
        JOIN students
            ON marks.roll_no = students.roll_no
        JOIN subjects
            ON marks.subject_id = subjects.subject_id
        ORDER BY students.roll_no
    """)

    marks_data = cursor.fetchall()

    connection.close()

    return render_template(
        "manage_marks.html",
        subjects=subjects,
        marks=marks_data,
        success=success,
        error=error
    )
    
@app.route("/update_marks", methods=["POST"])
def update_marks():
    try:
        mark_id = int(request.form["mark_id"])
        new_marks = int(request.form["new_marks"])

        if new_marks < 0 or new_marks > 100:
            return redirect(
                url_for(
                    "manage_marks",
                    error="Marks must be between 0 and 100"
                )
            )

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE marks
            SET marks = ?
            WHERE mark_id = ?
        """, (new_marks, mark_id))

        connection.commit()

        if cursor.rowcount == 0:
            connection.close()
            return redirect(
                url_for(
                    "manage_marks",
                    error="Mark ID Not Found"
                )
            )

        connection.close()

        return redirect(
            url_for(
                "manage_marks",
                success="Marks Updated Successfully"
            )
        )

    except ValueError:
        return redirect(
            url_for(
                "manage_marks",
                error="Invalid Input"
            )
        )
        
@app.route("/delete_marks", methods=["POST"])
def delete_marks():
    try:
        mark_id = int(request.form["mark_id"])

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM marks
            WHERE mark_id = ?
        """, (mark_id,))

        connection.commit()

        if cursor.rowcount == 0:
            connection.close()
            return redirect(
                url_for(
                    "manage_marks",
                    error="Mark ID Not Found"
                )
            )

        connection.close()

        return redirect(
            url_for(
                "manage_marks",
                success="Marks Deleted Successfully"
            )
        )

    except ValueError:
        return redirect(
            url_for(
                "manage_marks",
                error="Invalid Mark ID"
            )
        )


    
@app.route("/marks")
def view_marks():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            students.roll_no,
            students.name,
            subjects.subject_name,
            marks.marks
        FROM marks
        JOIN students
            ON marks.roll_no = students.roll_no
        JOIN subjects
            ON marks.subject_id = subjects.subject_id
        ORDER BY students.roll_no
    """)

    marks = cursor.fetchall()

    connection.close()

    return render_template(
        "marks.html",
        marks=marks
    )
    
@app.route("/result", methods=["GET"])
def result():

    roll_text = request.args.get("roll_no", "").strip()

    if not roll_text:
        return message_page(
            "Roll number is required",
            url_for("home"),
            "Back to Home"
        )

    try:
        roll_no = int(roll_text)

    except ValueError:
        return message_page(
            "Roll number must be a number",
            url_for("home"),
            "Back to Home"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                students.roll_no,
                students.name,
                subjects.subject_name,
                marks.marks
            FROM marks
            JOIN students
                ON marks.roll_no = students.roll_no
            JOIN subjects
                ON marks.subject_id = subjects.subject_id
            WHERE students.roll_no = ?
        """, (roll_no,))

        result_data = cursor.fetchall()

    finally:
        connection.close()

    return render_template(
        "result.html",
        result_data=result_data
    )

@app.route("/display")
def display():

    connection = get_connection()
    cursor=connection.cursor()
    cursor.execute("select * from students")
    students = cursor.fetchall()
    connection.close()

    return render_template(
        "display.html",
        students=students
    )

@app.route("/search", methods=["GET", "POST"])
def search():
    
    found=None
    error=None
    if request.method=="POST":
        try:
            roll=int(request.form["roll"])
            
            connection = get_connection()
            cursor = connection.cursor()
            cursor.execute("select * from students where roll_no = ?",(roll,))
            found = cursor.fetchone()
            connection.close()
            
            if found is None:
                error="Student Not Found"
                
        except ValueError:
            error="Invalid Input"
            
        
    return render_template("search.html",student=found,error=error)

@app.route("/update", methods=["GET", "POST"])
def update():

    success=None
    error=None
    if request.method=="POST":
        try:
            roll = int(request.form["roll"])

            field = request.form["field"].lower()

            new_value = request.form["value"]

            if field == "marks":

                error = "Marks cannot be updated here. Use Manage Marks"

            elif field != "name":

                error = "Invalid Field"

            else:

                connection = get_connection()
                cursor = connection.cursor()
                cursor.execute(f"""
                    UPDATE students
                    SET {field} = ?
                    WHERE roll_no = ?
                """,(new_value,roll))
                connection.commit()
                
                if cursor.rowcount == 0:
                    error = "Student Not Found"
                else:
                    success = "Student Updated Successfully"

                connection.close()

        except ValueError:
            error="Invalid Input"
    
    return render_template("update.html",student=success,error=error)

@app.route("/delete", methods=["GET", "POST"])
def delete():

    success = None
    error = None

    if request.method == "POST":

        try:

            roll = int(request.form["roll"])

            connection = get_connection()

            try:
                cursor = connection.cursor()

                cursor.execute(
                    "DELETE FROM students WHERE roll_no = ?",
                    (roll,)
                )

                connection.commit()

                if cursor.rowcount == 0:
                    error = "Student Not Found"
                else:
                    success = "Student Deleted Successfully"

            except sqlite3.IntegrityError:
                # The student still has attendance or marks records
                error = (
                    "Cannot delete this student because attendance or "
                    "marks records exist. Delete those records first"
                )

            finally:
                connection.close()

        except ValueError:
            error = "Invalid Input"


    return render_template("delete.html",success=success,error=error)



@app.route("/subjects", methods=["GET", "POST"])
def subjects():

    success = None
    error = None

    connection = get_connection()

    try:
        cursor = connection.cursor()

        if request.method == "POST":

            subject_name = request.form.get("subject_name", "").strip()

            if not subject_name:
                error = "Subject name cannot be empty"

            else:
                # Same name (any capitalisation) already saved?
                cursor.execute("""
                    SELECT subject_id
                    FROM subjects
                    WHERE LOWER(subject_name) = LOWER(?)
                """, (subject_name,))

                if cursor.fetchone() is not None:
                    error = f'Subject "{subject_name}" already exists'

                else:
                    try:
                        cursor.execute("""
                            INSERT INTO subjects (subject_name)
                            VALUES (?)
                        """, (subject_name,))

                        connection.commit()

                        success = "Subject Added Successfully"

                    except sqlite3.Error:
                        error = "Could not add the subject. Please try again"

        cursor.execute("""
            SELECT *
            FROM subjects
            ORDER BY subject_id
        """)

        subjects_data = cursor.fetchall()

    finally:
        connection.close()

    return render_template(
        "subjects.html",
        subjects=subjects_data,
        success=success,
        error=error
    )


@app.route("/update_subject/<int:subject_id>", methods=["GET", "POST"])
def update_subject(subject_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Get current subject
        cursor.execute("""
            SELECT *
            FROM subjects
            WHERE subject_id = ?
        """, (subject_id,))

        subject = cursor.fetchone()

        if subject is None:
            return message_page(
                "Subject not found",
                url_for("subjects"),
                "Back to Subjects",
                404
            )

        # Update subject
        if request.method == "POST":

            subject_name = request.form.get("subject_name", "").strip()
            back_to_edit = url_for("update_subject", subject_id=subject_id)

            if not subject_name:
                return message_page(
                    "Subject name cannot be empty",
                    back_to_edit,
                    "Try Again"
                )

            # Another subject (not this one) already has this name?
            cursor.execute("""
                SELECT subject_id
                FROM subjects
                WHERE LOWER(subject_name) = LOWER(?)
                  AND subject_id != ?
            """, (subject_name, subject_id))

            if cursor.fetchone() is not None:
                return message_page(
                    f'Subject "{subject_name}" already exists',
                    back_to_edit,
                    "Try Again"
                )

            cursor.execute("""
                UPDATE subjects
                SET subject_name = ?
                WHERE subject_id = ?
            """, (subject_name, subject_id))

            connection.commit()

            return redirect(url_for("subjects"))

    finally:
        connection.close()

    return render_template(
        "update_subject.html",
        subject=subject
    )

@app.route("/delete_subject/<int:subject_id>", methods=["POST"])
def delete_subject(subject_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM subjects
            WHERE subject_id = ?
        """, (subject_id,))

        connection.commit()

    except sqlite3.IntegrityError:
        # Marks have been added for this subject
        return message_page(
            "Cannot delete this subject because marks have been added "
            "for it. Delete those marks first",
            url_for("subjects"),
            "Back to Subjects",
            409
        )

    finally:
        connection.close()

    return redirect(url_for("subjects"))


# =====================================================================
# ATTENDANCE MANAGEMENT
# =====================================================================

VALID_STATUS = ("Present", "Absent")

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]


def parse_date(text):
    """Return a date object if text is a real YYYY-MM-DD date, else None."""
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def render_attendance_page(success=None, error=None, form=None,
                           report=None, report_error=None, rform=None):
    """Load all attendance records and draw attendance.html."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                attendance.attendance_id,
                students.roll_no,
                students.name,
                attendance.date,
                attendance.status
            FROM attendance
            JOIN students
                ON attendance.roll_no = students.roll_no
            ORDER BY attendance.date DESC, students.roll_no
        """)

        records = cursor.fetchall()

    finally:
        connection.close()

    today = date.today()

    # Report form starts on the current month and year
    if rform is None:
        rform = {"month": today.month, "year": today.year}

    return render_template(
        "attendance.html",
        records=records,
        success=success,
        error=error,
        form=form or {},
        report=report,
        report_error=report_error,
        rform=rform,
        today=today.isoformat(),
        months=MONTH_NAMES
    )


# ---------------------------------------------------------------------
# Mark attendance + show all records
# ---------------------------------------------------------------------
@app.route("/attendance", methods=["GET", "POST"])
def attendance():

    if request.method == "GET":
        return render_attendance_page(
            success=request.args.get("success"),
            error=request.args.get("error")
        )

    # ----- POST: mark attendance -----
    form = request.form

    roll_text = form.get("roll_no", "").strip()
    date_text = form.get("date", "").strip()
    status = form.get("status", "").strip()

    if not roll_text or not date_text or not status:
        return render_attendance_page(
            error="Roll number, date and status are required",
            form=form
        )

    try:
        roll_no = int(roll_text)
    except ValueError:
        return render_attendance_page(
            error="Roll number must be a number",
            form=form
        )

    attendance_date = parse_date(date_text)

    if attendance_date is None:
        return render_attendance_page(
            error="Please select a valid date",
            form=form
        )

    if attendance_date > date.today():
        return render_attendance_page(
            error="Attendance cannot be marked for a future date",
            form=form
        )

    if status not in VALID_STATUS:
        return render_attendance_page(
            error="Status must be Present or Absent",
            form=form
        )

    # Always store the date in the same YYYY-MM-DD format
    date_value = attendance_date.isoformat()

    success = None
    error = None

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # 1. Does the student exist?
        cursor.execute(
            "SELECT name FROM students WHERE roll_no = ?",
            (roll_no,)
        )
        student = cursor.fetchone()

        if student is None:
            error = "Student not found. Please check the roll number"

        else:
            # 2. Is attendance already marked for this date?
            cursor.execute("""
                SELECT status
                FROM attendance
                WHERE roll_no = ? AND date = ?
            """, (roll_no, date_value))

            existing = cursor.fetchone()

            if existing is not None:
                error = (
                    f"Attendance for {student['name']} on {date_value} "
                    f"is already marked as {existing['status']}. "
                    f"Use Update in the records table to change it"
                )

            else:
                # 3. Save it
                cursor.execute("""
                    INSERT INTO attendance (roll_no, date, status)
                    VALUES (?, ?, ?)
                """, (roll_no, date_value, status))

                connection.commit()

                success = (
                    f"Marked {student['name']} (Roll {roll_no}) "
                    f"as {status} on {date_value}"
                )

    except sqlite3.IntegrityError:
        # Safety net: the UNIQUE (roll_no, date) rule stopped a duplicate
        error = "Attendance for this student and date already exists"

    finally:
        connection.close()

    if success:
        return redirect(url_for("attendance", success=success))

    return render_attendance_page(error=error, form=form)


# ---------------------------------------------------------------------
# Student name lookup (used by the page to show the name live)
# ---------------------------------------------------------------------
@app.route("/attendance/student/<int:roll_no>")
def student_lookup(roll_no):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT name FROM students WHERE roll_no = ?",
            (roll_no,)
        )

        student = cursor.fetchone()

    finally:
        connection.close()

    if student is None:
        return jsonify({"found": False})

    return jsonify({"found": True, "name": student["name"]})


# ---------------------------------------------------------------------
# Update attendance status
# ---------------------------------------------------------------------
@app.route("/attendance/update", methods=["POST"])
def update_attendance():

    try:
        attendance_id = int(request.form.get("attendance_id", ""))
    except ValueError:
        return redirect(url_for("attendance", error="Invalid attendance ID"))

    status = request.form.get("status", "").strip()

    if status not in VALID_STATUS:
        return redirect(
            url_for("attendance", error="Status must be Present or Absent")
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE attendance
            SET status = ?
            WHERE attendance_id = ?
        """, (status, attendance_id))

        connection.commit()

        updated = cursor.rowcount

    finally:
        connection.close()

    if updated == 0:
        return redirect(
            url_for("attendance", error="Attendance record not found")
        )

    return redirect(
        url_for("attendance", success="Attendance Updated Successfully")
    )


# ---------------------------------------------------------------------
# Delete attendance
# ---------------------------------------------------------------------
@app.route("/attendance/delete", methods=["POST"])
def delete_attendance():

    try:
        attendance_id = int(request.form.get("attendance_id", ""))
    except ValueError:
        return redirect(url_for("attendance", error="Invalid attendance ID"))

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM attendance
            WHERE attendance_id = ?
        """, (attendance_id,))

        connection.commit()

        deleted = cursor.rowcount

    finally:
        connection.close()

    if deleted == 0:
        return redirect(
            url_for("attendance", error="Attendance record not found")
        )

    return redirect(
        url_for("attendance", success="Attendance Deleted Successfully")
    )


# ---------------------------------------------------------------------
# Monthly attendance report
# ---------------------------------------------------------------------
@app.route("/attendance/report")
def attendance_report():

    roll_text = request.args.get("roll_no", "").strip()
    month_text = request.args.get("month", "").strip()
    year_text = request.args.get("year", "").strip()

    # Keep what the user typed so the form is not cleared
    rform = {"roll_no": roll_text, "month": month_text, "year": year_text}

    if not roll_text or not month_text or not year_text:
        return render_attendance_page(
            report_error="Roll number, month and year are required",
            rform=rform
        )

    try:
        roll_no = int(roll_text)
        month = int(month_text)
        year = int(year_text)
    except ValueError:
        return render_attendance_page(
            report_error="Roll number, month and year must be numbers",
            rform=rform
        )

    if month < 1 or month > 12:
        return render_attendance_page(
            report_error="Month must be between 1 and 12",
            rform=rform
        )

    if year < 1900 or year > 2100:
        return render_attendance_page(
            report_error="Please enter a valid year (1900 - 2100)",
            rform=rform
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT roll_no, name FROM students WHERE roll_no = ?",
            (roll_no,)
        )
        student = cursor.fetchone()

        if student is None:
            report = None
            report_error = "Student not found. Please check the roll number"

        else:
            # Dates are saved as YYYY-MM-DD, so "2026-03-%" means March 2026
            month_pattern = f"{year:04d}-{month:02d}-%"

            cursor.execute("""
                SELECT date, status
                FROM attendance
                WHERE roll_no = ? AND date LIKE ?
                ORDER BY date
            """, (roll_no, month_pattern))

            rows = cursor.fetchall()

            # Only days that were actually recorded are counted
            total_days = len(rows)
            present_days = 0
            absent_days = 0
            absent_dates = []
            daily = []

            for row in rows:
                parsed = parse_date(row["date"])
                day_name = parsed.strftime("%A") if parsed else "-"

                if row["status"] == "Present":
                    present_days += 1
                else:
                    absent_days += 1
                    absent_dates.append(row["date"])

                daily.append({
                    "date": row["date"],
                    "day": day_name,
                    "status": row["status"]
                })

            percentage = None

            if total_days > 0:
                percentage = round(present_days / total_days * 100, 2)

            report = {
                "roll_no": student["roll_no"],
                "name": student["name"],
                "month_name": MONTH_NAMES[month - 1],
                "year": year,
                "total": total_days,
                "present": present_days,
                "absent": absent_days,
                "percentage": percentage,
                "absent_dates": absent_dates,
                "daily": daily
            }

            report_error = None

    finally:
        connection.close()

    # Make month/year numbers so the form can re-select them
    rform["month"] = month
    rform["year"] = year

    return render_attendance_page(
        report=report,
        report_error=report_error,
        rform=rform
    )


if __name__ == "__main__":
    app.run(debug=True)
