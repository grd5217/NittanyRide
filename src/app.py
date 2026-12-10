from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import db 
from datetime import date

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
    #initialize error val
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

            if user['AccountStatus'] == 'deactivated':
                error = "Account deactivated.  If you are a new user, please wait for staff to approve you."
            elif user['AccountStatus'] == 'suspended':
                error = 'Unable to login.  Account suspended by Staff team.'
            else:
                print("accepted login")

                # Remember the logged-in user
                session['userid'] = email

                is_driver = is_user_in_table(email, 'Driver', conn)
                is_rider = is_user_in_table(email, 'Rider', conn)

                if is_driver and is_rider:
                    conn.close()
                    return redirect(url_for('choose_dashboard'))

                if is_driver:
                    conn.close()
                    return redirect(url_for('driver_dashboard'))

                if is_rider:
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

#choose dashboard screen for users who are driver and rider
@app.route('/choose-dashboard')
def choose_dashboard():
    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()

    is_driver = is_user_in_table(userid, 'Driver', conn)
    is_rider = is_user_in_table(userid, 'Rider', conn)

    conn.close()

    if not (is_driver and is_rider):
        return redirect(url_for('home'))

    return render_template('double_role_dashboard.html')

#signup screen
@app.route('/signup', methods= ['GET', 'POST'])
def signup_screen():
    error_list = []
    error = ""
    if request.method == 'POST':  #send data to server
        #strip inputs
        email = request.form['email'].strip()   #html already requires email format
        password = request.form['password'].strip()     #not putting restrictions on passwords
        fullName = request.form['fullName'].strip().split()  #remove extra spaces on ends, return list of first and last name
        phoneNum = request.form['phoneNum'].strip()
        for i in ['-', '(', ')']:
            phoneNum = phoneNum.replace(i, '')

        street = request.form['street'].strip()
        zipCode = request.form['zipCode'].strip()
        role = request.form.get('role')
        dln = request.form.get('dln', '').strip()
        employeeID = request.form.get('employeeID', '').strip()
        staffRole = request.form.get('staffRole')

        # validate inputs 
        # No password or street constraints.  
        # check email formatting
        if not (
            email.count("@") == 1
            and "." in email.split("@")[1]
            and len(email.split("@")[0]) > 0
            and len(email.split("@")[1]) > 0
            and " " not in email
        ):
          error_list.append('Email')  

        if fullName:
            for i in fullName:  # name cannot contain numbers
                if not i.isalpha():
                    error_list.append('Full Name')
                    break
        else: 
            error_list.append('Full Name')

        # phone number cannot contain letters, must be 10 digits
        if not phoneNum.isdigit() or len(phoneNum) != 10: 
            error_list.append('Phone Number')

        #zipcode cannot contain letters, must be 5 digits 
        if not zipCode.isdigit() or len(zipCode) != 5:
            error_list.append('Zip Code')

        #format error
        if len(error_list) > 0:
            error = 'Invalid input for: ' + ', '.join(error_list)   

        if role not in ['Rider', 'Driver', 'Staff']:
            error_list.append('Role')

        if role == 'Driver' and not dln:
            error_list.append('Driver License Number')

        if role == 'Staff':
            if not employeeID or staffRole not in ['Administrator', 'SupportStaff']:
                error_list.append('Staff Information')

        if error == '':
            #create db connection
            conn = db.get_db_connection()
            cur = conn.cursor()

            #check if new userID is already in system
            user_search = cur.execute('''
                select * 
                from User
                where UserID = ?
            ''', [email]).fetchone()

            #if user_search is true, user already exists, display error
            if user_search:
                error = "Account already exists for " + email

            #check if entered zipcode is in service area
            zip_search = cur.execute('''
            select ZipCode 
            from ZipCode
            where ZipCode = ?
            ''', [zipCode]).fetchone()

            #if zipcode not in service area, display error
            if not zip_search:
                error = "NittanyRide not servicing " + zipCode + "."

            #close db connection.  no commit needed, nothing changed, only searched
            conn.close()

        #add user to db as DEACTIVATED user
        if error == '':
            #create db connection
            conn = db.get_db_connection()
            cur = conn.cursor()

            #hash password
            hashed_pass = generate_password_hash(password)

            #fix verified values
            reg_date = date.today()
            temp = " ".join(fullName)
            fullName = temp

            #insert into db 
            cur.execute('''
                insert into User (UserID, Password, FullName, PhoneNum, Street, ZipCode, RegistrationDate, AccountStatus)
                values (?, ?, ?, ?, ?, ?, ?, ?)
            ''', [email, hashed_pass, fullName, phoneNum, street, zipCode, reg_date, 'deactivated'])


            if role == 'Rider':
                cur.execute('''
                    insert into Rider (UserID, RiderSince)
                    values (?, ?)
                ''', [email, reg_date])
            elif role == 'Driver':
                cur.execute('''
                    insert into Driver (UserID, DLN, DriverStatus, ApprovalDate, AccountBalance)
                    values (?,?,?,?,?)
                ''', [email, dln, 'inactive', '', 0.0])
            elif role == 'Staff':
                cur.execute('''
                    insert into SupportStaff (UserID, EmployeeID, StaffRole)
                    values (?,?,?)
                ''', [email, employeeID, role])


            conn.commit()
            conn.close()
            return redirect(url_for('home'))
    
    return render_template('signup.html', error=error)

