
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash

from database import db

app = Flask(__name__)
app.secret_key = 'nittanyride_secret_key'


def verify_password(userid, input_password, conn):
    cur = conn.cursor()

    user = cur.execute('''
        SELECT *
        FROM User
        WHERE UserID = ?
    ''', [userid]).fetchone()

    if user:
        return check_password_hash(user['Password'], input_password)
    else:
        return False


# Checks if a user is in a given table
def is_user_in_table(userid, table, conn):
    allowed_tables = ['Driver', 'Rider', 'SupportStaff']

    if table not in allowed_tables:
        raise ValueError('Invalid table name')

    cur = conn.cursor()

    result = cur.execute('''
        SELECT *
        FROM "{}"
        WHERE UserID = ?
    '''.format(table), [userid]).fetchone()

    return result is not None


# Login screen
@app.route('/', methods=['GET', 'POST'])
def home():
    error = None

    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = db.get_db_connection()
        cur = conn.cursor()

        user = cur.execute('''
            SELECT *
            FROM User
            WHERE UserID = ?
        ''', [email]).fetchone()

        if user and verify_password(email, password, conn):

            if user['AccountStatus'] != 'active':
                error = "Account deactivated"

            else:
                print("accepted login")

                # Remember the logged-in user
                session['userid'] = email

                if is_user_in_table(email, 'Driver', conn):
                    conn.close()
                    return redirect(url_for('driver_dashboard'))

                if is_user_in_table(email, 'Rider', conn):
                    conn.close()
                    return redirect(url_for('rider_dashboard'))

                if is_user_in_table(email, 'SupportStaff', conn):
                    conn.close()
                    return redirect(url_for('support_dashboard'))

                error = "User role not found."

        else:
            error = "Email or password is incorrect."
            print('login failed')

        conn.close()

    return render_template('login.html', error=error)


# Rider dashboard
@app.route('/rider')
def rider_dashboard():
    return render_template('rider_dashboard.html')


# Driver dashboard
@app.route('/driver')
def driver_dashboard():
    return render_template('driver_dashboard.html')


# Support staff dashboard
@app.route('/support')
def support_dashboard():
    return render_template('support_dashboard.html')


# Ride Search
@app.route('/ride-search')
def ride_search():

    conn = db.get_db_connection()
    cur = conn.cursor()

    keyword = request.args.get('keyword', '').strip()
    min_fare = request.args.get('min_fare', '').strip()
    max_fare = request.args.get('max_fare', '').strip()

    query = '''
        SELECT
            RideOffering.OfferingID,
            RideOffering.FareRate,
            RideOffering.OfferingDetails,
            RideOffering.AvailabilityStatus,
            Vehicle.Make,
            Vehicle.Model,
            Vehicle.Year,
            Vehicle.VehicleCapacity,
            User.FullName AS DriverName,
            RideTypeCategory.CategoryName

        FROM RideOffering

        JOIN Vehicle
            ON RideOffering.VehicleID = Vehicle.VehicleID

        JOIN Driver
            ON Vehicle.DriverID = Driver.UserID

        JOIN User
            ON Driver.UserID = User.UserID

        JOIN RideTypeCategory
            ON RideOffering.CategoryID = RideTypeCategory.CategoryID

        WHERE RideOffering.AvailabilityStatus = 'available'
    '''

    values = []

    # Search using a keyword
    if keyword:
        query += '''
            AND (
                Vehicle.Make LIKE ?
                OR Vehicle.Model LIKE ?
                OR RideOffering.OfferingDetails LIKE ?
                OR RideTypeCategory.CategoryName LIKE ?
                OR User.FullName LIKE ?
            )
        '''

        search_value = '%' + keyword + '%'

        values.extend([
            search_value,
            search_value,
            search_value,
            search_value,
            search_value
        ])

    # Search using minimum fare
    if min_fare:
        query += ' AND RideOffering.FareRate >= ?'
        values.append(min_fare)

    # Search using maximum fare
    if max_fare:
        query += ' AND RideOffering.FareRate <= ?'
        values.append(max_fare)

    # Display lowest fares first
    query += ' ORDER BY RideOffering.FareRate ASC'

    rides = cur.execute(query, values).fetchall()

    conn.close()

    return render_template(
        'ride_search.html',
        rides=rides,
        keyword=keyword,
        min_fare=min_fare,
        max_fare=max_fare
    )


