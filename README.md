# ShelfLog: Personal Library & Reading Analytics Web Application
#### Video Demo: https://youtu.be/jyzHATwvug4
#### Description:

ShelfLog is a full-stack web application built with Python, Flask, SQLite, HTML5, CSS3, and Bootstrap 5 as my final project for Harvard's CS50x 2026. The primary goal of ShelfLog is to provide readers, students, and book enthusiasts with a clean, fast, and self-hosted personal library management tool where they can catalog their physical or digital books, monitor page-by-page reading progress, set annual reading milestones, and visualize their reading habits across genres.

Many existing social book-tracking platforms are cluttered with complex social feeds, advertisements, or slow interfaces when a user simply wants a focused dashboard to log completed books, track current page counts, and maintain personal reflections. ShelfLog solves this problem by offering a streamlined, responsive interface backed by a relational SQLite database with multi-user authentication. Each registered user receives an isolated, private bookshelf where all records, progress metrics, and yearly targets persist securely across sessions.

### Core Features and Functionality

1. **User Authentication & Session Management:** Users can create an account on the `/register` route and log in via `/login`. Passwords are never stored in plaintext; instead, they are hashed using Werkzeug's `generate_password_hash` and verified with `check_password_hash`. Custom `@login_required` route decorators ensure that unauthenticated visitors are redirected safely to the login screen.
2. **Interactive Bookshelf Dashboard (`/`):** The main dashboard displays summary statistic cards for total books, completed titles, cumulative pages read, and a live progress bar tracking progress toward the user's customizable yearly book goal. Books are sorted intelligently so that titles currently marked as *Reading* appear at the top, followed by *Want to Read* and *Completed* titles.
3. **Full CRUD Book Operations & Sample Seeding:** Through a Bootstrap modal (`/add`), users can add new books with title, author, genre, total page count, current pages read, status, a 0–5 star rating, and personal notes. Each book card includes inline controls (`/update/<id>`) to adjust page numbers, star ratings, or reading status on the fly. Automatically, if a user sets the status to *Completed* or enters a page count equal to the book's total pages, the system synchronizes the completion state. For quick evaluation and onboarding, a `/seed` endpoint populates the user's shelf with four curated sample books.
4. **Search, Filtering & Reading Analytics (`/analytics`):** Users can search their library by title or author keyword and filter by reading status simultaneously. The dedicated Analytics view aggregates data using SQL `GROUP BY` queries to break down total books and pages read per genre alongside a ranked list of the user's highest-rated titles.

### File Structure and Architecture

* **`app.py`:** Serves as the central Flask controller. It configures server-side filesystem sessions, initializes the `cs50.SQL` database connection to `shelflog.db`, enforces cache-control headers, and implements all application routes (`/`, `/add`, `/update/<id>`, `/delete/<id>`, `/goal`, `/analytics`, `/seed`, `/login`, `/register`, and `/logout`). All database queries use parameterized placeholders (`?`) to prevent SQL injection.
* **`helpers.py`:** Contains modular utility functions, specifically the `login_required` decorator wrapped with `functools.wraps`, keeping route definitions in `app.py` clean and readable.
* **`shelflog.db`:** The relational SQLite database storing two normalized tables: `users` (storing `id`, unique `username`, password `hash`, and `yearly_goal`) and `books` (storing `id`, foreign key `user_id`, `title`, `author`, `genre`, `total_pages`, `pages_read`, `status`, `rating`, `notes`, and `created_at`), indexed on `user_id` for rapid lookups.
* **`templates/layout.html`:** The master Jinja2 base template integrating Bootstrap 5.3.3 CSS/JS bundles, a responsive navigation bar that adapts dynamically based on login state, dismissible flash alert banners, and a sticky footer.
* **`templates/index.html`:** Renders the user's main dashboard, goal modal, add-book modal, search/filter bar, and responsive card grid with dynamic progress bars and star ratings.
* **`templates/analytics.html`:** Displays aggregated genre breakdowns and top-rated books in structured tables and list groups.
* **`templates/login.html` & `templates/register.html`:** Provide clean, validated authentication forms.
* **`static/styles.css`:** Supplies custom visual refinements on top of Bootstrap, including subtle card elevation shadows, smooth hover transitions, typography tuning, and custom star-rating colors.
* **`requirements.txt`:** Lists all Python dependencies (`cs50`, `Flask`, `Flask-Session`, `Werkzeug`) so the project can be reproduced in any standard Python environment.

### Design Decisions and Trade-offs

During development, I considered storing book categories as a separate normalized `genres` table versus storing them as validated strings constrained by a predefined list (`GENRES`) in `app.py`. Because personal libraries benefit from fast single-query filtering and straightforward `GROUP BY` aggregation without unnecessary multi-table joins for static categories, storing validated genre strings directly in the `books` table offered the best balance of simplicity, data integrity, and query performance. Similarly, placing inline quick-update controls directly on each book card eliminated extra page reloads when logging daily reading progress.
