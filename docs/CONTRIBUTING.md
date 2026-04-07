# Guiding Engineering Principles

The design of this codebase is a deliberate exercise in software craftsmanship. The following principles are not just guidelines; they are strictly enforced.

## Database Architecture and Philosophy

While this MVP uses SQLite, the architectural principles are universal and directly applicable to robust database systems like PostgreSQL, as discussed in the course materials (`DocsSprint1/2026-03-07_sprint1_databases_aulas1a3_texto_plano_unificado_AUDITADO.txt`). Our architecture is built upon these foundational concepts.

### Why use an ORM (Object-Relational Mapper)?

We intentionally use **Flask-SQLAlchemy**, an **O**bject-**R**elational **M**apper (ORM), instead of writing raw SQL in Python, for several critical reasons:

1.  **Security (SQL Injection Protection)**: The ORM automatically parameterizes our queries, treating all user input strictly as data, never as executable commands. This is our primary defense against SQL injection attacks.
2.  **Database Portability**: Our Python code is database-agnostic. We can switch from SQLite to PostgreSQL by changing only the connection string, not our application logic.
3.  **Productivity and Readability**: Python-centric code (`Product.query.filter_by(...)`) is often more concise and readable than embedding raw SQL strings, keeping the focus on business logic.
4.  **Maintainability**: The Python model classes (e.g., `class Product`) become the **single source of truth** for the database schema, simplifying modifications and migrations.

### DDL, DML, and CRUD Operations

- **DDL (**D**ata **D**efinition **L**anguage)**: These commands define the database structure. In our project, the `Product` class in `models.py` is our DDL. The `db.create_all()` command interprets this class to generate the `CREATE TABLE` SQL statement.

- **DML (**D**ata **M**anipulation **L**anguage)**: These commands manage the data. Our API routes implement DML via **C**reate, **R**ead, **U**pdate, **D**elete (CRUD) operations. 

### SQLAlchemy to SQL Equivalence Map

| SQLAlchemy Command (Python Example) | Equivalent SQL Command | CRUD Operation |
| ----------------------------------- | ---------------------- | -------------- |
| `db.session.add(product)`           | `INSERT INTO products ...` | **C**reate         |
| `Product.query.all()`               | `SELECT * FROM products` | **R**ead           |
| `Product.query.filter_by(id=1)`     | `SELECT * FROM products WHERE id = ?` | **R**ead |
| `product.price = 99` (with commit)  | `UPDATE products SET price = ? WHERE ...` | **U**pdate |
| `db.session.delete(product)`        | `DELETE FROM products WHERE ...` | **D**elete |
| `db.session.commit()`               | `COMMIT;`              | (Applies Tx)   |
| `db.session.rollback()`             | `ROLLBACK;`            | (Aborts Tx)    |

### ACID Properties

Our transaction management relies on SQLAlchemy's session to ensure **A**tomicity, **C**onsistency, **I**solation, and **D**urability (ACID).
- **Atomicity**: `db.session.commit()` treats all pending operations as a single unit. If any part fails, the entire transaction is rolled back with `db.session.rollback()`.
- **Consistency**: `try...except` blocks for `SQLAlchemyError` ensure that a failed transaction is rolled back, leaving the database in a valid state.
- **Isolation & Durability**: These are guaranteed by the underlying database engine (e.g., SQLite), which SQLAlchemy leverages.

## Object-Oriented Programming (OOP)

Our approach to OOP is guided by the core concepts presented in the course materials (`DocsSprint1/2026-03-07_sprint1_oop_aulas2a3_texto_plano_unificado_AUDITADO.txt`). The `Product` class in `models.py` and its usage throughout the application serve as a practical demonstration of these pillars.

- **Encapsulation**: The `Product` class bundles the data (attributes like `name`, `price`) and the behavior that operates on that data (`to_dict()` method) into a single, cohesive unit. This prevents uncontrolled access to the data.

- **Abstraction**: The class provides a simple, high-level interface (`product.name`, `product.price`). We interact with a clear abstraction, hiding the complex details of how the data is managed in the database.

- **Inheritance**: Our `Product` class exemplifies the "is-a" relationship: `class Product(db.Model):`. A `Product` **is a** type of `db.Model`. By inheriting from `db.Model`, our class automatically gains a vast amount of functionality for database interaction (like being queryable) without us having to write that code.

- **Polymorphism**: The SQLAlchemy session (`db.session`) is inherently polymorphic. Methods like `db.session.add()` can operate on any object that conforms to the `db.Model` interface. If we added a `Customer` model, we could use the exact same `db.session.add(new_customer)` command. The session does not need to know the specific type of object it's handling.

### Object Relationships: Association, Aggregation, and Composition

