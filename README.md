# R-EaseTrack

**Track Your Repair. Stay Informed. No Calls Needed.**

R-EaseTrack is a simple repair tracking web application made for a university assessment.

Customers can check their repair details using their job number, name and mobile number. The admin can log in and manage repair orders.

## Technologies Used

- Python Flask
- MySQL 8
- mysql-connector-python
- HTML and CSS
- Bootstrap 5
- JavaScript
- Docker and Docker Compose

## Main Features

- Simple home page with Customer Portal and Admin Login.
- Customers can check their repair status.
- Customers must enter their job number, name and mobile number.
- Repair details are shown only when the entered details are correct.
- Admin can log in to the system.
- Admin can view all repair orders.
- Admin can add, edit and delete repair orders.
- Admin can update repair statuses.
- Admin can add and change order dates and promised delivery dates.
- Sample data is added automatically when the database is empty.

## Repair Statuses

The system uses these statuses:

- Received
- In Repair
- Waiting for Parts
- Ready for Collection
- Completed
- Status Confirmation Pending

If a status is not added, the system shows "Not set" for the admin and "Not confirmed yet" for the customer.

## Project Screenshots

The following screenshots show the main pages of the R-EaseTrack application.

### 1. Customer Home Page

![Customer Home Page](screenshots/customer-home.png)

### 2. Repair Status

![Repair Status](screenshots/repair-status.png)

### 3. Admin Login

![Admin Login](screenshots/admin-login.png)

### 4. Admin Dashboard

![Admin Dashboard](screenshots/admin-dashboard.png)

### 5. Add Repair Order

![Add Repair Order](screenshots/add-repair.png)

## Project Structure

```text
pandyt-fde-tharushi/
├── app.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── README.md
├── Pandyt_FDE_Assessment_Answers.pdf
├── .gitignore
├── templates/
│   ├── index.html
│   ├── customer.html
│   ├── result.html
│   ├── login.html
│   ├── dashboard.html
│   ├── repairs.html
│   └── add_repair.html
├── static/
│   └── style.css
└── screenshots/
    ├── customer-home.png
    ├── repair-status.png
    ├── admin-login.png
    ├── admin-dashboard.png
    └── add-repair.png
```

## Assessment Submission

The completed assessment answers are included in this repository.

**PDF File:** `Pandyt_FDE_Assessment_Answers.pdf`

The PDF includes:

- Answers to the assessment questions.
- Information about the proposed solution.
- Testing details.
- AI usage log.

Open the PDF file to read the completed answers.

## How to Run the Project

### Step 1: Install Docker

Install Docker Desktop and make sure it is running.

### Step 2: Create the .env File

Open the project folder and create a file named `.env`.

Add these details:

```env
DB_NAME=reasetrack
DB_USER=reasetrack
DB_PASSWORD=change_this_db_password
DB_ROOT_PASSWORD=change_this_root_password
ADMIN_USERNAME=admin
ADMIN_PASSWORD=change_this_admin_password
SECRET_KEY=change_this_to_a_long_random_text
```

Change the example passwords and secret key before running the project.

The `.env` file is not uploaded to GitHub because it is listed in `.gitignore`.

### Step 3: Start the Project

Open a terminal in the project folder and run:

```bash
docker compose up --build -d
```

### Step 4: Open the Website

Open your browser and go to:

**http://localhost:5000**

### Step 5: Stop the Project

To stop the project, run:

```bash
docker compose down
```

To stop the project and delete the database data, run:

```bash
docker compose down -v
```

The database and sample data are created automatically when the application starts.

## Admin Login

1. Open the home page.
2. Click **Admin Login**.
3. Enter the username and password from the `.env` file.
4. After login, you can manage repair orders.
5. Click **Logout** when you finish.

The admin password is stored as a hashed value. It is not saved as plain text in the database.

## Database Tables

The project uses two database tables.

### 1. customers

- `id`
- `name`
- `phone`

### 2. repair_orders

- `id`
- `job_number`
- `customer_id`
- `device_name`
- `repair_description`
- `order_placed_date`
- `promised_delivery_date`
- `repair_status`

## Date Fields

There are two date fields in the system.

- **Order Placed Date:** The date the customer gave the device to the shop.
- **Promised Delivery Date:** The date the customer is expected to collect the device.

The admin can add or change these dates.

Dates are shown in this format: `2026/12/28`.

## Sample Data

The project adds six sample repair orders when the database is empty.

| Job Number | Customer | Phone | Device | Status | Order Placed Date |
|---|---|---|---|---|---|
| 101 | Nimal Perera | 555-0101 | Phone screen | Ready for Collection | 2026/12/28 |
| 102 | Sara Khan | 555-0102 | Laptop battery | Waiting for Parts | 2026/12/28 |
| 103 | Nimal Perera | 555-0103 | Phone charging port | In Repair | 2026/12/28 |
| 104 | Lake View Hotel | 555-0104 | Tablet screen | Ready for Collection | 2026/12/28 |
| 105 | Amal Silva | Not provided | Laptop keyboard | In Repair | 2026/12/28 |
| 106 | Sara Khan | 555-0102 | Phone battery | Not set | 2026/12/28 |

Some sample details are missing. The system does not create fake phone numbers or repair statuses.

## Testing the Four Assessment Scenarios

### 1. Sara Checks Her Laptop

Enter:

- Job Number: `102`
- Customer Name: `Sara Khan`
- Mobile Number: `555-0102`

The system shows **Waiting for Parts**.

### 2. Nimal Checks His Phone

First, enter:

- Job Number: `101`
- Customer Name: `Nimal Perera`
- Mobile Number: `555-0101`

The system shows **Ready for Collection**.

Then check Job Number `103` separately using:

- Customer Name: `Nimal Perera`
- Mobile Number: `555-0103`

The system shows **In Repair**.

### 3. Amal Checks His Laptop

Amal's phone number is not available in the sample data.

If he enters a mobile number, the system shows a general error message. It does not show his repair details.

The admin can help Amal by:

1. Checking Amal's identity.
2. Opening the Repair Orders page.
3. Editing Job Number `105`.
4. Adding Amal's verified phone number.
5. Saving the changes.

After that, Amal can check his repair using the correct details.

### 4. Sara's Friend Asks About Her Phone

Enter:

- Job Number: `106`
- Customer Name: `Sara Khan`
- Mobile Number: A different number.

The system shows an error message. It does not show Sara's repair details.

This helps protect customer information.

## Security

- SQL queries use placeholders to help prevent SQL injection.
- Admin pages can only be opened after login.
- Customers must enter the correct job number, name and mobile number.
- Passwords and secret keys are kept in the `.env` file.
- The `.env` file is not uploaded to GitHub.
- Jinja2 automatically escapes HTML output.