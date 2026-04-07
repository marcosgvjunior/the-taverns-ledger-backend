# Database Documentation

This document serves as the blueprint for the application's database. It was created following a **Design-First** philosophy, by designing the data structure and its architecture *before* implementing the code. It details the conceptual, logical, and physical models, and connects the design to principles of Object-Oriented Programming and Software Engineering.

## 1. Conceptual Model

**Objective:** To represent the main business entities and their relationships at a high level of abstraction.

In this model, we identify two core business entities:
- **`PRODUCT`**: The item being cataloged.
- **`CATEGORY`**: The product's classification, which aids in organization and future analysis.

```mermaid
erDiagram
    PRODUCT {
        string name
        string description
        float price
    }
    CATEGORY {
        string name
    }

    PRODUCT ||--o{ CATEGORY : "is classified as"
```
*Notation: `||--o{` indicates a **One-to-Many** relationship. That is, a Category can contain many Products, but a Product belongs to exactly one Category.*

## 2. Logical Model

**Objective:** To detail the conceptual model by specifying all attributes, logical data types, and the primary (PK) and foreign (FK) keys that implement the relationships.

```mermaid
erDiagram
    PRODUCT {
        int id PK
        string name
        string description
        float price
        string image_filename
        datetime created_at
        int category_id FK
    }
    CATEGORY {
        int id PK
        string name
    }

    PRODUCT ||--o{ CATEGORY : "belongs to"
```
*The foreign key `category_id` in the `PRODUCT` entity is the implementation of the relationship, linking each product to its respective category in the `CATEGORY` table.*

## 3. Physical Model

**Objective:** To describe the exact implementation of the logical model in the chosen RDBMS (Relational Database Management System), which in this case is **SQLite**.

This section presents the SQL code (DDL - Data Definition Language) that will be used to create the tables and their relationships.

```sql
-- Table for product categories
-- This table will store the inferred file types (e.g., 'Image', 'Document', 'Audio').
CREATE TABLE category (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE
);

-- Table for products
CREATE TABLE product (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(128) NOT NULL,
    description VARCHAR(256) NOT NULL,
    price REAL NOT NULL,
    image_filename VARCHAR(255),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    -- The category_id column will be populated by the backend, not the client.
    -- nullable=True allows for product creation even if the category is not inferred.
    category_id INTEGER,
    FOREIGN KEY (category_id) REFERENCES category (id)
);
```

---

## 4. Data Architecture and Applied Concepts

This section details the design decisions and how they connect to theoretical concepts of Software Engineering.

### Data Enrichment

As per the product vision, the `category` will not be information provided by the end-user. Instead, it will be a **derived attribute**, inferred by the business logic in the backend from the `image_filename`'s extension.

- **Example:** If a user uploads `battle_axe.png`, the backend will extract the `.png` extension, identify that it belongs to the "Image" category, and associate the product with that category.

This represents a process of **Data Enrichment**: we are creating a new, valuable layer of information for future analysis (e.g., "how many image products do we have?") from the operational data, without requiring user effort. It's the first step towards building a "data lakehouse" for the project.

### Internal vs. Public Data Contract (API)

An important architectural principle is the strict separation between the internal data structure and the data exposed to the public API (the client/frontend).

New fields like `created_at` and `category_id` are intended for **internal use only** (e.g., for data analysis, auditing, or future backend logic). They are not part of the public-facing contract with the client. This is enforced in two ways:

1.  **Database-Managed Timestamps**: The `created_at` timestamp is not set by the application code. It is handled directly by the database using `DEFAULT CURRENT_TIMESTAMP`. In the SQLAlchemy model, this is represented by `default=db.func.now()`. This ensures accuracy and simplifies the application logic.

2.  **The `to_dict()` Method as a Gatekeeper**: The `Product` model contains a `to_dict()` method. This method is the single source of truth for serializing a Product object into a JSON-compatible dictionary. When a route returns a product to the client, it *always* calls this method. By deliberately excluding `created_at` and `category_id` from the dictionary returned by `to_dict()`, we guarantee they are never exposed to the API, thus maintaining a stable contract with the client and encapsulating the internal schema.

### Database Normalization

Previously, the `product` table was a denormalized "super table." By creating the `CATEGORY` entity separately, we are applying **First Normal Form (1NF)** and **Second Normal Form (2FN)**. We eliminate data redundancy (many products would have the string "Image" repeated) and create a cohesive entity for a single concept (category).

### Object-Oriented Programming (OOP) Concepts

- **Abstraction:** The `Product` and `Category` classes in `models.py` are **abstractions** of real-world entities. They represent the concepts and their attributes in a simplified form within our system.

- **Encapsulation:** The logic for determining and associating a category with a product will be **encapsulated** within the backend. The frontend (the client) does not need to know *how* the category is defined, only that a product exists. This reduces coupling between system components.

- **Association and Dependency:** The relationship between `Product` and `Category` is an **Association**. Specifically, due to our business rule, it's a **Dependency**. A `Product` object does not contain a `Category` object upon its creation; it **depends** on the system's business logic to have its category resolved and associated with it. This design keeps the entities decoupled and the logic centralized.

## Next Steps

With the design documented and implemented, the next steps are focused on validation and deployment:

1.  **Database Migration**: The database schema must be recreated for the changes to take effect.
2.  **API Validation**: The `POST /products` endpoint should be tested via the Swagger UI to ensure the category enrichment logic is working as expected.
3.  **Code Review and Merge**: Once validated, the feature branch should be reviewed and merged into the main branch.
