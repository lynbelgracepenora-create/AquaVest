# AquaVest — Fish Farm Management System

## Project Description

AquaVest is a web-based Fish Farm Management System developed using Python Flask, HTML, CSS, JavaScript, and Firebase Cloud Firestore.

The system provides a centralized platform for managing fishponds, monitoring fish populations, organizing fish batches, recording harvest transactions, and calculating harvest revenue.

AquaVest features a modern Oceanic Bento interface designed to provide an interactive, responsive, and user-friendly aquaculture management experience.

## Live Website

**Vercel Deployment:** https://aqua-vest.vercel.app/

**Firestore Health Check:** https://aqua-vest.vercel.app/api/health

## Project Objectives

- Provide centralized management of fishpond information.
- Monitor fish populations and fishpond stocking capacity.
- Manage fish batches and mortality records.
- Track scheduled, completed, and cancelled harvests.
- Automatically calculate remaining fish populations.
- Automatically calculate harvest revenue.
- Maintain accurate records through input validation.
- Implement CRUD operations using Firebase Cloud Firestore.

## System Features

- Interactive aquaculture dashboard
- Fishpond management
- Fish batch management
- Harvest management
- Fish population monitoring
- Automatic population calculation
- Automatic harvest revenue calculation
- Fishpond capacity monitoring
- Complete Create, Read, Update, and Delete (CRUD) operations
- Search and status filtering
- Individual record viewing
- Table and card view options
- Monthly harvest performance charts
- CSV report export
- Printable reports
- Input validation
- Delete confirmation dialogs
- Interactive notification messages
- Collapsible navigation sidebar
- Dark and light mode
- Responsive desktop, tablet, and mobile interface
- Modern Oceanic Bento design
- Firebase Cloud Firestore integration

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML5 | Website structure |
| CSS3 | Interface design and responsiveness |
| JavaScript | Interactive functionality |
| Firebase Cloud Firestore | Cloud database |
| Firebase Admin SDK | Database connectivity |
| Python-dotenv | Environment configuration |
| PyCharm | Development environment |
| GitHub | Source code management |
| Vercel | Website deployment |

## Database Collections

### 1. Fishponds — fishponds

Stores fishpond information and monitors stocking capacity.

| Field | Description |
|---|---|
| pond_name | Name of the fishpond |
| location | Fishpond location |
| pond_size | Size of the fishpond |
| water_type | Type of water |
| capacity | Maximum fish capacity |
| status | Current operational status |
| current_population | Current fish population |

### 2. Fish Batches — fish_batches

Stores fish stocking information and monitors remaining fish populations.

| Field | Description |
|---|---|
| pond_ref | Reference to an existing fishpond |
| species | Fish species |
| stocking_date | Date of fish stocking |
| initial_quantity | Initial number of fish |
| mortality_count | Number of fish deaths |
| status | Current batch status |
| current_population | Remaining fish population |

### 3. Harvests — harvests

Stores harvest transactions and automatically calculates revenue.

| Field | Description |
|---|---|
| batch_ref | Reference to an existing fish batch |
| harvest_date | Date of harvest |
| fish_quantity | Number of harvested fish |
| weight_kg | Total harvest weight |
| price_per_kg | Selling price per kilogram |
| status | Harvest transaction status |
| total_revenue | Calculated harvest revenue |

## Database Relationships

```text
Fishponds
    │
    └── Fish Batches
            │
            └── Harvests
```

Each fish batch references an existing fishpond, while each harvest references an existing fish batch.

Referenced parent records cannot be deleted while associated records still exist, ensuring database consistency and referential integrity.

## Automatic Calculations

### Remaining Fish Population

Current Population = Initial Quantity − Mortality Count − Completed Harvest Quantity

### Harvest Revenue

Total Revenue = Harvest Weight (kg) × Price per Kilogram

### Fishpond Population

The current fishpond population is calculated by adding the remaining populations of all associated fish batches.

Completed harvests automatically reduce the remaining fish population. Updating or deleting a completed harvest recalculates the population accordingly.

Scheduled and cancelled harvests do not reduce the fish population.

## Project Structure

```text
AquaVest/
│
├── app.py
├── firebase_config.py
├── init_firestore.py
├── seed_data.py
├── requirements.txt
├── firestore.rules
├── vercel.json
├── .env.example
├── .gitignore
├── README.md
│
├── templates/
│   └── index.html
│
└── static/
    ├── css/
    │   └── style.css
    │
    └── js/
        └── app.js
```

## Local Installation and Setup

### Step 1. Open the Project

Open the AquaVest project folder in PyCharm.

Use Python 3.11 or Python 3.12 and configure a virtual environment.

### Step 2. Install Dependencies

Run the following command in the PyCharm terminal:

```powershell
python -m pip install -r requirements.txt
```