# staff signup review dash
@app.route('/signup-review', methods= ['POST', 'GET'])
def signup_review():
    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()
    cur = conn.cursor()

    #check if user is staff
    staff = cur.execute('''
        select UserID, StaffRole from SupportStaff where UserID = ?
    ''', [userid]).fetchone()

    if not staff:
        conn.close()
        return redirect(url_for('home'))

    #handle approval or rejection
    if request.method == 'POST':
        applicant = request.form.get('userID')
        action = request.form.get('action')

        if action in ['approve', 'reject']:
            #check that applicant is still pending
            pending = cur.execute('''
                select UserID from User where UserID = ? and AccountStatus = 'deactivated'
            ''', [applicant]).fetchone()
            if pending:
                #determine role
                applicant_role = cur.execute('''
                    select 
                        case
                            when exists (
                                select 1 from Driver where UserID = ?
                            ) then 'Driver'

                            when exists (
                                select 1 from Rider where UserID = ?
                            ) then 'Rider'
                            
                            when exists (
                                select 1 from SupportStaff where UserID = ?
                            ) then 'Staff'

                            else 'Unknown'
                        end as Role
                ''', [applicant, applicant, applicant]).fetchone()

                role = applicant_role['Role']

                if role == 'Unknown':
                    conn.close()
                    return redirect(url_for('signup_review'))

                #only administrators can approve staff applications
                if (role == 'Staff' and staff['StaffRole'] != 'Administrator'):
                    conn.close()
                    return redirect(url_for('signup_review'))

                #approve application
                if action == 'approve':
                    cur.execute('''
                        update User set AccountStatus = 'active' where UserID = ?
                    ''', [applicant])

                    if role == 'Driver':
                        cur.execute('''
                            update Driver set DriverStatus = 'active', 
                            approvalDate = ?
                            where UserID = ?
                        ''', [date.today(), applicant])
                else:   #reject application
                    cur.execute('''
                        update User
                        set AccountStatus = 'suspended'
                        where UserID = ?
                    ''', [applicant])

                    if role == 'Driver':
                        cur.execute('''
                            update Driver 
                            set DriverStatus = 'suspended'
                            where UserID = ?
                        ''', [applicant])
        conn.commit()
        conn.close()
        return redirect(url_for('signup_review'))

    #retrieve pending signups
    pending_signups = cur.execute('''
        select 
            User.UserID, User.FullName, User.PhoneNum, User.Street, User.ZipCode, User.RegistrationDate,

            case
                when Driver.UserID is not null then 'Driver'
                when Rider.UserID is not null then 'Rider'
                when SupportStaff.UserID is not null then 'Staff'
                else 'Unknown'
            end as Role, 

            Driver.DLN, 
            SupportStaff.EmployeeID, 
            SupportStaff.StaffRole

        from User

        left join Rider
            on User.UserID = Rider.UserID
        left join Driver 
            on User.UserID = Driver.UserID
        left join SupportStaff
            on User.UserID = SupportStaff.UserID
        
        where User.AccountStatus = 'deactivated'

        order by User.RegistrationDate asc
    ''').fetchall()

    
    conn.close()
    return render_template('signup_review.html', pending_signups=pending_signups)

                


# Rider dashboard
@app.route('/rider')
def rider_dashboard():
    return render_template('rider_dashboard.html')


# View ride requests submitted by the rider
@app.route('/rider/requests')
def rider_requests():

    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()

    requests = conn.execute("""
        SELECT
            rr.RequestID,
            rr.OfferingID,
            rr.RequestDateTime,
            rr.PickupLocation,
            rr.DropoffLocation,
            rr.FareAmount,
            rr.SeatCount,
            rr.RequestStatus,
            u.FullName AS DriverName,
            v.Make,
            v.Model,
            v.Year

        FROM RideRequest rr

        JOIN RideOffering ro
            ON rr.OfferingID = ro.OfferingID

        JOIN Vehicle v
            ON ro.VehicleID = v.VehicleID

        JOIN Driver d
            ON v.DriverID = d.UserID

        JOIN User u
            ON d.UserID = u.UserID

        WHERE rr.RiderID = ?

        ORDER BY rr.RequestDateTime DESC
    """, [userid]).fetchall()

    conn.close()

    return render_template(
        'rider_requests.html',
        requests=requests
    )


