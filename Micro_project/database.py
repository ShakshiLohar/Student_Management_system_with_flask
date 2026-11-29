import os
import sqlite3

from flask import g, has_app_context

# student.db always lives in the same folder as this file,
# no matter which folder you start the app from
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "student.db")


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    # Remember this connection so Flask can close it at the end of the
    # request, even if a route crashed before it could call close()
    if has_app_context():
        g.setdefault("open_connections", []).append(connection)

    return connection


def create_table():
    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            roll_no INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_name TEXT NOT NULL
        )
    """)

    cursor.execute("""
        INSERT OR IGNORE INTO subjects (subject_id, subject_name)
        VALUES
            (1, 'DBMS'),
            (2, 'Data Structures'),
            (3, 'Operating System'),
            (4, 'Computer Networking'),
            (5, 'Python')
    """)
    

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS marks (
    mark_id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_no INTEGER NOT NULL,
    subject_id INTEGER NOT NULL,
    marks INTEGER NOT NULL,

    FOREIGN KEY (roll_no) REFERENCES students(roll_no),
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),

    UNIQUE (roll_no, subject_id)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no INTEGER NOT NULL,
        date TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
        FOREIGN KEY (roll_no) REFERENCES students(roll_no),
        UNIQUE (roll_no, date)
    )
    """)

    connection.commit()
    connection.close()


create_table()