### Step 3. Configure Firebase Cloud Firestore

1. Open the Firebase Console.
2. Create or select a Firebase project.
3. Enable Cloud Firestore.
4. Publish the supplied firestore.rules.
5. Open Project Settings.
6. Select Service Accounts.
7. Generate a new private key.
8. Save the downloaded JSON file locally as ServiceAccountKey.json.

### Step 4. Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

The local .env file should contain:

```env
GOOGLE_APPLICATION_CREDENTIALS=ServiceAccountKey.json
PORT=5000
```

### Step 5. Verify Firestore Connection

```powershell
python init_firestore.py
```

This command verifies connectivity to the three Firestore collections.

### Step 6. Insert Sample Records (Optional)

```powershell
python seed_data.py --confirm
```

Use an empty test database when inserting fictional demonstration records.

### Step 7. Run the Application

```powershell
python app.py
```

Open the local website:

http://127.0.0.1:5000/

Local Firestore health check:

http://127.0.0.1:5000/api/health

## Vercel Deployment

AquaVest uses Vercel for cloud deployment and Firebase Cloud Firestore for persistent database storage.

### Deployment Configuration

1. Create a private GitHub repository.
2. Upload the complete project source code.
3. Import the GitHub repository into Vercel.
4. Navigate to Settings > Environment Variables.
5. Add the following environment variable:

```text
FIREBASE_SERVICE_ACCOUNT
```

6. Set its value to the complete Firebase service account JSON.
7. Save the environment variable.
8. Deploy or redeploy the application.

The application does not require a username, password, or APP_PASSWORD environment variable.

### Website URL

https://aqua-vest.vercel.app/

### Database Health Check

https://aqua-vest.vercel.app/api/health

Expected successful response:

```json
{
  "database": "Firestore",
  "status": "ok"
}
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Main dashboard |
| GET | /api/health | Firestore connection check |
| GET | /api/fishponds | Retrieve fishpond records |
| GET | /api/fish_batches | Retrieve fish batch records |
| GET | /api/harvests | Retrieve harvest records |
| GET | /api/resource/id | Retrieve an individual record |
| POST | /api/resource | Create a new record |
| PUT | /api/resource/id | Update an existing record |
| DELETE | /api/resource/id | Delete a record |

Replace resource with fishponds, fish_batches, or harvests and id with the corresponding Firestore document ID.

## Data Validation

The system implements validation to maintain accurate and consistent records.

- Required field validation
- Numeric input validation
- Date validation
- Fishpond capacity validation
- Mortality count validation
- Fish population validation
- Database reference validation
- Prevention of deleting referenced parent records
- Prevention of harvesting more fish than the available population
- Prevention of harvest dates preceding stocking dates
- Transaction-based population and revenue calculations

## Security and Data Protection

- Firebase credentials are stored securely outside the source code.
- ServiceAccountKey.json and .env must never be uploaded to GitHub.
- Firebase credentials for deployment are configured through Vercel environment variables.
- Firestore client access is restricted using security rules.
- Firebase Admin SDK uses server-side IAM authorization.
- Exposed Firebase private keys must be revoked and replaced.

AquaVest is intended for academic and classroom demonstration purposes. Since application-level authentication is disabled, only fictional demonstration records should be used unless deployment access is restricted through platform-level protection.

## System Verification Checklist

- [ ] Verify Firebase Cloud Firestore connectivity.
- [ ] Test fishpond CRUD operations.
- [ ] Test fish batch CRUD operations.
- [ ] Test harvest CRUD operations.
- [ ] Test individual record viewing.
- [ ] Test search and filtering.
- [ ] Verify automatic fish population calculations.
- [ ] Verify automatic harvest revenue calculations.
- [ ] Test fishpond capacity restrictions.
- [ ] Test referenced record deletion restrictions.
- [ ] Test invalid harvest dates.
- [ ] Test CSV export.
- [ ] Test printable reports.
- [ ] Test dark and light mode.
- [ ] Test mobile responsiveness.
- [ ] Verify Vercel deployment.

## System Limitations

AquaVest is designed as a small-scale academic database application. Its transaction-based implementation scans existing records during write operations and is not intended for large-scale production environments.

Live Firestore connectivity and CRUD functionality must be verified using the configured Firebase credentials.

## Submission Requirements

- Create a private GitHub repository.
- Upload the complete project source code.
- Include the README.md documentation.
- Exclude private Firebase credentials and environment files.
- Invite **kidlat14** as a repository collaborator.
- Submit the GitHub repository link.

**Full Timeliness Credit:** On or before December 6, 2026.

**Final Submission Deadline:** December 7, 2026.

---

## AquaVest — Fish Farm Management System

**Grow Better. Harvest Smarter.**

*Smart Aquaculture. Connected Management. Sustainable Growth.*

Developed for the Advanced Database Final Practical Activity.