# Driver dashboard
@app.route('/driver')
def driver_dashboard():
    conn = db.get_db_connection()

    driver = conn.execute('''
        SELECT AccountBalance
        FROM Driver
        WHERE UserID = ?
    ''', [session['userid']]).fetchone()

    conn.close()
    if driver is None:
        return redirect(url_for('home'))

    return render_template(
        'driver_dashboard.html',
        balance=driver['AccountBalance']
    )


# Support staff dashboard
@app.route('/support')
def support_dashboard():
    return render_template('support_dashboard.html')



# safety alert staff dashboard
@app.route('/safety-alert-staff')
def safety_alert_staff():
    #check if user is logged in
    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()
    cur = conn.cursor()

    #check if user is staff
    staff = cur.execute('''
        select UserID 
        from SupportStaff
        where UserID = ?
    ''', [userid]).fetchone()

    if not staff:
        conn.close()
        return redirect(url_for('home'))

    alerts = cur.execute("""
        select * 
        from SafetyAlert
        order by 
            case 
                when AlertStatus = 'open' then 1
                when AlertStatus = 'investigating' then 2
                when AlertStatus = 'closed' then 3
                else 4
            end,
            AlertDateTime desc
    """).fetchall()

    conn.close()
    return render_template('safety_alert_staff.html', alerts=alerts)


#review safety alert
@app.route('/review-safety-alert/<int:alert_id>', methods=["POST"])
def review_safety_alert(alert_id):
    #check if user is logged in
    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()
    cur = conn.cursor()

    #check if user is staff
    staff = cur.execute('''
        select UserID 
        from SupportStaff
        where UserID = ?
    ''', [userid]).fetchone()

    if not staff:
        conn.close()
        return redirect(url_for('home'))

    #retrieve review info
    status = request.form.get('status', "").strip()
    response = request.form.get('response', '').strip()

    if status not in ['investigating', 'open', 'resolved'] or not response:
        conn.close()
        return redirect(url_for('safety_alert_staff'))

    #update safety alert
    cur.execute("""
        update SafetyAlert
        set AlertStatus = ?, 
            ReviewedBy = ?, 
            ResponseDescription = ?,
            ResponseDateTime = datetime('now')
        where AlertID = ?
    """, [status, userid, response, alert_id])

    conn.commit()
    conn.close()

    return redirect(url_for('safety_alert_staff'))