# User Profile Update
@app.route('/profile', methods=['GET', 'POST'])
def update_profile():

    # Check whether a user is logged in
    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()
    cur = conn.cursor()

    message = None
    error = None

    if request.method == 'POST':

        # Get updated profile information
        fullname = request.form['fullname']
        phone = request.form['phone']
        street = request.form['street']
        zipcode = request.form['zipcode']
        new_password = request.form.get('new_password', '').strip()

        # Update profile information
        cur.execute('''
            UPDATE User
            SET FullName = ?,
                PhoneNum = ?,
                Street = ?,
                ZipCode = ?
            WHERE UserID = ?
        ''', [fullname, phone, street, zipcode, userid])

        # Update password only if a new password was entered
        if new_password:
            hashed_password = generate_password_hash(new_password)

            cur.execute('''
                UPDATE User
                SET Password = ?
                WHERE UserID = ?
            ''', [hashed_password, userid])

        conn.commit()
        message = "Profile updated successfully."

    # Get the user's current profile information
    user = cur.execute('''
        SELECT UserID, FullName, PhoneNum, Street, ZipCode
        FROM User
        WHERE UserID = ?
    ''', [userid]).fetchone()

    conn.close()

    return render_template(
        'profile.html',
        user=user,
        message=message,
        error=error
    )

# Ride Request
@app.route('/ride-request/<int:offering_id>', methods=['GET', 'POST'])
def ride_request(offering_id):

    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()
    cur = conn.cursor()

    message = None
    error = None

    # Get ride and driver information
    ride = cur.execute('''
        SELECT RideOffering.OfferingID,
               RideOffering.FareRate,
               RideOffering.AvailableSeats,
               RideOffering.AvailabilityStatus,
               Vehicle.Make,
               Vehicle.Model,
               Driver.UserID AS DriverID
        FROM RideOffering
        JOIN Vehicle
            ON RideOffering.VehicleID = Vehicle.VehicleID
        JOIN Driver
            ON Vehicle.DriverID = Driver.UserID
        WHERE RideOffering.OfferingID = ?
    ''', [offering_id]).fetchone()

    if ride is None:
        conn.close()
        return "Ride not found."

    if request.method == 'POST':

        seats = int(request.form['seats'])
        pickup = request.form['pickup']
        dropoff = request.form['dropoff']
        pickup_zip = request.form['pickup_zip']
        dropoff_zip = request.form['dropoff_zip']

        if seats <= 0:
            error = "Please select at least one seat."

        elif ride['AvailabilityStatus'] != 'available':
            error = "This ride is not available."

        elif seats > ride['AvailableSeats']:
            error = "Not enough seats available."

        else:
            total_fare = seats * ride['FareRate']

            # Add the ride request
            cur.execute('''
                INSERT INTO RideRequest
                (RiderID, OfferingID, RequestDateTime,
                 PickupLocation, DropoffLocation,
                 PickupZipCode, DropoffZipCode,
                 FareAmount, RequestStatus, SeatCount)
                VALUES (?, ?, datetime('now'), ?, ?, ?, ?, ?, 'pending', ?)
            ''', [userid, offering_id, pickup, dropoff,
                  pickup_zip, dropoff_zip, total_fare, seats])

            # Reduce available seats
            remaining_seats = ride['AvailableSeats'] - seats

            if remaining_seats == 0:
                cur.execute('''
                    UPDATE RideOffering
                    SET AvailableSeats = ?,
                        AvailabilityStatus = 'fully_booked',
                        AvailabilityStatusCode = 2
                    WHERE OfferingID = ?
                ''', [remaining_seats, offering_id])
            else:
                cur.execute('''
                    UPDATE RideOffering
                    SET AvailableSeats = ?
                    WHERE OfferingID = ?
                ''', [remaining_seats, offering_id])

            # Add the fare to the driver's account balance
            cur.execute('''
                UPDATE Driver
                SET AccountBalance = AccountBalance + ?
                WHERE UserID = ?
            ''', [total_fare, ride['DriverID']])

            conn.commit()
            message = "Ride request submitted successfully."

    conn.close()

    return render_template(
        'ride_request.html',
        ride=ride,
        message=message,
        error=error
    )


# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


# Run app
if __name__ == '__main__':
    app.run(debug=True, port=5001)

