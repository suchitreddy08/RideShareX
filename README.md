# 🚗 RideShareX – Dynamic Ride Pooling and Surge Pricing Management System

### Smart, Affordable and Efficient Shared Transportation

RideShareX is a web-based ride-sharing platform designed to connect passengers and drivers through an intelligent ride-pooling system. It aims to reduce travel costs, optimize vehicle occupancy, minimize traffic congestion and improve transportation efficiency.

The system also incorporates dynamic surge pricing to adjust ride fares based on demand and availability.

---

## 🌟 Key Features

- 👤 **User Authentication:** Secure registration and login for passengers and drivers.
- 🚘 **Role-Based Dashboards:** Separate dashboards for passengers and drivers.
- 🔍 **Ride Search:** Search for available rides based on pickup location, destination and travel date.
- 🤝 **Ride Pooling:** Allow multiple passengers to share available vehicle seats.
- 📋 **Booking Management:** View and manage ride reservations.
- ❌ **Booking Cancellation:** Passengers can cancel their bookings.
- 💰 **Dynamic Surge Pricing:** Designed to support demand-based fare calculation.
- 🚙 **Vehicle Management:** Store vehicle details and seating capacity.
- 📊 **Database Management:** Store and manage users, rides, vehicles and bookings.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| MySQL | Database management |
| HTML5 | Frontend structure |
| CSS3 | Styling and design |
| JavaScript | Frontend interactivity |
| Bootstrap / Custom CSS | Responsive user interface |
| Git & GitHub | Version control |

---

## 📂 Project Structure

```text
RideShareX/
│
├── app.py
├── requirements.txt
├── .gitignore
│
├── database/
│   └── rideshare.db
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
└── templates/
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── my_bookings.html
    ├── publish_ride.html
    ├── search_results.html
    └── 404.html
```

---

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/SUCHITREDDY08/RideShareX.git
```

### 2. Navigate to the Project Folder

```bash
cd RideShareX
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**

```powershell
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file and configure your Flask secret key and database connection settings.

Do not upload passwords or secret keys to GitHub.

### 7. Configure the Database

Configure the database according to your application's database connection settings and initialize the required tables.

### 8. Run the Application

```bash
python app.py
```

### 9. Open in Browser

```text
http://127.0.0.1:5000
```

---

## 🎯 Project Objectives

- Promote affordable and sustainable transportation.
- Reduce the number of vehicles on roads.
- Improve vehicle seat utilization.
- Provide a convenient ride-booking experience.
- Implement intelligent demand-based pricing.
- Develop a scalable ride-sharing web application.

---

## 🔮 Future Enhancements

- AI-based ride recommendations.
- Real-time GPS tracking.
- Integrated online payment gateway.
- Advanced surge pricing algorithms.
- Google Maps integration.
- Passenger and driver ratings.
- Email and SMS notifications.
- Mobile application integration.

---

## 👨‍💻 Developer

**Developed by:** SUCHITREDDY08

**Project Name:** RideShareX

**Project Type:** College Engineering Mini Project

**Domain:** Web Development | Database Management Systems

---

## 📜 License

This project is developed for educational and academic purposes.

---

### ⭐ If you find this project interesting, consider giving the repository a star!