# safety alert report screen
@app.route('/safety-alert-report', methods=['GET', 'POST'])
def safety_alert_report():
    #check if user is logged in
    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']

    conn = db.get_db_connection()
    cur = conn.cursor()

    error = None
    message = None

    #retrieve only rides belonging to current user
    rides = cur.execute("""
        select RequestID, PickupLocation, DropoffLocation
        from RideRequest
        where RiderID = ?
        order by RequestDateTime desc
    """, [userid]).fetchall()

    if request.method == 'POST':
        request_id = request.form.get('requestID', type=int)
        alert_type = request.form.get('alertType', "").strip()
        description = request.form.get('description', '').strip()
        severity_level = request.form.get('severity_level', '').strip()

        if not request_id or not alert_type or not description or not severity_level:
            error = "Please complete all fields."

        else:
            #verify that selected ride belongs to this user
            ride = cur.execute("""
                select RequestID
                from RideRequest
                where RequestID = ?
                and RiderID = ?
            """, [request_id, userid]).fetchone()

            if not ride:
                error = 'Invalid ride selection'
            else:
                #insert safety alert
                cur.execute("""
                    insert into SafetyAlert (RequestID, ReportedByUserID, AlertType, AlertDescription, AlertDateTime, SeverityLevel, AlertStatus)
                    values (?, ?, ?, ?, datetime('now'), ?, ?)
                """, [request_id, userid, alert_type, description, severity_level, 'open'])

                conn.commit()
                message = 'Safety Alert submitted successfully.'

    conn.close()
    return render_template(
        'safety_alert_report.html',
        rides=rides, 
        error=error, 
        message=message)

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

    message = None
    error = None
    ride = None

    try:
        cur = conn.cursor()

        # Get ride and driver information
        ride = cur.execute('''
            SELECT
                ro.OfferingID,
                ro.FareRate,
                ro.CategoryID,
                ro.OfferingDetails,
                ro.AvailabilityStatus,
                v.Make,
                v.Model,
                v.VehicleCapacity,
                d.UserID AS DriverID,

                v.VehicleCapacity - COALESCE((
                    SELECT SUM(rr.SeatCount)
                    FROM RideRequest rr
                    WHERE rr.OfferingID = ro.OfferingID
                    AND rr.RequestStatus IN (
                        'pending', 'accepted', 'in_progress'
                    )
                ), 0) AS AvailableSeats

            FROM RideOffering ro
            JOIN Vehicle v
                ON ro.VehicleID = v.VehicleID
            JOIN Driver d
                ON v.DriverID = d.UserID
            WHERE ro.OfferingID = ?
        ''', [offering_id]).fetchone()

        if ride is None:
            return "Ride not found.", 404

        if request.method == 'POST':

            try:
                seats = int(request.form.get('seats', '0'))
            except (ValueError, TypeError):
                seats = 0

            pickup = request.form.get('pickup', '').strip()
            dropoff = request.form.get('dropoff', '').strip()
            pickup_zip = request.form.get('pickup_zip', '').strip()
            dropoff_zip = request.form.get('dropoff_zip', '').strip()

            # Validate form fields
            if seats <= 0:
                error = "Please select at least one seat."

            elif not pickup or not dropoff:
                error = "Please enter both pickup and dropoff locations."

            elif ride['AvailabilityStatus'] != 'available':
                error = "This ride is not available."

            elif seats > ride['AvailableSeats']:
                error = "Not enough seats available."

            else:
                # Check that the logged-in user is a registered rider
                rider = cur.execute('''
                    SELECT UserID
                    FROM Rider
                    WHERE UserID = ?
                ''', [userid]).fetchone()

                if not rider:
                    error = "Your account is not registered as a rider."

                # Check pickup ZIP code
                elif not cur.execute('''
                    SELECT ZipCode
                    FROM ZipCode
                    WHERE ZipCode = ?
                ''', [pickup_zip]).fetchone():
                    error = "Pickup ZIP code is not in our service area."

                # Check dropoff ZIP code
                elif not cur.execute('''
                    SELECT ZipCode
                    FROM ZipCode
                    WHERE ZipCode = ?
                ''', [dropoff_zip]).fetchone():
                    error = "Dropoff ZIP code is not in our service area."

                else:
                    total_fare = seats * ride['FareRate']

                    cur.execute('''
                        INSERT INTO RideRequest
                        (
                            RiderID,
                            OfferingID,
                            RequestDateTime,
                            PickupLocation,
                            DropoffLocation,
                            PickupZipCode,
                            DropoffZipCode,
                            FareAmount,
                            RequestStatus,
                            SeatCount
                        )
                        VALUES (
                            ?, ?, datetime('now'), ?, ?, ?, ?, ?,
                            'pending', ?
                        )
                    ''', [
                        userid,
                        offering_id,
                        pickup,
                        dropoff,
                        pickup_zip,
                        dropoff_zip,
                        total_fare,
                        seats
                    ])

                    remaining_seats = ride['AvailableSeats'] - seats

                    if remaining_seats == 0:
                        cur.execute('''
                            UPDATE RideOffering
                            SET AvailabilityStatus = 'fully_booked'
                            WHERE OfferingID = ?
                        ''', [offering_id])

                    conn.commit()
                    message = "Ride request submitted successfully."

    except Exception as e:
        conn.rollback()
        print("Ride request error:", e)
        error = "Something went wrong submitting your ride request. Please check your information and try again."

    finally:
        conn.close()

    return render_template(
        'ride_request.html',
        ride=ride,
        message=message,
        error=error
    )


# Ride Offering
# Return the driver if their account and driver status are active
def get_active_driver(userid, conn):
    return conn.execute("""
        SELECT Driver.UserID
        FROM Driver
        JOIN User ON Driver.UserID = User.UserID
        WHERE Driver.UserID = ?
          AND Driver.DriverStatus = 'active'
          AND User.AccountStatus = 'active'
    """, [userid]).fetchone()

# Get all offerings owned by this driver, including calculated seats
def get_driver_offerings(userid, conn):
    return conn.execute("""
        SELECT
            ro.OfferingID,
            ro.VehicleID,
            ro.CategoryID,
            ro.FareRate,
            ro.OfferingDetails,
            ro.AvailabilityStatus,
            ro.DateCreated,
            ro.LastUpdated,
            v.Make,
            v.Model,
            v.Year,
            v.LicensePlate,
            v.VehicleCapacity,
            c.CategoryName,

            MAX(
                v.VehicleCapacity - COALESCE((
                    SELECT SUM(rr.SeatCount)
                    FROM RideRequest rr
                    WHERE rr.OfferingID = ro.OfferingID
                      AND rr.RequestStatus IN ('accepted', 'in_progress')
                ), 0),
                0
            ) AS AvailableSeats

        FROM RideOffering ro
        JOIN Vehicle v
            ON ro.VehicleID = v.VehicleID
        JOIN RideTypeCategory c
            ON ro.CategoryID = c.CategoryID
        WHERE v.DriverID = ?
        ORDER BY ro.DateCreated DESC
    """, [userid]).fetchall()