- **Association**: This is a "uses-a" relationship where objects have independent lifecycles. For example, a route function in `routes.py` **uses** the `Product` model to perform its tasks (e.g., `Product.query.all()`), but they are distinct and independent parts of the system.
- **Aggregation**: This is a "has-a" relationship where the "part" can exist independently of the "whole". While not in our current model, if we had a `Category` class, a `Product` would have a `Category`, but the `Category` ("Potions") could exist even if no products were assigned to it.
- **Composition**: This is a strong "has-a" relationship where the "part" cannot exist without the "whole". In our project, the relationship between a `Product` and its uploaded file demonstrates this. When a `Product` is deleted, its corresponding file is also deleted; the file's existence is *composed* within the product's lifecycle.

## SOLID Principles as a Foundation

SOLID principles are five design guidelines intended to make software designs more understandable, flexible, and maintainable.

### 1. Single-Responsibility Principle (SRP)
A class should have only one reason to change.
- **In our project:** `models.py` only defines data structure, while `routes.py` only handles HTTP request flow.

### 2. Open-Closed Principle (OCP)
Entities should be open for extension, but closed for modification.
- **In our project:** The `create_app` factory is extended with `config_override` for testing, not modified.

### 3. Liskov Substitution Principle (LSP)
A subclass must be substitutable for its superclass.
- **In our project:** `Product` is a subclass of `db.Model`, so it can be used by any `Flask-SQLAlchemy` function that expects a `db.Model` object, like `db.session.add()`.

### 4. Interface Segregation Principle (ISP)
Many client-specific interfaces are better than one general-purpose interface.
- **In our project:** Each route is a small, specific interface for one action (`POST /products`, `DELETE /products/{id}`), rather than having one giant `/product_handler` endpoint.

### 5. Dependency Inversion Principle (DIP)
Depend on abstractions, not on implementations.
- **In our project:** Our routes (high-level) depend on the `db.session` abstraction, not on the concrete SQLite database implementation (low-level). This allows us to change the database without rewriting the routes.

## Code Quality and Metrics

We strive for objectively high-quality code.

- **High Cohesion**: Functions within a module are strongly related and focused on a single area of responsibility. This makes the codebase easier to navigate and understand.
- **Low Coupling**: The core logic is decoupled from external frameworks where possible. This ensures the core algorithms can be reused and are immune to changes in framework APIs.
- **Low Cyclomatic Complexity**: Functions are intentionally kept short and linear. Complex branching, nested loops, and deep if/else chains are avoided. This makes the code easier to read, test, and reason about.
- **No Hidden State**: All functions are explicit about their inputs and outputs. There is no hidden global state, making the system's behavior predictable and deterministic.

## Security Philosophy

A "defense in depth" mindset is applied throughout the application.

- **Allow-List Validation**: For all input validation, we prioritize an "allow-list" over a "block-list" approach. We explicitly define what data and formats are permitted, rejecting everything else. This is a drastically more robust and secure practice than attempting to predict and block all possible malicious inputs.

- **File Content Validation**: We recognize that file extension validation alone is insufficient to guarantee security. As a next step in our security strategy, **file signature analysis** (or "magic number detection") will be implemented to verify the actual content of a file, ensuring an executable cannot be disguised as an image.

## Documentation and Style

Code is written for human understanding first.

- **PEP 8 and `flake8` Compliance**: The codebase strictly adheres to the PEP 8 style guide. We use `flake8` to enforce consistency, with a primary rule: **line length must not exceed 79 characters**.
- **Declarative and Pythonic Code**: We favor declarative approaches, as seen in the routes' validation structure. This makes the code's intent clearer and the logic easier to maintain than nested `if/else` blocks.
- **reStructuredText (reST) Docstrings**: All public modules and functions are documented with comprehensive docstrings using the reST format. This is the standard used by many Python projects and tools like Sphinx.
- **Ready for Sphinx**: The detailed docstrings are written with the intention of being automatically parsed by Sphinx in the future to generate a full, professional documentation website.

## Testability and Test Coverage

The system is designed for correctness, which is verified through testing. We adopt **T**est-**D**riven **D**evelopment (TDD), especially for **edge cases**, to ensure the API behaves predictably and securely under all conditions.

Our current test suite provides the following critical coverage:

#### Data Validation Tests

-   **Invalid Values:** Ensures the API correctly rejects values like `0` or negative numbers for price and quantity.
-   **Malicious Strings:** Tests name and description fields with invalid characters to prevent injection attacks.
-   **Field Size Limits:** Validates size limits for text fields, ensuring overly long inputs are rejected.

#### File Upload Security Tests

-   **Path Traversal:** Attempts to use malicious filenames (e.g., `../../etc/passwd`) to ensure the application is protected from directory traversal attacks.
-   **Invalid File Extensions:** Strictly validates uploads against an allow-list of file extensions.
-   **Malformed Filenames:** Ensures that filenames without a name (e.g., `.txt`) or without an extension are rejected.

#### File Lifecycle Tests

-   **File Replacement:** Verifies that when a product is updated with a new file, the old file is correctly removed from the filesystem.
-   **File Addition:** Confirms that a file can be added to a product that was initially created without one.
