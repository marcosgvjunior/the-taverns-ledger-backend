# Database Verification Guide

This document provides a guide on how to directly inspect the application's database. This process is essential for verifying the integrity of internal data fields that are not exposed through the public API.

## API Contract vs. Data Persistence

As a deliberate design choice, some data fields are managed internally and are not part of the public API contract documented in Swagger. These fields are crucial for internal logic, business analytics, and data integrity but are not intended for client-side manipulation.

Key examples include:

-   `created_at`: An automatic timestamp that records the creation of a product. It is handled by the database layer (`default=db.func.now()`) to ensure data integrity.
-   `category_id`: A foreign key that links a product to a category. This relationship is managed internally based on business logic (e.g., file extension) and is not set directly by the end-user.

Since these fields are not serialized in the `to_dict()` method of the `Product` model, they will not appear in API responses or the Swagger UI. Verifying them requires direct database inspection.

## Direct Database Inspection via `sqlite3`

The most straightforward way to verify the data is to query the SQLite database file directly using the `sqlite3` command-line tool.

The database file, `database.db`, is located in the `backend/instance/` directory.

### Step-by-Step Verification Process

1.  **Navigate to the backend directory** from the project root.

2.  **Launch the `sqlite3` client**, pointing it to the database file. If `sqlite3` is not installed, your operating system will typically prompt you with installation instructions.

    ```bash
    sqlite3 instance/database.db
    ```

3.  **List all tables** to ensure the database schema was created.

    ```sql
    .tables
    ```

    **Expected Output:**
    ```
    category  products
    ```

4.  **Inspect the `products` table schema** to confirm that the `created_at` and `category_id` columns exist and that the foreign key constraint is correctly defined.

    ```sql
    .schema products
    ```

    **Expected Output:**
    ```sql
    CREATE TABLE products (
            id INTEGER NOT NULL, 
            name VARCHAR(128) NOT NULL, 
            description VARCHAR(256) NOT NULL, 
            price FLOAT NOT NULL, 
            quantity INTEGER NOT NULL, 
            filepath VARCHAR(256), 
            created_at DATETIME NOT NULL, 
            category_id INTEGER, 
            PRIMARY KEY (id), 
            UNIQUE (name), 
            FOREIGN KEY(category_id) REFERENCES category (id)
    );
    ```

5.  **Query the data** to check the actual values. A `LEFT JOIN` provides a comprehensive view of products and their associated categories.

    ```sql
    SELECT
        p.id,
        p.name,
        p.filepath,
        p.created_at,
        c.name AS category_name
    FROM products p
    LEFT JOIN category c ON p.category_id = c.id
    LIMIT 5;
    ```
    This query will display the creation timestamp and the linked category name for the last 5 products, proving the internal logic is working as expected.

6.  **Exit the `sqlite3` client**.

    ```sql
    .quit
    ```

This verification method is a standard and powerful debugging practice, allowing developers to confirm the state of the data layer independently of the API or UI layers.
