"""
This script serves as the main entry point for the Flask application.

It creates the application instance using the factory function, sets up the database,
and runs the development server.

To run the application:
1. Ensure your virtual environment is activated.
2. Execute this script from the `backend` directory: `python run.py`
"""
import os
from app import create_app, db

# Create the Flask application instance
app = create_app()

# The main execution block
if __name__ == "__main__":
    # Use the application context to ensure the app is available
    with app.app_context():
        # Create the database tables if they don't already exist.
        # This is safe to run every time, as it won't re-create existing tables.
        db.create_all()

    # Run the Flask development server.
    # debug=True will enable auto-reloading and an interactive debugger.
    app.run(
        host=os.getenv("FLASK_RUN_HOST", "0.0.0.0"),
        port=int(os.getenv("FLASK_RUN_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "true").lower() == "true",
    )
