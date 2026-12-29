# R-EaseTrack

**Track Your Repair. Stay Informed. No Calls Needed.**

R-EaseTrack is a small repair tracking web application built for a university assessment.
Customers can check their repair status online using their job number, customer name and
mobile number. The admin can log in to view, add, edit and delete repair orders and update
repair statuses.

This is a simple prototype. It only includes the basic features needed for the assessment.

## Technologies

- Python Flask
- MySQL 8
- `mysql-connector-python`
- HTML, CSS and Bootstrap 5
- Basic JavaScript (delete confirmation)
- Docker and Docker Compose

## Main Features

- Simple home page with **Customer Portal** and **Admin Login** buttons.
- Customer Portal checks the job number, customer name and mobile number in MySQL.
- Repair details are shown only after successful verification. Wrong details show one
  general error message and never show customer information.
- Customers can check each job number separately if they have more than one repair order.
- Admin login using Flask session and hashed passwords.
- Admin pages are protected. Only a logged-in admin can open them.
- Admin can view all repair orders, add a repair order, edit a repair order, delete a repair
  order and update the repair status.
- Two separate date fields: **Order Placed Date** (`order_placed_date`) and **Promised
  Delivery Date** (`promised_delivery_date`). Dates are shown as `2026/12/28`.
- The database, tables and sample data are created automatically by the app.
- Sample data is only added when the `repair_orders` table is empty, so restarting the app
  does not create duplicate records.

## Repair Statuses

The app uses only these six statuses:

- Received
- In Repair
- Waiting for Parts
- Ready for Collection
- Completed
- Status Confirmation Pending

A repair order can also have no status (`NULL`). It is shown as "Not set" for the admin and
"Not confirmed yet" for the customer.

## Project Structure

```
pandyt-fde-tharushi/
├── app.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── README.md
├── .gitignore
├── templates/
│   ├── index.html
│   ├── customer.html
│   ├── result.html
│   ├── login.html
│   ├── dashboard.html
│   ├── repairs.html
│   └── add_repair.html
└── static/
    └── style.css
```

## How to Run Using Docker

1. Install and start Docker Desktop.
2. Open a terminal in the project folder (the folder with `docker-compose.yml`).
3. Create a file named `.env` in the project folder. Copy the example below and change the
   placeholder values to your own passwords and secret key:

   ```
   DB_NAME=reasetrack
   DB_USER=reasetrack
   DB_PASSWORD=change_this_db_password
   DB_ROOT_PASSWORD=change_this_root_password
   ADMIN_USERNAME=admin
   ADMIN_PASSWORD=change_this_admin_password
   SECRET_KEY=change_this_to_a_long_random_text
   ```

   `.env` is listed in `.gitignore`, so it is not pushed to GitHub. It is also not copied
   into the Docker image. Never commit your real passwords.

4. Build and start the app and database:

   ```bash
   docker compose up --build -d
   ```

5. Open the website:

   **http://localhost:5000**

   (The container port is always 5000. If port 5000 is busy on your computer, you can add
   `APP_PORT=5001` to `.env` and open `http://localhost:5001` instead. The default is 5000.)

6. Stop the app (database data is kept in the Docker volume `mysql_data`):

   ```bash
   docker compose down
   ```

   To stop the app and delete all database data (so the sample data is created again on the
   next start), run:

   ```bash
   docker compose down -v
   ```

The Flask container waits for MySQL to be healthy before it starts. Then `app.py` creates
the database and tables if they do not exist and adds the sample records only when needed.

## Admin Login Instructions

1. Click **Admin Login** on the home page or go to `http://localhost:5000/login`.
2. Enter the username from `ADMIN_USERNAME` in your `.env` file (for example `admin`).
3. Enter the password from `ADMIN_PASSWORD` in your `.env` file.
4. After login you can open the **Dashboard**, **Repair Orders** and **Add Repair** pages.
5. Click **Logout** to end the admin session.

The admin password is not stored in the database or in GitHub. When the app starts, the
password from `.env` is hashed with Werkzeug `generate_password_hash()`. Login is checked
with `check_password_hash()`.

## Database Tables

Only two tables are used:

**customers**

