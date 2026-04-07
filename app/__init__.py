
"""
This module initializes and configures the Flask application.

It uses the "Application Factory" pattern to create and configure an instance
of the application. This allows for greater flexibility for different
configurations (like testing) and improves project organization.
"""

import os
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flasgger import Swagger

# Initialize SQLAlchemy so it can be used by models
db = SQLAlchemy()

# [NEW] Central source for initial product data
INITIAL_PRODUCTS = [
    {'name': 'Healing Potion', 'description': 'Restores 50 health points.', 'price': 10.00, 'quantity': 20, 'filepath': 'potion.png'},
    {'name': 'Long Sword', 'description': 'A reliable iron sword.', 'price': 25.50, 'quantity': 5, 'filepath': None},
    {'name': 'Yew Bow', 'description': 'Perfect for hunters.', 'price': 40.00, 'quantity': 10, 'filepath': 'bow.jpg'},
    {'name': 'Ancient Grimoire', 'description': 'Contains forgotten spells.', 'price': 150.75, 'quantity': 1, 'filepath': None},
    {'name': 'Amulet of Power', 'description': 'Increases strength by 10%.', 'price': 75.00, 'quantity': 3, 'filepath': 'amulet.png'}
]


def create_app(config_override: dict = None) -> Flask:
    """
    Creates and configures an instance of the Flask application.

    This "Application Factory" function is the entry point for creating
    the application. It handles the initialization of extensions and the
    registration of blueprints.

    :param config_override: A dictionary of settings to override the default
                            configuration. This is used primarily for testing.
    :type config_override: dict, optional
    :return: A configured instance of the Flask application.
    :rtype: Flask
    """
    app = Flask(__name__)

    # --- Default Configuration ---
    db_path = os.path.join(app.instance_path, "database.db")
    os.makedirs(app.instance_path, exist_ok=True)
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    # [FIX] Ensure JSON responses are encoded in UTF-8 to support special characters
    app.config['JSON_AS_ASCII'] = False

    upload_folder = os.path.join(app.root_path, "..", "uploads")
    os.makedirs(upload_folder, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = upload_folder
    
    # [NEW] Make the seed data available in the app config for the /config endpoint
    app.config["INITIAL_PRODUCTS"] = INITIAL_PRODUCTS
    
    # [NEW] Flag to control seeding
    app.config["SEED_DATABASE"] = True 

    # --- Override Configuration for Testing ---
    if config_override:
        app.config.update(config_override)

    # --- Initialize Extensions ---
    CORS(app, resources={r"/*": {"origins": "*"}})
    _configure_swagger(app)

    # --- Initialize DB ---
    db.init_app(app)

    # --- Register Blueprints ---
    from .routes import main_blueprint
    app.register_blueprint(main_blueprint)
    
    # --- [NEW] Conditional Seeding Logic ---
    # This block now runs after the app is fully configured and blueprints are registered.
    # It respects the TESTING config and a dedicated SEED_DATABASE flag.
    with app.app_context():
        # We need to import the model here, within the context
        from .models import Product, get_or_create_category
        
        # Create tables
        db.create_all()

        # Seed only if not in testing mode and seeding is enabled
        if not app.config.get("TESTING") and app.config.get("SEED_DATABASE"):
            if not Product.query.first():
                logging.info("Product table is empty, seeding with initial data...")
                
                # [MODIFIED] Create product objects, enriching with categories, in a single expression.
                [db.session.add(Product(**p_data, category=get_or_create_category(p_data.get('filepath')))) for p_data in INITIAL_PRODUCTS]
                
                db.session.commit()
                logging.info("Database has been seeded with initial products.")
            else:
                logging.info("Database already contains data. Skipping seed.")

    return app


def _configure_swagger(app: Flask) -> None:
    """
    Configures the Flasgger extension for API documentation.

    This helper function centralizes the Swagger UI settings, keeping
    the `create_app` function cleaner and adhering to SRP.

    :param app: The Flask application instance to be configured.
    :type app: Flask
    """
    template = {
        "swagger": "2.0",
        "info": {
            "title": "Course MVP API",
            "version": "1.0.0",
            "description": "RESTful API for the course project MVP.",
            "contact": {
                "name": "Development Team",
                "email": "contact@example.com",
            },
            "license": {
                "name": "MIT License",
                "url": "https://opensource.org/licenses/MIT",
            },
        },
        "definitions": {
            "Product": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "description": "The unique identifier of the product.", "example": 1},
                    "name": {"type": "string", "description": "The name of the product.", "example": "Laptop"},
                    "description": {"type": "string", "description": "A short description of the product.", "example": "A powerful and lightweight laptop"},
                    "price": {"type": "number", "format": "float", "description": "The price of the product.", "example": 1200.50},
                    "quantity": {"type": "integer", "description": "The available quantity in stock.", "example": 50},
                    "filepath": {"type": "string", "description": "The path to the associated file.", "example": "uploads/20231027153000_a8b3d4_laptop_specs.pdf"}
                }
            },
            "Config": {
                "type": "object",
                "properties": {
                    "allowed_extensions": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "max_name_length": {"type": "integer"},
                    "max_description_length": {"type": "integer"},
                    "patterns": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "description": {"type": "string"},
                            "filename_base": {"type": "string"}
                        }
                    },
                    "seed_products": {
                        "type": "array",
                        "items": {"$ref": "#/definitions/Product"}
                    }
                }
            }
        }
    }

    app.config["SWAGGER"] = {
        "title": "Course MVP API",
        "uiversion": 3,
        "specs_route": "/apidocs/",
    }

    Swagger(app, template=template)