# View rides assigned to the driver
@app.route('/driver/rides')
def driver_rides():

    if 'userid' not in session:
        return redirect(url_for('home'))

    conn = db.get_db_connection()

    rides = conn.execute('''
        SELECT
            rr.RequestID,
            rr.RiderID,
            rr.PickupLocation,
            rr.DropoffLocation,
            rr.PickupZipCode,
            rr.DropoffZipCode,
            rr.FareAmount,
            rr.SeatCount,
            rr.RequestDateTime,
            rr.RequestStatus,
            rr.CompletionTime,
            u.FullName AS RiderName,
            u.PhoneNum AS RiderPhone

        FROM RideRequest rr

        JOIN RideOffering ro
            ON rr.OfferingID = ro.OfferingID

        JOIN Vehicle v
            ON ro.VehicleID = v.VehicleID

        JOIN User u
            ON rr.RiderID = u.UserID

        WHERE v.DriverID = ?

        ORDER BY rr.RequestDateTime DESC
    ''', [session['userid']]).fetchall()

    conn.close()

    return render_template(
        'driver_rides.html',
        rides=rides
    )

# Driver's offerings page
@app.route('/driver/offerings')
def driver_offerings():

    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']
    conn = db.get_db_connection()

    if not get_active_driver(userid, conn):
        conn.close()
        return redirect(url_for('home'))

    offerings = get_driver_offerings(userid, conn)

    # Automatically update available/fully_booked status
    # Removed offerings remain unavailable
    for offering in offerings:
        if offering['AvailabilityStatus'] != 'unavailable':

            new_status = (
                'fully_booked'
                if offering['AvailableSeats'] == 0
                else 'available'
            )

            if new_status != offering['AvailabilityStatus']:
                conn.execute("""
                    UPDATE RideOffering
                    SET AvailabilityStatus = ?,
                        LastUpdated = datetime('now')
                    WHERE OfferingID = ?
                """, [new_status, offering['OfferingID']])

    conn.commit()

    # Retrieve the offerings again after updating statuses
    offerings = get_driver_offerings(userid, conn)

    conn.close()

    return render_template(
        'offerings.html',
        offerings=offerings
    )


# Create a new offering
@app.route('/driver/offerings/create', methods=['GET', 'POST'])
def create_offering():

    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']
    conn = db.get_db_connection()

    if not get_active_driver(userid, conn):
        conn.close()
        return redirect(url_for('home'))

    # Only show vehicles owned by this driver
    vehicles = conn.execute("""
        SELECT VehicleID, Make, Model, Year,
               LicensePlate, VehicleCapacity
        FROM Vehicle
        WHERE DriverID = ?
        ORDER BY Make, Model
    """, [userid]).fetchall()

    # Show categories in the hierarchy.
    # The root category "All" cannot be selected for an offering
    categories = conn.execute("""
        SELECT
            c.CategoryID,
            CASE
                WHEN p.CategoryName IS NULL
                    THEN c.CategoryName
                ELSE p.CategoryName || ' / ' || c.CategoryName
            END AS CategoryLabel
        FROM RideTypeCategory c
        LEFT JOIN RideTypeCategory p
            ON c.ParentCategoryID = p.CategoryID
        WHERE c.CategoryName != 'All'
        ORDER BY CategoryLabel
    """).fetchall()

    error = None

    if request.method == 'POST':

        try:
            vehicle_id = int(request.form.get('vehicle_id', ''))
            category_id = int(request.form.get('category_id', ''))
            fare_rate = float(request.form.get('fare_rate', ''))
            details = request.form.get('details', '').strip()

            if fare_rate <= 0:
                raise ValueError

        except (ValueError, TypeError):
            error = "Please enter a valid vehicle, category, and positive fare."

        if error is None:

            # Verify that the selected vehicle belongs to this driver
            vehicle = conn.execute("""
                SELECT VehicleID
                FROM Vehicle
                WHERE VehicleID = ?
                  AND DriverID = ?
            """, [vehicle_id, userid]).fetchone()

            category = conn.execute("""
                SELECT CategoryID
                FROM RideTypeCategory
                WHERE CategoryID = ?
                  AND CategoryName != 'All'
            """, [category_id]).fetchone()

            if not vehicle:
                error = "Please select one of your registered vehicles."

            elif not category:
                error = "Please select a valid ride category."

            else:
                conn.execute("""
                    INSERT INTO RideOffering (
                        VehicleID,
                        CategoryID,
                        FareRate,
                        OfferingDetails,
                        AvailabilityStatus,
                        DateCreated,
                        LastUpdated
                    )
                    VALUES (?, ?, ?, ?, 'available',
                            datetime('now'), datetime('now'))
                """, [
                    vehicle_id,
                    category_id,
                    fare_rate,
                    details
                ])

                conn.commit()
                conn.close()

                return redirect(url_for('driver_offerings'))

    conn.close()

    return render_template(
        'create_offering.html',
        vehicles=vehicles,
        categories=categories,
        error=error
    )


# Edit an existing offering
@app.route('/driver/offerings/edit/<int:offering_id>',
           methods=['GET', 'POST'])
