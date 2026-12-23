# CampusMesh 🎓

A student collaboration platform for exchanging skills,
requesting academic help, and sharing campus resources.

## Features

- Student profiles and directory
- Mutual skill matching
- Help requests and replies
- Resource listing
- Borrow requests and approval
- Return tracking and availability updates

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python, Flask
- Database: SQLite

## Project Structure

```text
campuswebmesh/
├── app.py
├── README.md
├── campus.db
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

## Run Locally

Install Flask

```bash
python -m pip install flask
```

Start the application

```bash
python app.py
```

Open http://127.0.0.1:5000

## Current Limitations

- Local prototype
- User identity and owner permissions are not verified
## Dashboard Preview

![CampusMesh Dashboard](screenshots/dashboard.png)