- `id`
- `name`
- `phone` (can be empty / `NULL`)

**repair_orders**

- `id`
- `job_number` (unique)
- `customer_id` (foreign key to `customers.id`)
- `device_name`
- `repair_description`
- `order_placed_date` (`DATE`)
- `promised_delivery_date` (`DATE`, can be empty / `NULL`)
- `repair_status` (can be empty / `NULL`)

## Date Fields

- **Order Placed Date** (`order_placed_date`): the date the customer handed over the device.
  When adding a repair order, this field defaults to today's date. The admin can change it.
- **Promised Delivery Date** (`promised_delivery_date`): the date the repaired device is
  promised to the customer. It can be left empty until the date is confirmed. The admin can
  add or change it later.
- The admin can edit both dates on the Edit Repair Order page.
- Dates are displayed as `2026/12/28` (YYYY/MM/DD).

## Sample Data

The app adds these sample records on first start:

| Job Number | Customer | Phone | Device | Status | Order Placed Date |
|---|---|---|---|---|---|
| 101 | Nimal Perera | 555-0101 | Phone screen | Ready for Collection | 2026/12/28 |
| 102 | Sara Khan | 555-0102 | Laptop battery | Waiting for Parts | 2026/12/28 |
| 103 | Nimal Perera | 555-0103 | Phone charging port | In Repair | 2026/12/28 |
| 104 | Lake View Hotel | 555-0104 | Tablet screen | Ready for Collection | 2026/12/28 |
| 105 | Amal Silva | Not provided | Laptop keyboard | In Repair | 2026/12/28 |
| 106 | Sara Khan | 555-0102 | Phone battery | Not set | 2026/12/28 |

Notes about the sample data:

- The sample status "Ready" is stored as **Ready for Collection**, because that is the
  status name used by the app.
- Phone number for Job 105 is stored as `NULL`. It is not invented.
- Repair status for Job 106 is stored as `NULL`. It is not invented.
- Repair description and promised delivery date are not given in the sample data, so they
  are stored as `NULL`. They are shown as "Not provided" and "Not confirmed yet".
- Nimal Perera has two repair orders (Job 101 and Job 103). Each one is checked separately
  with its own job number, name and phone number from the table.
- Sara Khan has two repair orders (Job 102 and Job 106) under the same phone number.

## Testing the Four Assessment Scenarios

1. **Sara checks her laptop**
   Open the Customer Portal and enter Job Number `102`, Customer Name `Sara Khan`, Mobile
   Number `555-0102`. The result shows **Waiting for Parts**.

2. **Nimal checks his phone repairs**
   Check Job `101` with `Nimal Perera` and `555-0101` → **Ready for Collection**
   (Phone screen). Then check Job `103` separately with `Nimal Perera` and `555-0103` →
   **In Repair** (Phone charging port).

3. **Amal checks his laptop (missing phone number)**
   Enter Job Number `105`, Customer Name `Amal Silva` and any mobile number. Verification
   fails with a general error message because the stored phone number is missing. The app
   does not invent a phone number and does not skip verification.

   **Admin-assisted verification:**
   - Amal contacts the admin. The admin verifies Amal's identity (for example, in person or
     by checking his repair receipt).
   - The admin logs in, opens **Repair Orders**, clicks **Edit** for Job 105, enters Amal's
     verified phone number in the **Phone Number** field and saves.
   - Amal can now check Job 105 in the Customer Portal using that phone number.
   - The admin should only add a phone number after confirming the customer's identity.

4. **Sara's friend asks about Sara's phone**
   If the friend enters Job `106`, `Sara Khan` and a different mobile number (for example
   their own number), verification fails and no repair details are shown. The error message
   is always the same, so it does not reveal whether the job number or name exists.

## Security Notes

- SQL queries use `%s` placeholders, not string concatenation.
- Admin pages check the Flask session before showing any data.
- Customer details are only shown after job number, name and mobile number all match.
- Passwords and secrets are kept in `.env`, which is ignored by Git and not copied into the
  Docker image.
- HTML output is escaped by Jinja2 by default.
- The Flask development server is used because this is a small assessment prototype. For a
  real public website, use a production server and HTTPS.