def edit_offering(offering_id):

    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']
    conn = db.get_db_connection()

    if not get_active_driver(userid, conn):
        conn.close()
        return redirect(url_for('home'))

    # The ownership check prevents drivers from editing other drivers' listings
    offering = conn.execute("""
        SELECT
            ro.*,
            v.Make,
            v.Model,
            v.Year,
            v.LicensePlate,
            v.VehicleCapacity,

            MAX(
                v.VehicleCapacity - COALESCE((
                    SELECT SUM(rr.SeatCount)
                    FROM RideRequest rr
                    WHERE rr.OfferingID = ro.OfferingID
                      AND rr.RequestStatus IN ('accepted', 'in_progress')
                ), 0),
                0
            ) AS AvailableSeats

        FROM RideOffering ro
        JOIN Vehicle v
            ON ro.VehicleID = v.VehicleID
        WHERE ro.OfferingID = ?
          AND v.DriverID = ?
    """, [offering_id, userid]).fetchone()

    if not offering:
        conn.close()
        return "Offering not found.", 404

    error = None

    if request.method == 'POST':

        try:
            fare_rate = float(request.form.get('fare_rate', ''))
            details = request.form.get('details', '').strip()
            requested_status = request.form.get('availability_status', '')

            if fare_rate <= 0:
                raise ValueError

            if requested_status not in ('available', 'unavailable'):
                raise ValueError

        except (ValueError, TypeError):
            error = "Please enter a valid fare and availability status."

        if error is None:

            # Do not allow an offering with zero seats to become available
            if (
                requested_status == 'available'
                and offering['AvailableSeats'] <= 0
            ):
                requested_status = 'fully_booked'

            conn.execute("""
                UPDATE RideOffering
                SET FareRate = ?,
                    OfferingDetails = ?,
                    AvailabilityStatus = ?,
                    LastUpdated = datetime('now')
                WHERE OfferingID = ?
            """, [
                fare_rate,
                details,
                requested_status,
                offering_id
            ])

            conn.commit()
            conn.close()

            return redirect(url_for('driver_offerings'))

    conn.close()

    return render_template(
        'edit_offering.html',
        offering=offering,
        error=error
    )


# Remove an offering without deleting its database record
@app.route('/driver/offerings/remove/<int:offering_id>',
           methods=['POST'])
def remove_offering(offering_id):

    if 'userid' not in session:
        return redirect(url_for('home'))

    userid = session['userid']
    conn = db.get_db_connection()

    if not get_active_driver(userid, conn):
        conn.close()
        return redirect(url_for('home'))

    conn.execute("""
        UPDATE RideOffering
        SET AvailabilityStatus = 'unavailable',
            LastUpdated = datetime('now')
        WHERE OfferingID = ?
          AND VehicleID IN (
              SELECT VehicleID
              FROM Vehicle
              WHERE DriverID = ?
          )
    """, [offering_id, userid])

    conn.commit()
    conn.close()

    return redirect(url_for('driver_offerings'))

# Ride-Type Category Functions
def get_root_categories():
    conn = db.get_db_connection()

    categories = conn.execute("""
        SELECT CategoryID, CategoryName
        FROM RideTypeCategory
        WHERE ParentCategoryID IS NULL
        ORDER BY CategoryName
    """).fetchall()

    conn.close()

    return categories

def get_subcategories(parent_category_id):
    conn = db.get_db_connection()

    categories = conn.execute("""
        SELECT CategoryID, CategoryName
        FROM RideTypeCategory
        WHERE ParentCategoryID = ?
        ORDER BY CategoryName
    """, (parent_category_id,)).fetchall()

    conn.close()

    return categories


def get_category(category_id):
    conn = db.get_db_connection()

    category = conn.execute("""
        SELECT CategoryID, CategoryName, ParentCategoryID
        FROM RideTypeCategory
        WHERE CategoryID = ?
    """, (category_id,)).fetchone()

    conn.close()

    return category


def get_offerings_by_category(category_id):
    conn = db.get_db_connection()

    offerings = conn.execute("""
        SELECT
            ro.OfferingID,
            ro.FareRate,
            ro.OfferingDetails,
            ro.AvailabilityStatus,
            d.UserID AS DriverID,
            u.FullName AS DriverName,
            v.Make,
            v.Model,
            v.Year,
            rtc.CategoryName

        FROM RideOffering ro

        JOIN Vehicle v
            ON ro.VehicleID = v.VehicleID

        JOIN Driver d
            ON v.DriverID = d.UserID

        JOIN User u
            ON d.UserID = u.UserID

        JOIN RideTypeCategory rtc
        ON ro.CategoryID = rtc.CategoryID

        WHERE ro.CategoryID = ?
          AND ro.AvailabilityStatus = 'available'
          AND d.DriverStatus = 'active'

        ORDER BY ro.FareRate ASC
    """, (category_id,)).fetchall()

    conn.close()

    return offerings

