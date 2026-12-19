# Ma RentNow — Morocco Rental Platform (Django)

Web platform for long-term property rentals in Morocco, combining direct landlord listings with aggregated offers scraped from **Mubawab**, **Avito**, and **Mitula**.
## Features

* **Multi-source listings:** Aggregates external rental ads alongside internal landlord publications in a single catalog
* **Search & filtering:** Filter by city/neighborhood, property type, price range, surface area, rooms, standing, and amenities, with pagination
* **Interactive map:** Displays property locations using Leaflet.js and OpenStreetMap
* **Role-based workflows:** Supports visitors (`Visiteur`), tenants (`Locataire`), property owners (`Propriétaire`), and administrators (`Admin`)
* **Accounts & moderation:** User registration/authentication, profile management, listing CRUD, ratings/reviews, comments, complaints, and notifications
* **Real-time messaging:** Instant tenant–owner chat powered by WebSockets and Django Channels
* **Scraping & data prep:** Python collection pipelines using `requests`, `BeautifulSoup`, `Selenium`, `pandas`, and `Pillow` (`.webp` to `.jpg` conversion, deduplication, rate limiting)
## Tech Stack

* **Backend:** Python, Django, Django Channels (WebSockets)
* **Frontend:** HTML5, CSS3, JavaScript, Leaflet.js
* **Data & scraping:** `requests`, `BeautifulSoup` (`bs4`), `Selenium`, `pandas`, `Pillow`
* **Database (per report):** SQLite / MySQL
* **Tooling:** VS Code, Jupyter Notebook, Git/GitHub, Visual Paradigm, GanttProject

## Project Structure

Adjust the paths below to match the exact layout in `Hiba2500/morocco-rental-platform-django`:

```text
morocco-rental-platform-django/
├── manage.py
├── requirements.txt
├── <django_project>/        # settings.py, urls.py, asgi.py / wsgi.py
├── <apps>/                  # accounts, listings, messaging, moderation, notifications
├── scrapers/                # Mubawab, Avito, and Mitula collection & cleaning scripts
├── templates/
└── static/
