# WhatsApp Clone - Real-time Chat Application

This project is a real-time chat application built with Django and Django Channels, designed to mimic some of the core functionalities of WhatsApp. It supports one-to-one messaging, group chats, and file sharing. The application is containerized using Docker for easy setup and deployment.

## Features

*   **User Authentication**: Secure user registration, login, and logout functionality.
*   **One-to-One Chat**: Real-time private messaging between users.
*   **Group Chat**: Users can create and participate in group conversations.
*   **File Sharing**: Send and receive various file types, including images, videos, audio, and documents, with in-browser previews for common media types.
*   **Read Receipts**: See when your messages have been read by the recipient in one-to-one chats (✓✓).
*   **Secure Shareable Links**: Generate unique, temporary links to share files with others.
*   **Responsive UI**: A clean and modern user interface built with Tailwind CSS.

## Tech Stack

*   **Backend**: Python, Django, Django Channels
*   **Frontend**: HTML, Tailwind CSS, JavaScript
*   **Real-time Communication**: WebSockets (via Django Channels) and a fallback HTTP Long-Polling implementation.
*   **ASGI Server**: Gunicorn with Uvicorn workers for running the ASGI application.
*   **Database**: SQLite (default for development).
*   **Containerization**: Docker

## Getting Started

There are two ways to run this project: using Docker (recommended for a consistent environment) or setting it up locally with a Python virtual environment.

### Prerequisites

*   [Git](https://git-scm.com/)
*   [Python 3.11+](https://www.python.org/downloads/)
*   [Docker](https://www.docker.com/products/docker-desktop/) (for the Docker-based setup)

---

### 1. Docker Setup (Recommended)

This is the simplest way to get the application running.

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/YOUR_USERNAME/whatapp-chat.git
    cd whatapp-chat
    ```

2.  **Build the Docker image:**
    This command builds the image using the provided `Dockerfile`, which installs all dependencies.
    ```bash
    docker build -t whatapp-chat .
    ```

3.  **Run the database migrations:**
    Run the Django `migrate` command inside a temporary container.
    ```bash
    docker run --rm -v ./db.sqlite3:/app/db.sqlite3 whatapp-chat python manage.py migrate
    ```

4.  **Run the application:**
    This command starts the application container and maps port 8000 on your host to port 8000 in the container.
    ```bash
    docker run -p 8000:8000 -v ./db.sqlite3:/app/db.sqlite3 -v ./media:/app/media --name whatapp-chat-container whatapp-chat
    ```

The application will be available at http://localhost:8000.

---

### 2. Local Python Environment Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/YOUR_USERNAME/whatapp-chat.git
    cd whatapp-chat
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    # For macOS/Linux
    python3 -m venv venv
    source venv/bin/activate

    # For Windows
    python -m venv venv
    .\venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run database migrations:**
    ```bash
    python manage.py migrate
    ```

5.  **Run the development server:**
    ```bash
    python manage.py runserver
    ```

The application will be available at http://localhost:8000.

## Project Structure

*   `chatapp/`: Contains the main Django project settings, ASGI/WSGI configurations, and root URL routing.
*   `core/`: The primary Django app that handles all core logic, including:
    *   `models.py`: Database models for `Message`, `Group`, etc.
    *   `views.py`: Handles HTTP requests, renders templates, and provides API endpoints.
    *   `consumers.py`: Manages WebSocket connections and real-time logic.
    *   `templates/`: HTML templates for the user interface.
*   `media/`: Directory where user-uploaded files are stored.
*   `Dockerfile`: Instructions for building the production-ready Docker image.
*   `.dockerignore`: Specifies files to exclude from the Docker image.
*   `requirements.txt`: A list of all Python dependencies.