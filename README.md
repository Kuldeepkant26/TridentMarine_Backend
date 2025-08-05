# 🚢 Django Boat Management System

A comprehensive Django REST API for managing boat fleets, crew, maintenance, and operations.

## ⚡ Quick Start

### Local Development
```bash
# Clone and setup
git clone <your-repo>
cd boat_management

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env  # Configure your environment variables

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start development server
python manage.py runserver
```

### 🚀 Deploy to Vercel
1. Push to GitHub
2. Connect GitHub repo to Vercel
3. Set environment variables in Vercel dashboard
4. Deploy!

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for detailed deployment instructions.

## 🔑 Key Features

- **Multi-role User Management** (superadmin/admin/user)
- **Fleet Management** (boats, status, ownership)
- **Maintenance Tracking** (service logs, repair jobs)
- **Document Management** (Cloudinary integration)
- **Crew Management** (roles, status, contact info)
- **Inventory Tracking** (supplies, equipment)
- **Performance Monitoring** (engine hours, fuel, water levels)
- **Lead Management** (customer inquiries)
- **Email Notifications** (automated alerts)

## 📡 API Documentation

Base URL: `/api/`

### Authentication
- `POST /login` - Login with email/password

### Core Resources
- `/users` - User management
- `/boats` - Boat fleet management
- `/service-logs` - Maintenance logs
- `/crew-members` - Crew management
- `/documents` - Document uploads
- `/upload-photo` - Photo management
- `/leads` - Customer leads
- `/admin-dashboard` - Admin analytics

## 🛠️ Tech Stack

- Django 4.2.23
- Django REST Framework
- JWT Authentication
- Cloudinary (file storage)
- SQLite/PostgreSQL
- Email integration

## 📋 Environment Variables

Required:
- `SECRET_KEY`
- `CLOUDINARY_*` (cloud name, API key, secret)

Optional:
- `EMAIL_*` (for notifications)
- `POSTGRES_*` (for production DB)

## 🏃‍♂️ Current Status

✅ **Server Running**: http://127.0.0.1:8000/  
✅ **Ready for Vercel Deployment**  
✅ **All packages installed**  
✅ **Database migrated**  

## 📖 Next Steps

1. Set up your Vercel account
2. Configure environment variables
3. Deploy using the guide above
4. Test your API endpoints
5. Start building your frontend!

---

Built with Django ❤️ Ready for the cloud ☁️
