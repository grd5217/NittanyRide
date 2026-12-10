
import db

conn = db.get_db_connection()

try:
    # Disable foreign keys temporarily for the table migration
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("BEGIN IMMEDIATE")

    # Create the updated RideRequest table
    conn.execute("""
        CREATE TABLE RideRequest_new (
            RequestID INTEGER PRIMARY KEY NOT NULL,
            RiderID TEXT NOT NULL,
            OfferingID INTEGER NOT NULL,
            RequestDateTime TEXT NOT NULL,
            PickupLocation TEXT NOT NULL,
            DropoffLocation TEXT NOT NULL,
            PickupZipCode TEXT NOT NULL,
            DropoffZipCode TEXT NOT NULL,
            ScheduledPickupTime TEXT,
            ActualPickupTime TEXT,
            CompletionTime TEXT,
            FareAmount REAL NOT NULL CHECK (FareAmount > 0),
            RequestStatus TEXT NOT NULL CHECK (
                RequestStatus IN (
                    'pending',
                    'accepted',
                    'in_progress',
                    'completed',
                    'canceled',
                    'rejected'
                )
            ),
            SeatCount INTEGER NOT NULL CHECK (SeatCount > 0),

            CHECK (
                (RequestStatus = 'completed'
                    AND CompletionTime IS NOT NULL)
                OR
                (RequestStatus != 'completed'
                    AND CompletionTime IS NULL)
            ),

            FOREIGN KEY (DropoffZipCode)
                REFERENCES ZipCode(ZipCode),
            FOREIGN KEY (OfferingID)
                REFERENCES RideOffering(OfferingID),
            FOREIGN KEY (PickupZipCode)
                REFERENCES ZipCode(ZipCode),
            FOREIGN KEY (RiderID)
                REFERENCES Rider(UserID)
        )
    """)

    # Preserve all existing ride requests
    conn.execute("""
        INSERT INTO RideRequest_new
        SELECT * FROM RideRequest
    """)

    # Replace the old table
    conn.execute("DROP TABLE RideRequest")
    conn.execute("""
        ALTER TABLE RideRequest_new
        RENAME TO RideRequest
    """)

    conn.commit()

    # Re-enable foreign keys and verify relationships
    conn.execute("PRAGMA foreign_keys = ON")

    errors = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if errors:
        print("Foreign key errors:", errors)
    else:
        print("Foreign key check passed.")

    print("RideRequest database updated successfully!")

    print(
        "Total requests:",
        conn.execute(
            "SELECT COUNT(*) FROM RideRequest"
        ).fetchone()[0]
    )

except Exception as error:
    conn.rollback()
    print("Migration failed:", error)

finally:
    conn.close()
