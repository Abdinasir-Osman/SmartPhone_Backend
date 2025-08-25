# 📱 Smartphone Recommendation Backend API

This is a complete backend system for a smartphone e-commerce and recommendation platform, developed using **FastAPI**, **SQLAlchemy**, and **MySQL**.

It includes user management, order handling, AI-powered recommendations, and admin/superadmin analytics. Swagger docs are auto-generated and can be accessed at `/docs`.

---

## 🔧 Features

- 🔐 **Authentication**
  - JWT-based login and registration
  - Admin & user role control

- 🧑‍💼 **Role-Based Access**
  - Super Admin manages all users and orders
  - Branch Admin manages specific data

- 📱 **Recommendation Engine**
  - Content-Based Filtering (CBF)
  - Collaborative Filtering (CF)
  - Hybrid Recommendation

- 🛒 **Order System**
  - Place, view, approve/reject orders
  - Track order status

- 📊 **Analytics**
  - Total users, orders, revenue
  - Activity charts

- 📩 **Notifications**
  - GET all notifications
  - GET by user
  - POST send notification to all or specific user

- 💬 **Default Route**
  - Health check: `/` shows system status

---

## 📚 API Categories

| Category        | Description                           |
|----------------|---------------------------------------|
| `/auth/`        | Authentication (register, login)      |
| `/users/`       | User management by Admins             |
| `/orders/`      | Order handling                        |
| `/recommend/`   | Recommendation system endpoints       |
| `/analytics/`   | Summary data for admins               |
| `/notifications/` | Send and retrieve alerts             |
| `/`             | Default route - system running check  |

---

## 🚀 Getting Started

### 🔗 Requirements:
- Python 3.10+
- MySQL
- virtualenv

### 🔧 Environment Setup

Before running the application, you need to set up your environment variables. Create a `.env` file in the root directory with the following variables:

```bash
# Database Configuration
DATABASE_URL = "mysql+mysqlconnector://username:password@localhost:3306/database_name"

# Support Email
SUPPORT_EMAIL=your_support_email@gmail.com

# Payment Gateway Configuration (M-Pesa)
MERCHANT_UID=your_merchant_uid
API_USER_ID=your_api_user_id
API_KEY=your_api_key

# Google OAuth Configuration
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
GOOGLE_JAVASCRIPT_ORIGIN=http://localhost:5173
FRONTEND_URL=http://localhost:5173

# JWT and Email Configuration
SECRET_KEY=your_jwt_secret_key_here
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_app_password

# Super Admin Configuration
SUPERADMIN_EMAIL=your_superadmin_email@gmail.com
SUPERADMIN_PASSWORD=your_superadmin_password
```

#### 🔑 Environment Variables Explanation:

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | MySQL database connection string | ✅ |
| `SUPPORT_EMAIL` | Email address for customer support | ✅ |
| `MERCHANT_UID` | M-Pesa merchant unique identifier | ✅ |
| `API_USER_ID` | M-Pesa API user ID | ✅ |
| `API_KEY` | M-Pesa API authentication key | ✅ |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | ✅ |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | ✅ |
| `GOOGLE_REDIRECT_URI` | OAuth callback URL | ✅ |
| `GOOGLE_JAVASCRIPT_ORIGIN` | Frontend origin for OAuth | ✅ |
| `FRONTEND_URL` | Frontend application URL | ✅ |
| `SECRET_KEY` | JWT token signing secret | ✅ |
| `EMAIL_HOST` | SMTP server host | ✅ |
| `EMAIL_PORT` | SMTP server port | ✅ |
| `EMAIL_USER` | Email account username | ✅ |
| `EMAIL_PASSWORD` | Email app password (not regular password) | ✅ |
| `SUPERADMIN_EMAIL` | Super admin login email | ✅ |
| `SUPERADMIN_PASSWORD` | Super admin login password | ✅ |

#### 📝 Important Notes:
- **Never commit your `.env` file to Git** - it's already in `.gitignore`
- Use **App Passwords** for Gmail (not your regular password)
- Generate a strong `SECRET_KEY` for JWT tokens
- Ensure your database is running and accessible
- Set up Google OAuth credentials in Google Cloud Console

### ▶️ Run locally:
```bash
git clone https://github.com/Abdinasir-Osman/SmartPhone_Backend.git
cd SmartPhone_Backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
# Create and configure your .env file (see Environment Setup section above)
uvicorn app.main:app --reload
