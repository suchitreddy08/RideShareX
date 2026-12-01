from datetime import datetime
import os
import mysql.connector

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "temporary-development-key")
bcrypt = Bcrypt(app)


# Connect Flask to MySQL
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "ridesharex_db"),
        port=int(os.getenv("MYSQL_PORT", "3306"))
    )


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# User registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "PASSENGER")

        if not name or not email or not password:
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("register"))

        if role not in ["PASSENGER", "DRIVER"]:
            flash("Invalid account type.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        password_hash = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            sql = """
                INSERT INTO users
                (name, email, phone, password_hash, role)
                VALUES (%s, %s, %s, %s, %s)
            """

            values = (name, email, phone, password_hash, role)

            cursor.execute(sql, values)
            connection.commit()

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:
            flash("This email address is already registered.", "error")

        except mysql.connector.Error as error:
            app.logger.error("Registration database error: %s", error)
            flash("Database error. Please try again.", "error")

        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    return render_template("register.html")


# User login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT user_id, name, email, password_hash, role
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and bcrypt.check_password_hash(
                user["password_hash"], password
            ):
                session["user_id"] = user["user_id"]
                session["name"] = user["name"]
                session["role"] = user["role"]

                return redirect(url_for("dashboard"))

            flash("Incorrect email or password.", "error")

        except mysql.connector.Error as error:
            app.logger.error("Login database error: %s", error)
            flash("Database error. Please try again.", "error")

        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    return render_template("login.html")



# Protected dashboard
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    driver_rides = []

    if session.get("role") == "DRIVER":

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT
                    r.ride_id,
                    r.pickup,
                    r.destination,
                    r.departure_time,
                    r.base_fare,
                    r.status,
                    v.vehicle_model,
                    v.seating_capacity,
                    COALESCE(b.booked_seats, 0) AS booked_seats

                FROM rides r

                JOIN driver_profiles dp
                    ON r.driver_id = dp.driver_id

                JOIN vehicles v
                    ON r.vehicle_id = v.vehicle_id

                LEFT JOIN (
                    SELECT
                        ride_id,
                        SUM(seats_booked) AS booked_seats
                    FROM bookings
                    WHERE status IN ('PENDING', 'CONFIRMED')
                    GROUP BY ride_id
                ) b ON r.ride_id = b.ride_id

                WHERE dp.user_id = %s
                ORDER BY r.departure_time ASC
            """, (session["user_id"],))

            driver_rides = cursor.fetchall()

        except mysql.connector.Error as error:
            app.logger.error("Driver dashboard error: %s", error)
            flash("Unable to load driver rides.", "error")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template(
        "dashboard.html",
        name=session["name"],
        role=session["role"],
        driver_rides=driver_rides,
        total_rides=len(driver_rides),
        available_rides=sum(
            1 for ride in driver_rides
            if ride["status"] == "AVAILABLE"
        )
    )