@app.route('/ride-categories')
def ride_categories():

    if 'userid' not in session:
        return redirect(url_for('home'))

    categories = get_root_categories()

    return render_template(
        'ride_categories.html',
        categories=categories
    )

@app.route('/ride-categories/<int:category_id>')
def view_category(category_id):

    if 'userid' not in session:
        return redirect(url_for('home'))

    category = get_category(category_id)

    if category is None:
        return "Category not found", 404

    subcategories = get_subcategories(category_id)

    offerings = get_offerings_by_category(category_id)

    return render_template(
        'ride_categories.html',
        categories=subcategories,
        category=category,
        offerings=offerings
    )

# Accept a pending ride request
@app.route('/driver/rides/accept/<int:request_id>', methods=['POST'])
def accept_ride(request_id):

    if 'userid' not in session:
        return redirect(url_for('home'))

    driver_id = session['userid']
    conn = db.get_db_connection()

    try:
        # Verify that this ride belongs to the logged-in driver
        ride = conn.execute("""
            SELECT rr.RequestID, rr.RequestStatus
            FROM RideRequest rr
            JOIN RideOffering ro
                ON rr.OfferingID = ro.OfferingID
            JOIN Vehicle v
                ON ro.VehicleID = v.VehicleID
            WHERE rr.RequestID = ?
              AND v.DriverID = ?
        """, [request_id, driver_id]).fetchone()

        if ride is None:
            return "Ride not found or unauthorized.", 404

        if ride['RequestStatus'] != 'pending':
            return "This ride is no longer pending.", 400

        # Accept the ride and mark it as in progress
        conn.execute("""
            UPDATE RideRequest
            SET RequestStatus = 'in_progress'
            WHERE RequestID = ?
              AND RequestStatus = 'pending'
        """, [request_id])

        conn.commit()

    finally:
        conn.close()

    return redirect(url_for('driver_rides'))


# Reject a pending ride request
@app.route('/driver/rides/reject/<int:request_id>', methods=['POST'])
def reject_ride(request_id):

    if 'userid' not in session:
        return redirect(url_for('home'))

    driver_id = session['userid']
    conn = db.get_db_connection()

    try:
        # Verify that this ride belongs to the logged-in driver
        ride = conn.execute("""
            SELECT rr.RequestID, rr.RequestStatus
            FROM RideRequest rr
            JOIN RideOffering ro
                ON rr.OfferingID = ro.OfferingID
            JOIN Vehicle v
                ON ro.VehicleID = v.VehicleID
            WHERE rr.RequestID = ?
              AND v.DriverID = ?
        """, [request_id, driver_id]).fetchone()

        if ride is None:
            return "Ride not found or unauthorized.", 404

        if ride['RequestStatus'] != 'pending':
            return "This ride is no longer pending.", 400

        # Reject the ride
        conn.execute("""
            UPDATE RideRequest
            SET RequestStatus = 'canceled'
            WHERE RequestID = ?
              AND RequestStatus = 'pending'
        """, [request_id])

        conn.commit()

    finally:
        conn.close()

    return redirect(url_for('driver_rides'))


# Complete a ride and credit the driver's balance
@app.route('/driver/rides/complete/<int:request_id>',
           methods=['POST'])
def complete_ride(request_id):

    if 'userid' not in session:
        return redirect(url_for('home'))

    driver_id = session['userid']

    conn = db.get_db_connection()

    try:
        # Start a transaction to prevent duplicate payments
        conn.execute('BEGIN IMMEDIATE')

        # Find the ride and verify driver ownership
        ride = conn.execute('''
            SELECT
                rr.RequestID,
                rr.FareAmount,
                rr.RequestStatus,
                v.DriverID

            FROM RideRequest rr

            JOIN RideOffering ro
                ON rr.OfferingID = ro.OfferingID

            JOIN Vehicle v
                ON ro.VehicleID = v.VehicleID

            WHERE rr.RequestID = ?
              AND v.DriverID = ?
        ''', [request_id, driver_id]).fetchone()

        if ride is None:
            conn.rollback()
            return "Ride not found or unauthorized.", 404

        # Only in-progress rides can be completed
        if ride['RequestStatus'] != 'in_progress':
            conn.rollback()
            return "This ride cannot be completed.", 400

        # Update ride status and completion time
        cur = conn.execute('''
            UPDATE RideRequest
            SET RequestStatus = 'completed',
                CompletionTime = datetime('now')
            WHERE RequestID = ?
              AND RequestStatus = 'in_progress'
        ''', [request_id])

        if cur.rowcount != 1:
            conn.rollback()
            return "Ride could not be completed.", 400

        # Credit the driver
        conn.execute('''
            UPDATE Driver
            SET AccountBalance = AccountBalance + ?
            WHERE UserID = ?
        ''', [ride['FareAmount'], driver_id])

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()

    return redirect(url_for('driver_rides'))

