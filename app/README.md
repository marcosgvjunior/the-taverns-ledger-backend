# Application Documentation (MVP)

This document describes the architecture, components, and operation of the Minimum Viable Product (MVP) for the backend application.

## 1. Project Overview

The project consists of a RESTful API developed with **Flask**, a Python micro-framework. It serves as the backend for a product management system, providing endpoints for Create, Read, Update, and Delete (CRUD) operations.

The focus of the MVP is to provide a functional and well-structured foundation, using the following technologies:

-   **Flask:** For creating the web server and routing HTTP requests.
-   **Flask-SQLAlchemy:** For interacting with the database through an ORM (Object-Relational Mapper), facilitating data manipulation.
-   **SQLite:** As the database system, ideal for development and simplicity, and configured to be easily swappable with a more robust DBMS like PostgreSQL or MySQL.

## 2. File Structure

The application is organized as follows within the `app/` directory:

-   **`__init__.py`:** The entry point of the application module. It contains the **application factory (`create_app`)**, which is responsible for initializing and configuring the Flask instance. This approach allows creating multiple application instances with different configurations, which is essential for testing.

-   **`models.py`:** Contains the definition of the `Product` and `Category` data models. This file represents the database schema and defines its fields and relationships.

-   **`routes.py`:** Defines the API endpoints and the logic for handling HTTP requests, such as managing products and handling file uploads.

## 3. API Functionality

The API manages the `Product` and `Category` entities through the following endpoints:

### `Product` Model

| Field         | Type          | Description                                                     |
|---------------|---------------|---------------------------------------------------------------|
| `id`          | Integer       | Unique identifier (Primary Key).                         |
| `name`        | String        | Product name.                                              |
| `description` | String        | Detailed product description (**required**).             |
| `price`       | Float         | Product price.                                             |
| `quantity`    | Integer       | Stock quantity.                                        |
| `filepath`    | String        | Path to the file associated with the product (optional).       |
| `created_at`  | DateTime      | Timestamp of when the product was created (automatic).        |
| `category_id` | Integer       | Foreign key to the `Category` model (optional).        |


### `Category` Model

Represents the category of a product, typically inferred from the file type.

| Field         | Type          | Description                                     |
|---------------|---------------|-------------------------------------------------|
| `id`          | Integer       | Unique identifier (Primary Key).         |
| `name`        | String        | Name of the category (e.g., 'Image', 'Document').  |

#### Relationship

There is a **one-to-many** relationship between `Category` and `Product`. A `Category` can have multiple `Products`, but a `Product` belongs to, at most, one `Category`.

### Endpoints

-   **`GET /config`**
    -   **Description:** Returns a configuration object with the backend's business rules. Serves as a **single source of truth** for the frontend to dynamically adapt.
    -   **Response (200 OK):** An object containing `allowed_extensions`, validation `patterns`, and the `seed_products`.

-   **`GET /products`**
    -   **Description:** Returns a list of all registered products.
    -   **Response (200 OK):** `[{"id": 1, "name": "..."}, ...]`

-   **`POST /products`**
    -   **Description:** Creates a new product. It accepts data in `multipart/form-data` format. The `description` field is required.
    -   **Automatic Logic:** If a file is uploaded, the product's category is **automatically** created or associated based on the file extension.
    -   **Request Body:** `name`, `description`, `price`, `quantity`, `file` (optional).
    -   **Response (201 Created):** `{"id": 1, "name": "..."}`
    -   **Error Responses:** `400 Bad Request` if required fields are missing or data is invalid.

-   **`GET /products/<id>`**
    -   **Description:** Returns the details of a specific product.
    -   **Response (200 OK):** `{"id": 1, "name": "..."}`
    -   **Error Response:** `404 Not Found` if the product does not exist.

-   **`PUT /products/<id>`**
    -   **Description:** Updates an existing product. It can also be used to add or change a product's file.
    -   **Automatic Logic:** If the `file` is changed, the product's category is **automatically updated** to reflect the new file type.
    -   **Request Body:** `name`, `price`, `quantity`, etc.
    -   **Response (200 OK):** `{"id": 1, "name": "..."}` (with the updated data).
    -   **Error Response:** `404 Not Found` if the product does not exist.

-   **`DELETE /products/<id>`**
    -   **Description:** Deletes a product. If there is an associated file, it is also removed from the file system.
    -   **Response (204 No Content):** Empty response, indicating success.
    -   **Error Response:** `404 Not Found` if the product does not exist.

## 5. Next Steps and Improvements

-   **Authentication and Authorization:** Implement a login system to protect the creation, update, and deletion endpoints.
-   **Pagination:** Implement pagination on the `GET /products` route to handle large volumes of data efficiently.
