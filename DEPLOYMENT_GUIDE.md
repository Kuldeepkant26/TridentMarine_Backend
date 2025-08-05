# Django Boat Management - Vercel Deployment Guide

## 📋 Project Overview

This is a comprehensive Django-based boat management system with the following features:

### 🚢 Core Features
- **User Management**: Multi-role system (superadmin, admin, user)
- **Fleet Management**: Track boats, their status, and ownership
- **Maintenance System**: Service logs, repair jobs, mechanical systems
- **Document Management**: Upload and manage boat documents via Cloudinary
- **Photo Management**: Store boat photos with Cloudinary integration
- **Crew Management**: Track crew members and their roles
- **Inventory Management**: Monitor boat supplies and equipment
- **Monitoring Metrics**: Track engine hours, fuel levels, water levels
- **Lead Management**: Handle customer inquiries and leads
- **Email Notifications**: Automated email system for user creation and leads

### 🛠️ Technology Stack
- **Backend**: Django 4.2.23 + Django REST Framework
- **Database**: SQLite (development) / PostgreSQL (production ready)
- **Authentication**: JWT tokens via django-rest-framework-simplejwt
- **File Storage**: Cloudinary for images and documents
- **Email**: SMTP configuration for Gmail
- **API**: RESTful API with comprehensive endpoints

### 📁 Project Structure
```
boat_management/
├── boat_management/          # Main Django project
├── fleet/                    # Core boat management app
├── leads/                    # Lead management app
├── template/email/           # Email templates
├── static/                   # Static files
├── boat_photos/             # Uploaded boat images
├── boat_documents/          # Uploaded documents
├── documents/               # General documents
└── db.sqlite3              # SQLite database
```

## 🚀 Deployment Steps

### 1. Prerequisites
- GitHub account
- Vercel account (free tier available)

### 2. Prepare Your Environment Variables

Create these environment variables in Vercel:

#### Database & Django Settings
```bash
SECRET_KEY=your-secret-key-here
DEBUG=False
```

#### Email Configuration
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=your-email@gmail.com
```

#### Cloudinary Configuration
```bash
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
```

#### PostgreSQL (Optional - for production database)
```bash
POSTGRES_USER=your-username
POSTGRES_PASSWORD=your-password
POSTGRES_DB=your-database-name
POSTGRES_HOST=your-host
POSTGRES_PORT=5432
```

### 3. Deploy to Vercel

#### Option A: From GitHub (Recommended)
1. Push your code to GitHub repository
2. Go to [Vercel Dashboard](https://vercel.com/dashboard)
3. Click "New Project"
4. Import your GitHub repository
5. Add all environment variables in Project Settings
6. Deploy!

#### Option B: Using Vercel CLI
```bash
# Install Vercel CLI
npm i -g vercel

# Login to Vercel
vercel login

# Deploy from project directory
cd /path/to/boat_management
vercel

# Follow the prompts to configure
```

### 4. Post-Deployment Setup

After successful deployment:

1. **Run Migrations**: In Vercel Functions or your deployment logs, Django should automatically run migrations.

2. **Create Superuser**: You'll need to create a superuser through Django admin or API.

3. **Test API Endpoints**: Your API will be available at `https://your-app.vercel.app/api/`

## 🔗 API Endpoints

### Authentication
- `POST /api/login` - User login (returns JWT tokens)

### User Management
- `GET /api/users/list` - List all users (admin+)
- `POST /api/users` - Create new user
- `PUT /api/users/{id}` - Update user
- `DELETE /api/users/{id}` - Delete user (superadmin only)

### Boat Management
- `GET /api/boats` - List boats
- `POST /api/boats` - Create boat
- `GET /api/boats/{id}` - Get boat details
- `PUT /api/boats/{id}` - Update boat
- `DELETE /api/boats/{id}` - Delete boat

### Maintenance & Services
- `GET /api/service-logs` - List service logs
- `POST /api/service-logs` - Create service log
- `GET /api/maintenance-records` - List maintenance records
- `POST /api/maintenance-records` - Create maintenance record

### Documents & Photos
- `GET /api/documents` - List documents
- `POST /api/documents` - Upload document
- `GET /api/upload-photo` - List photos
- `POST /api/upload-photo` - Upload photo

### Other Features
- `GET /api/crew-members` - Crew management
- `GET /api/metrics` - Monitoring metrics
- `GET /api/leads` - Lead management
- `GET /api/admin-dashboard` - Admin dashboard data

## 🔧 Configuration Files Created

1. **vercel.json** - Vercel deployment configuration
2. **app.py** - WSGI application entry point
3. **build_files.sh** - Build script for static files
4. **Updated settings.py** - Production-ready Django settings
5. **Updated requirements.txt** - All necessary Python packages

## 🎯 Environment Variables You Need

Make sure to set these in your Vercel project settings:

### Required
- `SECRET_KEY` - Django secret key
- `CLOUDINARY_CLOUD_NAME` - For file uploads
- `CLOUDINARY_API_KEY` - For file uploads  
- `CLOUDINARY_API_SECRET` - For file uploads

### Optional (for email functionality)
- `EMAIL_HOST_USER` - Your Gmail address
- `EMAIL_HOST_PASSWORD` - App-specific password

## 🚨 Important Notes

1. **Database**: Currently using SQLite for simplicity. For production, consider upgrading to PostgreSQL.

2. **Static Files**: Configured with WhiteNoise for serving static files on Vercel.

3. **File Uploads**: All file uploads (photos/documents) are handled by Cloudinary.

4. **CORS**: Configured to allow requests from Vercel domains.

5. **Security**: Make sure to use strong SECRET_KEY and app passwords for email.

## 🎉 Your Deployment is Ready!

After following these steps, your Django Boat Management API will be live on Vercel and ready to handle requests for boat fleet management, crew tracking, maintenance scheduling, and more!

Access your API at: `https://your-project-name.vercel.app/api/`
Admin panel at: `https://your-project-name.vercel.app/admin/`

## 📞 Support

If you encounter any issues during deployment, check:
1. Vercel deployment logs
2. Environment variables are set correctly
3. All required packages are in requirements.txt
4. Django settings are properly configured