def has_reviewed_ride(request_id):
    """Check whether a ride already has a review."""
    conn = db.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT ReviewID
        FROM Review
        WHERE RequestID = ?
    """, (request_id,))

    review = cursor.fetchone()
    conn.close()

    return review is not None


def add_review(request_id, rating, comment):
    """Submit a review for a completed ride."""
    conn = db.get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO Review (
                RequestID,
                Rating,
                ReviewComment,
                ReviewDate
            )
            SELECT
                RequestID,
                ?,
                ?,
                datetime('now')
            FROM RideRequest
            WHERE RequestID = ?
              AND RequestStatus = 'completed'
        """, (rating, comment, request_id))

        if cursor.rowcount == 0:
            conn.rollback()
            return False

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        return False

    finally:
        conn.close()


def get_driver_reviews(driver_id):
    """Retrieve all reviews associated with a driver."""
    conn = db.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            Review.ReviewID,
            Review.Rating,
            Review.ReviewComment,
            Review.ReviewDate,
            User.FullName AS RiderName,
            RideRequest.RequestID
        FROM Review
        JOIN RideRequest
            ON Review.RequestID = RideRequest.RequestID
        JOIN RideOffering
            ON RideRequest.OfferingID = RideOffering.OfferingID
        JOIN Vehicle
            ON RideOffering.VehicleID = Vehicle.VehicleID
        JOIN User
            ON RideRequest.RiderID = User.UserID
        WHERE Vehicle.DriverID = ?
        ORDER BY Review.ReviewDate DESC
    """, (driver_id,))

    reviews = cursor.fetchall()
    conn.close()

    return reviews


def get_driver_average_rating(driver_id):
    """Calculate a driver's average rating."""
    conn = db.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            ROUND(AVG(Review.Rating), 2) AS AverageRating,
            COUNT(Review.ReviewID) AS TotalReviews
        FROM Review
        JOIN RideRequest
            ON Review.RequestID = RideRequest.RequestID
        JOIN RideOffering
            ON RideRequest.OfferingID = RideOffering.OfferingID
        JOIN Vehicle
            ON RideOffering.VehicleID = Vehicle.VehicleID
        WHERE Vehicle.DriverID = ?
    """, (driver_id,))

    result = cursor.fetchone()
    conn.close()

    return result


def get_unreviewed_completed_rides(rider_id):
    """Get completed rides that the rider has not reviewed."""
    conn = db.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            RideRequest.RequestID,
            RideRequest.CompletionTime,
            RideRequest.PickupLocation,
            RideRequest.DropoffLocation,
            User.FullName AS DriverName,
            RideOffering.OfferingID
        FROM RideRequest
        JOIN RideOffering
            ON RideRequest.OfferingID = RideOffering.OfferingID
        JOIN Vehicle
            ON RideOffering.VehicleID = Vehicle.VehicleID
        JOIN Driver
            ON Vehicle.DriverID = Driver.UserID
        JOIN User
            ON Driver.UserID = User.UserID
        LEFT JOIN Review
            ON RideRequest.RequestID = Review.RequestID
        WHERE RideRequest.RiderID = ?
          AND RideRequest.RequestStatus = 'completed'
          AND Review.ReviewID IS NULL
        ORDER BY RideRequest.CompletionTime DESC
    """, (rider_id,))

    rides = cursor.fetchall()
    conn.close()

    return rides

@app.route('/rider/reviews')
def rider_reviews():
    if 'userid' not in session:
        return redirect(url_for('home'))

    rides = get_unreviewed_completed_rides(session['userid'])

    return render_template(
        'rider_reviews.html',
        rides=rides
    )


@app.route('/rider/reviews/submit/<int:request_id>', methods=['POST'])
def submit_review(request_id):
    if 'userid' not in session:
        return redirect(url_for('home'))

    rating = request.form.get('rating', type=int)
    comment = request.form.get('comment', '').strip()

    if rating is None or not 1 <= rating <= 5:
        return "Rating must be between 1 and 5.", 400

    conn = db.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT RequestID
        FROM RideRequest
        WHERE RequestID = ?
          AND RiderID = ?
          AND RequestStatus = 'completed'
    """, (request_id, session['userid']))

    ride = cursor.fetchone()
    conn.close()

    if ride is None:
        return "You cannot review this ride.", 403

    success = add_review(request_id, rating, comment)

    if not success:
        return "Unable to submit review. You may have already reviewed this ride.", 400

    return redirect(url_for('rider_reviews'))


@app.route('/driver/reviews')
def driver_reviews():
    if 'userid' not in session:
        return redirect(url_for('home'))

    driver_id = session['userid']

    reviews = get_driver_reviews(driver_id)
    average = get_driver_average_rating(driver_id)

    return render_template(
        'driver_reviews.html',
        reviews=reviews,
        average=average[0],
        total_reviews=average[1]
    )


# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


# Run app
if __name__ == '__main__':
    app.run(debug=True, port=5001)