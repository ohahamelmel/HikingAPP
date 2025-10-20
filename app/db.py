import os
import sqlite3
from typing import Optional
from flask import Flask, g


_db_path: Optional[str] = None


def init_db(app: Flask) -> None:
    global _db_path
    # Allow overriding path via env; default to project root 'hiking.db'
    _db_path = os.getenv("SQLITE_PATH", os.path.join(os.getcwd(), "hiking.db"))

    # Ensure directory exists
    db_dir = os.path.dirname(_db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    # Initialize schema and seed if needed
    with sqlite3.connect(_db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        cur = conn.cursor()
        # Create tables
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS hikes (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              slug TEXT NOT NULL UNIQUE,
              name TEXT NOT NULL,
              location TEXT NOT NULL,
              difficulty TEXT NOT NULL,
              duration_hours_min INTEGER NOT NULL,
              duration_hours_max INTEGER NOT NULL,
              price INTEGER NOT NULL,
              description TEXT NOT NULL,
              image_url TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bookings (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              hike_id INTEGER NOT NULL,
              customer_name TEXT NOT NULL,
              customer_email TEXT NOT NULL,
              date TEXT NOT NULL,
              guests INTEGER NOT NULL,
              total_price INTEGER NOT NULL,
              created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              FOREIGN KEY (hike_id) REFERENCES hikes(id) ON DELETE CASCADE
            );
            """
        )

        # Seed hikes if empty
        cur.execute("SELECT COUNT(1) FROM hikes;")
        (count,) = cur.fetchone()
        if count == 0:
            cur.executescript(
                """
                INSERT INTO hikes (slug, name, location, difficulty, duration_hours_min, duration_hours_max, price, description, image_url) VALUES
                ('op','Osmeña Peak','Dalaguete','Easy to Moderate',1,3,450,'The highest point in Cebu, offering a stunning 360-degree view of jagged hills and the coastline. Great for sunrise hikes.','/static/images/osmena_peak.jpg'),
                ('sp','Sirao Peak (Mt. Kan-Irag)','Busay, Cebu City','Moderate',3,5,550,'A famous beginner trail known for panoramic views of Metro Cebu and the nearby Sirao Flower Garden.','/static/images/sirao_peak.jpg'),
                ('mm','Mt. Mago','Carmen/Danao','Easy',2,4,600,'A tri-boundary mountain known for its gentle rolling hills and frequent sea of clouds. A perfect, relaxing hike.','/static/images/mt_mago.jpg'),
                ('cp','Casino Peak','Dalaguete','Easy',1,1,400,'A short, steep scramble offering views of the unique "Chocolate Hills"-like formations in Southern Cebu.','/static/images/casino_peak.jpg'),
                ('mn','Mt. Naupa','City of Naga','Easy',1,2,350,'The highest peak in Naga City, popular for easy day-hikes, camping, and excellent sunset watching.','/static/images/mt_naupa.jpg'),
                ('mnl','Mt. Manunggal','Balamban','Challenging',5,7,750,'Historically significant as the crash site of President Ramon Magsaysay''s plane. Features rugged, steep terrain and dense forest trails.','/static/images/mt_manunggal.jpg'),
                ('my','Mt. Babag/RCPI Towers Traverse (Cebu City)','A classic Cebu City training climb, this trek features consistently steep ascents from the jump-off (often via Napo/Guadalupe) to the ridge where the towers stand, rewarding hikers with sweeping Metro Cebu views. make it shorter','/static/images/mt.Babag.jpg'),
                ('kp','Kandungaw Peak','Dalaguete/Badian','Moderate',2,3,500,'An epic ridge hike featuring multiple thrilling viewpoints and breathtaking vistas of the Dalaguete mountain range.','/static/images/kandungaw_peak.jpg'),
                ('ml','Mt. Lanaya','Alegria','Challenging',4,6,650,'A coastal peak in Alegria known for its challenging, rocky ascent and spectacular views of the Tañon Strait. Ideal for experienced hikers.','/static/images/mt_lanaya.jpg');
                """
            )
        conn.commit()

    @app.teardown_appcontext
    def close_db(_: Optional[BaseException]) -> None:
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()


def get_connection():
    if _db_path is None:
        raise RuntimeError("Database not initialized. Call init_db(app) first.")
    conn = sqlite3.connect(_db_path)
    conn.row_factory = sqlite3.Row
    return conn


