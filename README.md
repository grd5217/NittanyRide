# NittanyRide

# Project Description

NittanyRide is a Flask-based ridesharing application backed by SQLite.

## Directory Structure

### NittanyRide

Contains entire project.

#### CSV Files

Contains data to populate the database.

#### Database

Contains files for populating the database.  populate_database.py points to it.  Used for midway submission.

#### ER_Diagram

Contains ER diagram image.

#### Past_Database_Files

History of database files.

#### scripts

Contains files for inspecting and populating the database.

#### src

Contains the current NittanyRide program.

#### src/database

Contains database files, namely db.py, hashAllPasswords.py, NewNittanyRide.db, and NittanyRide.db.

#### src/static

Contains css folder, which has the styles for the web page.

#### src/templates

Contains many HTML files, one for each page on the site.

#### src/app.py

Main application file.  Runs the entire app.

#### src/hash_passwords.py

Old file to hash all passwords in the database.  Only used once when data was initially generated and put in the database.  Better version is src/database/hashAllPasswords.py, as it only hashes passwords containing the keyword "HASH", which all generated users have.  

#### src/requirements.txt

File containing external packages for pip to install.


## Implemented Features and Functionalities

### User Accounts and Authentication
- User registration for Riders, Drivers, and Staff
- User login and logout
- Password hashing and verification
- Input validation during registration, including email, phone number, and zip code
- Account status management (deactivated, active, and suspended)
- New accounts are initially deactivated and require staff approval
- Role-based access to application features
- User profile viewing and updating

### Rider Features
- Rider dashboard
- Search for available ride offerings
- Browse ride categories and subcategories
- View available rides and their details
- Submit ride requests by selecting a ride offering
- Provide pickup and drop off locations
- View submitted ride requests and their statuses
- Submit reviews for completed rides
- View submitted reviews
- Report safety alerts associated with their rides

### Driver Features
- Driver dashboard
- Create new ride offerings
- Select registered vehicles and ride categories for offerings
- Set fare rates and offering details
- View existing ride offerings
- Edit and remove ride offerings
- View incoming ride requests
- Accept or reject pending ride requests
- Mark rides as completed
- Automatically update ride request statuses
- Receive fare amounts in the driver's account balance when rides are completed
- View Rider reviews and average ratings

### Staff Features
- Support Staff Dashboard
- View pending account registration requests
- Approve or reject new account applications
- Staff account approvals are restricted to Administrators
- View submitted Safety Alerts
- Review and update Safety Alert statuses

### Database Functionalities
- SQLite database integration
- Relational database structure with primary and foreign keys
- Persistent storage
- CSV-based database population
- Database inspection script for viewing tables


## Prerequisites

Before running the application, make sure you have installed:

- Python 3
- Visual Studio Code
- MySQL / SQLite

## Important Notes
Always activate your .venv environment before working on NittanyRide.
.venv should not be committed to the repository.  It is safe to delete, and easy to reinstall everything. 

## Quick setup for Windows (paste into terminal and run):
cd src

py -m venv .venv

.venv\Scripts\activate.ps1

py -m pip install -r requirements.txt

py app.py


### OR


cd src

python -m venv .venv

.venv\Scripts\activate.ps1

python -m pip install -r requirements.txt

python app.py


## Step by step breakdown:
### 1. Navigate to the Project Directory

Open a terminal and navigate to the src folder:

cd src

### 2. Create a Virtual Environment

Create a virtual environment to keep project dependencies separate:

python -m venv .venv

or

py -m venv .venv

### 3. Activate the Virtual Environment

Windows (Command Prompt):

.venv\Scripts\activate.ps1

Mac/Linux:

source .venv/bin/activate

Once activated, you should see (.venv) at the beginning of your terminal prompt.

### 4. Install Dependencies

Make sure your virtual environment is activated.

Install all required packages:

pip install flask

or

python -m pip install flask

### 5. Run the Flask Application

In the terminal, ensure that you are still in the venv.  Run:

python app.py

or 

py app.py

If successful, Flask will display a message similar to:

* Running on http://127.0.0.1:5000

Open your browser and navigate to:

http://127.0.0.1:5000

### 6. Stop the Application

To stop the Flask development server, press:

CTRL + C

### 7. Deactivate the Virtual Environment

When finished working on the project, run:

deactivate
