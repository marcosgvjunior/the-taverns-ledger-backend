
"""
This module defines the database models for the application.

It uses Flask-SQLAlchemy to define the ORM models, which represent the tables
in the database. Each class corresponds to a table, and its attributes
correspond to the columns.
"""

import os
from . import db


#
# Data Definition Language (DDL) & Integrity Constraints
# =======================================================
#
# This Python class is the single source of truth for our database schema.
# It serves as our application's Data Definition Language (DDL).
# When `db.create_all()` is executed, SQLAlchemy translates this class
# into the following SQL CREATE TABLE statement, including all constraints.
#
# CREATE TABLE products (
#     id INTEGER NOT NULL,
#     name VARCHAR(128) NOT NULL,
#     description VARCHAR(256) NOT NULL, -- This is now mandatory
#     price FLOAT NOT NULL,
#     quantity INTEGER NOT NULL,
#     filepath VARCHAR(256),
#     PRIMARY KEY (id),
#     UNIQUE (name)
# );
#
# --- Mapping SQLAlchemy Parameters to SQL Constraints -- -
#
# - `db.Column(db.Integer, ...)` -> `INTEGER`
#   This enforces DOMAIN INTEGRITY. The database will reject any
#   non-integer value for this column.
#
# - `primary_key=True` -> `PRIMARY KEY (id)`
#   This enforces ENTITY INTEGRITY. It ensures every product has a unique,
#   non-null identifier.
#
# - `nullable=False` -> `NOT NULL`
#   This is another facet of DOMAIN INTEGRITY. The database will not allow a
#   row to be created or updated if this field is left empty (NULL).
#
# - `unique=True` -> `UNIQUE (name)`
#   This enforces both ENTITY and DOMAIN INTEGRITY. It guarantees that no two
#   products can have the same name.
#
# - Range/Value Checks (e.g., price > 0):
#   While SQL supports `CHECK` constraints for ranges, we handle these
#   validations in the application layer (in `routes.py`). This allows us to
#   provide clearer, more immediate feedback to the user (e.g., a 400 Bad
#   Request) before even attempting a database write that would fail.
#

class Category(db.Model):
    """
    Represents a category for products.

    Each product can be assigned to one category.

    :cvar id: The unique identifier for the category (Primary Key).
    :cvar name: The name of the category. Must be unique.
    :cvar products: A relationship to the products in this category.
    """
    __tablename__ = "category"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)

    # Relationship to Product
    products = db.relationship('Product', backref='category', lazy=True)

    def __repr__(self) -> str:
        return f"<Category {self.id}: {self.name}>"

class Product(db.Model):
    """
    Represents a product in the inventory.

    The `__tablename__` attribute specifies the table name in the database.
    Each class attribute defines a column in the table.

    :cvar id: The unique identifier for the product (Primary Key).
    :cvar name: The name of the product. Must be unique.
    :cvar description: A short description of the product. Cannot be null.
    :cvar price: The price of the product. Cannot be null.
    :cvar quantity: The available quantity in stock. Defaults to 0.
    :cvar filepath: The path to an associated file stored locally.
    :cvar created_at: The timestamp when the product was created.
    :cvar category_id: The foreign key for the associated category.
    :cvar category: The SQLAlchemy relationship to the parent Category object.
    """

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False, unique=True)
    description = db.Column(db.String(256), nullable=False) # MODIFIED
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    filepath = db.Column(db.String(256), nullable=True)
    
    # New fields as per DATABASE.md
    created_at = db.Column(db.DateTime, nullable=False, default=db.func.now())
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=True)


    def __repr__(self) -> str:
        """
        Provides a developer-friendly string representation of the Product
        object.

        This is useful for debugging purposes.

        :return: A string representation of the product.
        :rtype: str
        """
        return f"<Product {self.id}: {self.name}>"

    def to_dict(self) -> dict:
        """
        Serializes the Product object to a dictionary.

        This method is useful for converting the model instance into a
        JSON-serializable format, which can be sent as a response from an
        API endpoint.

        :return: A dictionary representation of the Product object.
        :rtype: dict
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "price": self.price,
            "quantity": self.quantity,
            "filepath": self.filepath,
        }

# [MODIFIED] New helper function to manage categories
def get_or_create_category(filepath: str | None) -> Category | None:
    """
    Infers the category from the file extension and gets or creates it in the database.
    """
    if not filepath:
        return None

    extension_to_category_map = {
        'png': 'Image', 'jpg': 'Image', 'jpeg': 'Image', 'gif': 'Image',
        'pdf': 'Document',
        'txt': 'Text',
    }

    try:
        extension = filepath.rsplit('.', 1)[-1].lower()
        category_name = extension_to_category_map.get(extension)

        if not category_name:
            return None

        category = Category.query.filter_by(name=category_name).first()
        if category:
            return category
        else:
            new_category = Category(name=category_name)
            db.session.add(new_category)
            return new_category
    except IndexError:
        return None
