# 🔐 Face Recognition System

### Smart Face Recognition & Automated Attendance Management Platform

<p align="center">
  <strong>Recognize. Authenticate. Track. Manage.</strong>
</p>

<p align="center">
  A web-based face recognition platform designed to simplify identity verification, automate attendance workflows, and support institutional management through role-based dashboards.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript" />
  <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white" alt="OpenCV" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Team-LH%20Team-purple?style=flat-square" alt="Team LH Team" />
  <img src="https://img.shields.io/badge/Developers-2-blue?style=flat-square" alt="Two Developers" />
  <img src="https://img.shields.io/badge/Platform-Web%20Application-success?style=flat-square" alt="Web Application" />
</p>

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Core Features](#-core-features)
- [User Roles](#-user-roles)
- [System Architecture](#-system-architecture)
- [Technology Stack](#-technology-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#️-getting-started)
- [Environment Configuration](#-environment-configuration)
- [Security](#-security)
- [Development Team](#-development-team)

---

## 🚀 Overview

The **Face Recognition System (FRS)** is a web application that combines facial recognition, authentication, attendance management, and institutional operations into one centralized platform.

The system aims to simplify traditional attendance processes and provide organized access to information through dedicated role-based dashboards.

### 🎯 Project Objectives

- Simplify identity verification using facial recognition.
- Support face-based attendance workflows.
- Centralize attendance and payroll management.
- Provide dedicated dashboards for different user roles.
- Improve the management of institutional operations.

---

## ✨ Core Features

| Feature | Description |
|---|---|
| 🧑‍💻 Face Recognition | Facial identity verification and attendance workflows. |
| 🔐 Authentication | Account registration, login, and protected access. |
| 📅 Attendance Management | Attendance recording and management. |
| 💰 Payroll Management | Salary and payroll-related operations. |
| 📊 Role-Based Dashboards | Dedicated dashboards for different user roles. |
| 👥 Staff Management | Administrative staff management. |
| 🏢 Department Management | HOD and department-related operations. |
| 📄 Reports | Attendance reports and generated documents. |
| 🌐 Google Authentication | Google sign-in integration. |
| 🛡️ Access Control | Role-based permissions for protected features. |

---

## 👥 User Roles

The application supports four main roles:

<details>
<summary><strong>🛡️ Administrator</strong></summary>

- Access the administration dashboard.
- Manage institutional users.
- Manage staff and HOD operations.
- Monitor system-wide information.
- Access administrative reports and features.

</details>

<details>
<summary><strong>🏢 Head of Department (HOD)</strong></summary>

- Access the department dashboard.
- View department-related attendance information.
- Access salary information.
- Manage department-related operations.

</details>

<details>
<summary><strong>👨‍🏫 Staff</strong></summary>

- Register and authenticate.
- Access the staff dashboard.
- Manage attendance-related activities.
- View salary information.

</details>

<details>
<summary><strong>🎓 Student</strong></summary>

- Register and authenticate.
- Complete face registration.
- Access the student dashboard.
- Participate in face-based attendance workflows.
- View attendance information.

</details>

---

## 🏗️ System Architecture

The application follows a frontend-backend architecture. The frontend communicates with the FastAPI backend, which handles authentication, facial recognition, application services, and database operations.

```mermaid
flowchart TD
    A["Users"] --> B["Web Frontend"]
    B --> C["FastAPI Backend"]

    C --> D["Authentication & Authorization"]
    C --> E["Face Recognition Service"]
    C --> F["Attendance Management"]
    C --> G["Payroll & Management Services"]

    D --> H[("PostgreSQL Database")]
    E --> H
    F --> H
    G --> H
```

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Authentication | JWT, Google Identity Services |
| Computer Vision | OpenCV |
| Version Control | Git, GitHub |
| API Testing | Postman |

---

## 📂 Project Structure

```text
Face_RecognitionSystem/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── utils/
│   │
│   ├── models_ml/
│   ├── scripts/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── admin/
│   ├── hod/
│   ├── staff/
│   ├── student/
│   ├── css/
│   ├── js/
│   └── index.html
│
├── .gitignore
└── README.md
```

---

## ⚙️ Getting Started

Follow these instructions to run the project locally.

### 1. Clone the Repository

```bash
git clone https://github.com/himanthn65-svg/Face_RecognitionSystem.git
cd Face_RecognitionSystem
```

### 2. Download the Face Detection Model

One model file is excluded from this repository because it is not bundled with the project.

Download:

**File:** `res10_300x300_ssd_iter_140000.caffemodel`

**Source:** [OpenCV Third-Party Model Repository](https://github.com/opencv/opencv_3rdparty/tree/dnn_samples_face_detector_20170830)

Place the downloaded file inside:

```text
backend/models_ml/
```

Keep the exact filename:

```text
res10_300x300_ssd_iter_140000.caffemodel
```

The other required model files are included in the repository.

### 3. Set Up the Backend

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 4. Configure PostgreSQL

- Install and start PostgreSQL.
- Create a database for the project.
- Prepare your local database connection details.

### 5. Configure Environment Variables

Create a local `.env` file using `.env.example` as a reference.

Configure the required values, including:

- Database connection URL.
- Application secret key.
- Other required application settings.

**Never publish actual passwords, secret keys, or private credentials.**

### 6. Start the Backend

Run the FastAPI application using the project's configured application entry point.

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 7. Start the Frontend

Open the `frontend` directory using a local development server, such as VS Code Live Server.

Example local address:

```text
http://127.0.0.1:5500
```

---

## 🔒 Security

The project incorporates security-related mechanisms, including:

- Role-Based Access Control.
- Token-based authentication.
- Protected backend API endpoints.
- Environment-based application configuration.
- Database-backed user management.
- Google credential verification.

**Security reminder:** Never commit `.env` files, database passwords, private keys, authentication secrets, or private biometric data to a public repository.

---

## 🔮 Future Improvements

Potential areas for further development:

- Face recognition performance improvements.
- Enhanced attendance analytics.
- Additional reporting and visualization.
- Real-time notification enhancements.
- Production deployment and scalability improvements.

---

## 👨‍💻 Development Team

<p align="center">
  <strong>LH TEAM</strong>
  <br>
  <em>Two Developers. One Vision. One Project.</em>
</p>

| Team Member | GitHub Profile |
|---|---|
| **N Himanth** | [@himanthn65-svg](https://github.com/himanthn65-svg) |
| **NS Lohitha** | [@lohitha4219](https://github.com/lohitha4219) |

Both developers collaborate on building and improving the Face Recognition System.

---

## 🤝 Contributions

This is a collaborative project developed by **LH Team**.

Suggestions, improvements, and contributions are welcome. Please coordinate major changes with the project team.

## 📜 License

This project is developed for educational and institutional purposes.

An open-source license can be added when the team decides the project's distribution and usage terms.

---

<p align="center">
  <strong>Built with ❤️ by LH Team</strong>
  <br><br>
  🔐 Secure Identity. Smarter Attendance. Better Management.
</p>