# Search available rides
@app.route("/search-rides", methods=["GET", "POST"])
def search_rides():

    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    if session.get("role") != "PASSENGER":
        flash("Only passengers can search for rides.", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        pickup = request.form.get("pickup", "").strip()
        destination = request.form.get("destination", "").strip()
        ride_date = request.form.get("ride_date", "").strip()

        try:
            seats = int(request.form.get("seats", "1"))
        except ValueError:
            flash("Please select a valid number of seats.", "error")
            return redirect(url_for("dashboard"))

        if not pickup or not destination or not ride_date:
            flash("Please enter all journey details.", "error")
            return redirect(url_for("dashboard"))

        if pickup.lower() == destination.lower():
            flash("Pickup and destination cannot be the same.", "error")
            return redirect(url_for("dashboard"))

        if seats < 1 or seats > 3:
            flash("Please select between 1 and 3 seats.", "error")
            return redirect(url_for("dashboard"))

        try:
            datetime.strptime(ride_date, "%Y-%m-%d")
        except ValueError:
            flash("Please select a valid travel date.", "error")
            return redirect(url_for("dashboard"))

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            sql = """
                SELECT
                    r.ride_id,
                    r.pickup,
                    r.destination,
                    r.departure_time,
                    r.base_fare,
                    v.vehicle_model,
                    v.vehicle_type,
                    v.seating_capacity,
                    u.name AS driver_name,
                    (
                        v.seating_capacity -
                        COALESCE(b.seats_taken, 0)
                    ) AS available_seats

                FROM rides r

                JOIN vehicles v
                    ON r.vehicle_id = v.vehicle_id

                JOIN driver_profiles dp
                    ON r.driver_id = dp.driver_id

                JOIN users u
                    ON dp.user_id = u.user_id

                LEFT JOIN (
                    SELECT
                        ride_id,
                        SUM(seats_booked) AS seats_taken
                    FROM bookings
                    WHERE status IN ('PENDING', 'CONFIRMED')
                    GROUP BY ride_id
                ) b
                    ON r.ride_id = b.ride_id

                WHERE r.status = 'AVAILABLE'
                  AND LOWER(r.pickup) LIKE LOWER(%s)
                  AND LOWER(r.destination) LIKE LOWER(%s)
                  AND r.departure_time >= %s
                  AND r.departure_time < DATE_ADD(%s, INTERVAL 1 DAY)
                  AND (
                      v.seating_capacity -
                      COALESCE(b.seats_taken, 0)
                  ) >= %s

                ORDER BY r.departure_time ASC
            """

            cursor.execute(
                sql,
                (
                    "%" + pickup + "%",
                    "%" + destination + "%",
                    ride_date,
                    ride_date,
                    seats
                )
            )

            rides = cursor.fetchall()

            return render_template(
                "search_results.html",
                rides=rides,
                pickup=pickup,
                destination=destination,
                ride_date=ride_date,
                seats=seats
            )

        except mysql.connector.Error as error:
            app.logger.error("Ride search database error: %s", error)
            flash("Unable to search rides. Please try again.", "error")
            return redirect(url_for("dashboard"))

        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    return redirect(url_for("dashboard"))
# My Bookings
@app.route("/my-bookings")
def my_bookings():
    print("MY BOOKINGS ROUTE OPENED")
    print("USER ID:", session.get("user_id"))
    print("USER ROLE:", session.get("role"))

    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    if session.get("role") != "PASSENGER":
        flash("Only passengers can view bookings.", "error")
        return redirect(url_for("dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                b.booking_id,
                b.ride_id,
                b.pickup,
                b.destination,
                b.seats_booked,
                b.final_fare,
                b.status,
                b.booking_time,
                r.departure_time,
                v.vehicle_model
            FROM bookings b
            JOIN rides r ON b.ride_id = r.ride_id
            JOIN vehicles v ON r.vehicle_id = v.vehicle_id
            WHERE b.user_id = %s
            ORDER BY b.booking_time DESC
        """, (session["user_id"],))

        bookings = cursor.fetchall()
        print("BOOKINGS FOUND:", len(bookings)) 

        return render_template(
            "my_bookings.html",
            bookings=bookings
        )

    except mysql.connector.Error as error:
        print("DATABASE ERROR:", error)
        app.logger.error("My Bookings database error: %s", error)
        flash("Unable to load your bookings.", "error")
        return redirect(url_for("dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
# Cancel Booking
@app.route("/cancel-booking/<int:booking_id>", methods=["POST"])
def cancel_booking(booking_id):

    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    if session.get("role") != "PASSENGER":
        flash("Only passengers can cancel bookings.", "error")
        return redirect(url_for("dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        connection.start_transaction()

        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT booking_id, ride_id, seats_booked, status
            FROM bookings
            WHERE booking_id = %s AND user_id = %s
            FOR UPDATE
        """, (booking_id, session["user_id"]))

        booking = cursor.fetchone()

        if not booking:
            connection.rollback()
            flash("Booking not found.", "error")
            return redirect(url_for("my_bookings"))

        if booking["status"] not in ("PENDING", "CONFIRMED"):
            connection.rollback()
            flash("This booking cannot be cancelled.", "error")
            return redirect(url_for("my_bookings"))

        cursor.execute("""
            UPDATE bookings
            SET status = 'CANCELLED'
            WHERE booking_id = %s
        """, (booking_id,))

        cursor.execute("""
            UPDATE rides
            SET status = 'AVAILABLE'
            WHERE ride_id = %s AND status = 'FULL'
        """, (booking["ride_id"],))

        connection.commit()

        flash("Your booking has been cancelled successfully.", "success")
        return redirect(url_for("my_bookings"))

    except mysql.connector.Error as error:
        if connection:
            connection.rollback()

        app.logger.error("Cancellation database error: %s", error)
        flash("Unable to cancel booking. Please try again.", "error")
        return redirect(url_for("my_bookings"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
# Book a ride
@app.route("/book-ride/<int:ride_id>", methods=["POST"])
def book_ride(ride_id):

    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    if session.get("role") != "PASSENGER":
        flash("Only passengers can book rides.", "error")
        return redirect(url_for("dashboard"))

    try:
        seats = int(request.form.get("seats", "1"))
    except ValueError:
        flash("Invalid seat selection.", "error")
        return redirect(url_for("dashboard"))

    if seats < 1 or seats > 3:
        flash("Please select between 1 and 3 seats.", "error")
        return redirect(url_for("dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        connection.start_transaction()

        cursor = connection.cursor(dictionary=True)

        # Lock the ride while checking available seats
        cursor.execute("""
            SELECT r.ride_id, r.pickup, r.destination,
                   r.base_fare, r.status,
                   v.seating_capacity,
                   COALESCE(
                       SUM(
                           CASE
                               WHEN b.status IN ('PENDING', 'CONFIRMED')
                               THEN b.seats_booked
                               ELSE 0
                           END
                       ), 0
                   ) AS seats_taken
            FROM rides r
            JOIN vehicles v ON r.vehicle_id = v.vehicle_id
            LEFT JOIN bookings b ON r.ride_id = b.ride_id
            WHERE r.ride_id = %s
            GROUP BY r.ride_id
            FOR UPDATE
        """, (ride_id,))

        ride = cursor.fetchone()

        if not ride or ride["status"] != "AVAILABLE":
            connection.rollback()
            flash("This ride is no longer available.", "error")
            return redirect(url_for("dashboard"))

        available_seats = (
            ride["seating_capacity"] - ride["seats_taken"]
        )

        if seats > available_seats:
            connection.rollback()
            flash(
                f"Only {available_seats} seat(s) are available.",
                "error"
            )
            return redirect(url_for("dashboard"))

        final_fare = float(ride["base_fare"]) * seats

        cursor.execute("""
            INSERT INTO bookings
            (ride_id, user_id, pickup, destination,
             seats_booked, final_fare, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'PENDING')
        """, (
            ride_id,
            session["user_id"],
            ride["pickup"],
            ride["destination"],
            seats,
            final_fare
        ))

        # Update ride status if all seats are occupied
        if seats == available_seats:
            cursor.execute("""
                UPDATE rides
                SET status = 'FULL'
                WHERE ride_id = %s
            """, (ride_id,))

        connection.commit()

        flash("Your ride booking was successful!", "success")
        return redirect(url_for("dashboard"))

    except mysql.connector.Error as error:
        if connection:
            connection.rollback()

        app.logger.error("Booking database error: %s", error)
        flash("Unable to book this ride. Please try again.", "error")
        return redirect(url_for("dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

# Publish a New Ride
@app.route("/publish-ride", methods=["GET", "POST"])
def publish_ride():

    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    if session.get("role") != "DRIVER":
        flash("Only drivers can publish rides.", "error")
        return redirect(url_for("dashboard"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Check whether the driver is approved
        cursor.execute("""
            SELECT driver_id
            FROM driver_profiles
            WHERE user_id = %s
              AND verification_status = 'APPROVED'
        """, (session["user_id"],))

        driver = cursor.fetchone()

        if not driver:
            flash("Your driver profile must be approved before publishing rides.", "error")
            return redirect(url_for("dashboard"))

        driver_id = driver["driver_id"]

        # Fetch only this driver's registered vehicles
        cursor.execute("""
            SELECT vehicle_id, vehicle_model, vehicle_number,
                   seating_capacity
            FROM vehicles
            WHERE driver_id = %s
        """, (driver_id,))

        vehicles = cursor.fetchall()

        if request.method == "GET":
            return render_template(
                "publish_ride.html",
                vehicles=vehicles
            )

        # Read form details
        pickup = request.form.get("pickup", "").strip()
        destination = request.form.get("destination", "").strip()
        departure_time = request.form.get("departure_time", "").strip()
        vehicle_id = request.form.get("vehicle_id", "").strip()
        fare = request.form.get("base_fare", "").strip()

        if not all([pickup, destination, departure_time, vehicle_id, fare]):
            flash("Please fill in all the fields.", "error")
            return redirect(url_for("publish_ride"))

        if pickup.lower() == destination.lower():
            flash("Pickup and destination cannot be the same.", "error")
            return redirect(url_for("publish_ride"))

        # Validate departure date and time
        try:
            departure = datetime.strptime(
                departure_time, "%Y-%m-%dT%H:%M"
            )
        except ValueError:
            flash("Please enter a valid departure date and time.", "error")
            return redirect(url_for("publish_ride"))

        if departure <= datetime.now():
            flash("Departure time must be in the future.", "error")
            return redirect(url_for("publish_ride"))

        # Validate fare
        try:
            fare = float(fare)
            if fare <= 0:
                raise ValueError
        except ValueError:
            flash("Please enter a valid fare greater than zero.", "error")
            return redirect(url_for("publish_ride"))

        # Validate vehicle belongs to this driver
        try:
            vehicle_id = int(vehicle_id)
        except ValueError:
            flash("Please select a valid vehicle.", "error")
            return redirect(url_for("publish_ride"))

        cursor.execute("""
            SELECT vehicle_id
            FROM vehicles
            WHERE vehicle_id = %s
              AND driver_id = %s
        """, (vehicle_id, driver_id))

        vehicle = cursor.fetchone()

        if not vehicle:
            flash("Invalid vehicle selection.", "error")
            return redirect(url_for("publish_ride"))

        # Insert the new ride
        cursor.execute("""
            INSERT INTO rides
            (driver_id, vehicle_id, pickup, destination,
             departure_time, base_fare, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'AVAILABLE')
        """, (
            driver_id,
            vehicle_id,
            pickup,
            destination,
            departure,
            fare
        ))

        connection.commit()

        flash("Your ride has been published successfully!", "success")
        return redirect(url_for("dashboard"))

    except mysql.connector.Error as error:
        if connection:
            connection.rollback()

        app.logger.error("Publish ride database error: %s", error)
        flash("Unable to publish your ride. Please try again.", "error")
        return redirect(url_for("dashboard"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

# Logout
@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
