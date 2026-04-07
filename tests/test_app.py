"""
This module contains the test suite for the Flask application's product
endpoints. It uses pytest and the Flask test client to send HTTP requests to
the application and assert the responses, ensuring the API behaves as expected.
"""

import io
import os
import pytest
from flask import Flask
from flask.testing import FlaskClient

# Import the application factory and the database instance
from app import create_app, db


@pytest.fixture
def app() -> Flask:
    """
    A pytest fixture that creates and configures a new app instance for each
    test function.

    - Creates an app instance using the `create_app` factory.
    - Passes a configuration dictionary to `create_app` to override defaults:
        - `TESTING` is enabled to activate Flask's test mode.
        - `SQLALCHEMY_DATABASE_URI` is set to an in-memory SQLite database
          to ensure test isolation and prevent touching the development
          database.
        - It also creates a temporary directory for `UPLOAD_FOLDER`.
    - Creates the database schema within the application context.
    - Yields the configured app instance to the test.
    - After the test completes, it drops the database schema and cleans up the
      upload folder.

    :yield: A configured Flask application instance for testing.
    """
    # Create a temporary directory for uploads
    # This ensures that our tests don't leave files on the system
    temp_dir = os.path.join(os.path.dirname(__file__), "temp_uploads")
    os.makedirs(temp_dir, exist_ok=True)

    # Define the test-specific configuration
    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "UPLOAD_FOLDER": temp_dir,  # Override the upload folder
    }

    # Create a new app instance using the factory, passing the test config
    app = create_app(config_override=test_config)

    # The app_context is required for Flask extensions like SQLAlchemy to work
    with app.app_context():
        # Create all database tables based on the models
        db.create_all()

        # Yield the app instance to the test function
        yield app

        # Teardown: drop all tables and remove the temp upload folder
        db.drop_all()
        # Clean up the temporary directory
        for f in os.listdir(temp_dir):
            os.remove(os.path.join(temp_dir, f))
        os.rmdir(temp_dir)


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    """
    A pytest fixture that provides a test client for the application.

    This fixture depends on the `app` fixture to get a configured app
    instance.

    :param app: The Flask application instance provided by the `app` fixture.
    :return: A Flask test client for making simulated requests to the app.
    """
    return app.test_client()


def test_get_config(client: FlaskClient) -> None:
    """
    GIVEN a GET request to the /config endpoint.
    WHEN the request is sent.
    THEN the server must respond with a 200 OK and a JSON object containing
         the application's business rules.
    """
    # Action: Send a GET request to the /config endpoint.
    response = client.get("/config")

    # Assert: Verify the HTTP status code is 200 (OK).
    assert response.status_code == 200

    # Assert: Verify the response data is a JSON object.
    config_data = response.json
    assert isinstance(config_data, dict)

    # Assert: Verify the presence and types of the expected keys.
    assert "allowed_extensions" in config_data
    assert isinstance(config_data["allowed_extensions"], list)

    assert "max_name_length" in config_data
    assert isinstance(config_data["max_name_length"], int)

    assert "max_description_length" in config_data
    assert isinstance(config_data["max_description_length"], int)

    assert "patterns" in config_data
    assert isinstance(config_data["patterns"], dict)

    # Assert: Verify some expected values.
    assert "jpg" in config_data["allowed_extensions"]
    assert "pdf" in config_data["allowed_extensions"]
    assert config_data["max_name_length"] == 128

def test_get_products_empty(client: FlaskClient) -> None:
    """
    GIVEN a fresh, empty in-memory database (as set up by the fixtures).
    WHEN a GET request is sent to the /products endpoint.
    THEN the server must respond with a 200 OK status code and an empty JSON
         list.
    """
    # 1. Action: Send a GET request to the /products endpoint.
    response = client.get("/products")

    # 2. Assertion: Verify the HTTP status code is 200 (OK).
    assert response.status_code == 200, (
        f"Expected status code 200, but got {response.status_code}"
    )

    # 3. Assertion: Verify the response body is an empty JSON list.
    assert response.json == [], f"Expected empty list, got {response.json}"


def test_create_product(client: FlaskClient) -> None:
    """
    GIVEN a fresh, empty in-memory database.
    WHEN a POST request is sent to the /products endpoint with valid data.
    THEN the server must respond with a 201 Created status code, return the
         newly created product's data, and the product should exist in the
         database.
    """
    # Arrange: Define the data for the new product.
    product_data = {
        "name": "Test Laptop",
        "description": "A powerful laptop for testing.",
        "price": 1500.75,
        "quantity": 10,
    }

    # Action: Send a POST request to create the product.
    response = client.post("/products", data=product_data)

    # Assert: Verify the HTTP status code is 201 (Created).
    assert response.status_code == 201, (
        f"Expected status code 201, but got {response.status_code}"
    )

    # Assert: Verify the response data matches the created product.
    response_data = response.json
    assert response_data is not None
    assert response_data["id"] == 1
    assert response_data["name"] == product_data["name"]
    assert response_data["price"] == product_data["price"]
    assert response_data["quantity"] == product_data["quantity"]

    # Verification: Fetch the product to confirm it was saved.
    get_response = client.get("/products/1")
    assert get_response.status_code == 200
    assert get_response.json is not None
    assert get_response.json["name"] == product_data["name"]


def test_create_product_with_file(client: FlaskClient, app: Flask) -> None:
    """
    GIVEN a POST request to /products with valid data and a file.
    WHEN the request is sent with multipart/form-data.
    THEN the server must respond with 201, save the file, and store the
         filepath.
    """
    # Arrange: Prepare the form data and the file to upload.
    # The file is a simple in-memory binary stream.
    file_content = b"this is a test file content"
    product_data = {
        "name": "Product with File",
        "description": "A test description",
        "price": 199.99,
        "quantity": 10,
        "file": (io.BytesIO(file_content), "test_file.txt"),
    }

    # Action: Send the POST request with content_type for file uploads.
    response = client.post(
        "/products",
        data=product_data,
        content_type="multipart/form-data"
    )

    # Assert: Verify the HTTP status code is 201 (Created).
    assert response.status_code == 201
    response_data = response.json
    assert response_data is not None
    assert "filepath" in response_data
    assert response_data["filepath" ] is not None
    # Check that the filename is part of the stored path
    assert "test_file.txt" in response_data["filepath"]

    # Verification: Check if the file was saved to the UPLOAD_FOLDER.
    # We need the app context to safely access app.config.
    with app.app_context():
        # Construct the full path to where the file should be
        file_basename = os.path.basename(response_data["filepath"])
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], file_basename)
        assert os.path.exists(filepath)


def test_get_single_product(client: FlaskClient) -> None:
    """
    GIVEN a database with one product.
    WHEN a GET request is sent to /products/<id> with that product's ID.
    THEN the server must respond with 200 OK and the correct product data.
    """
    # Arrange: Create a product to fetch.
    product_data = {
        "name": "Another Test Product",
        "description": "A test description",
        "price": 99.99,
        "quantity": 5
    }
    post_response = client.post("/products", data=product_data)
    assert post_response.status_code == 201
    created_product_id = post_response.json["id"]

    # Action: Send a GET request to the specific product's endpoint.
    response = client.get(f"/products/{created_product_id}")

    # Assert: Verify the status code is 200 (OK).
    assert response.status_code == 200, (
        f"Expected status code 200, but got {response.status_code}"
    )

    # Assert: Verify the data matches the created product.
    response_data = response.json
    assert response_data is not None
    assert response_data["id"] == created_product_id
    assert response_data["name"] == product_data["name"]
    assert response_data["price"] == product_data["price"]


def test_get_nonexistent_product(client: FlaskClient) -> None:
    """
    GIVEN a clean database.
    WHEN a GET request is sent to a nonexistent product ID.
    THEN the server must respond with a 404 Not Found status.
    """
    # Action: Request a product ID that is unlikely to exist.
    response = client.get("/products/999")

    # Assert: Verify the status code is 404 (Not Found).
    assert response.status_code == 404, (
        f"Expected status code 404, but got {response.status_code}"
    )


def test_update_product(client: FlaskClient) -> None:
    """
    GIVEN a database with one product.
    WHEN a PUT request is sent to /products/<id> with new data.
    THEN the server must respond with 200 OK and the product's data must be
         updated.
    """
    # Arrange: Create an initial product.
    initial_data = {
        "name": "Old Keyboard",
        "description": "A test description",
        "price": 50.00,
        "quantity": 20
    }
    post_response = client.post("/products", data=initial_data)
    assert post_response.status_code == 201
    product_id = post_response.json["id"]

    # Arrange: Define the updated data.
    updated_data = {
        "name": "New Mechanical Keyboard",
        "price": 120.50,
        "quantity": 15
    }

    # Action: Send a PUT request to update the product.
    put_response = client.put(f"/products/{product_id}", data=updated_data)

    # Assert: Verify the PUT request was successful and returned updated data.
    assert put_response.status_code == 200
    put_response_data = put_response.json
    assert put_response_data["name"] == updated_data["name"]
    assert put_response_data["price"] == updated_data["price"]
    assert put_response_data["quantity"] == updated_data["quantity"]

    # Verification: Fetch the product to confirm the update in the database.
    get_response = client.get(f"/products/{product_id}")
    assert get_response.status_code == 200
    fetched_data = get_response.json
    assert fetched_data["name"] == updated_data["name"]
    assert fetched_data["price"] == updated_data["price"]
    assert fetched_data["quantity"] == updated_data["quantity"]


def test_delete_product(client: FlaskClient) -> None:
    """
    GIVEN a database with one product.
    WHEN a DELETE request is sent to /products/<id>.
    THEN the server must respond with 204 No Content and the product must be
         deleted.
    """
    # Arrange: Create a product to be deleted.
    product_data = {
        "name": "To Be Deleted",
        "description": "A test description",
        "price": 10.00,
        "quantity": 1
    }
    post_response = client.post("/products", data=product_data)
    assert post_response.status_code == 201
    product_id = post_response.json["id"]

    # Action: Send a DELETE request.
    delete_response = client.delete(f"/products/{product_id}")

    # Assert: Verify the deletion was successful.
    assert delete_response.status_code == 204

    # Verification: Try to fetch the deleted product.
    get_response = client.get(f"/products/{product_id}")
    assert get_response.status_code == 404


def test_delete_product_with_file(client: FlaskClient, app: Flask) -> None:
    """
    GIVEN a product with an associated file.
    WHEN a DELETE request is sent to the product's endpoint.
    THEN the server must respond with 204, and delete both the product and
         the file.
    """
    # Arrange: Create a product with a file.
    product_data = {
        "name": "Product with File to Delete",
        "description": "A test description",
        "price": 50.00,
        "quantity": 1,
        "file": (
            io.BytesIO(b"this file should be deleted"),
            "delete_me.txt"
        ),
    }
    post_response = client.post(
        "/products",
        data=product_data,
        content_type="multipart/form-data"
    )
    assert post_response.status_code == 201
    post_data = post_response.json
    product_id = post_data["id"]

    # We need the app context to get the full path of the file
    with app.app_context():
        file_basename = os.path.basename(post_data["filepath"])
        filepath = os.path.join(app.config["UPLOAD_FOLDER"], file_basename)

    # Pre-condition check: ensure the file exists before deletion
    assert os.path.exists(filepath)

    # Action: Send a DELETE request.
    delete_response = client.delete(f"/products/{product_id}")

    # Assert: Verify the deletion was successful.
    assert delete_response.status_code == 204

    # Verification: Try to fetch the deleted product.
    get_response = client.get(f"/products/{product_id}")
    assert get_response.status_code == 404

    # Verification: Check if the file was deleted from the filesystem.
    assert not os.path.exists(filepath)


def test_update_nonexistent_product(client: FlaskClient) -> None:
    """
    GIVEN a clean database.
    WHEN a PUT request is sent to a nonexistent product ID.
    THEN the server must respond with a 404 Not Found status.
    """
    # Action: Request to update a product ID that does not exist.
    response = client.put("/products/999", data={"name": "Nonexistent"})

    # Assert: Verify the status code is 404 (Not Found).
    assert response.status_code == 404, (
        f"Expected status code 404, but got {response.status_code}"
    )


def test_delete_nonexistent_product(client: FlaskClient) -> None:
    """
    GIVEN a clean database.
    WHEN a DELETE request is sent to a nonexistent product ID.
    THEN the server must respond with a 404 Not Found status.
    """
    # Action: Request to delete a product ID that does not exist.
    response = client.delete("/products/999")

    # Assert: Verify the status code is 404 (Not Found).
    assert response.status_code == 404, (
        f"Expected status code 404, but got {response.status_code}"
    )


def test_create_product_with_invalid_data(client: FlaskClient) -> None:
    """
    GIVEN a POST request to the /products endpoint.
    WHEN the request data contains invalid data types for price or quantity.
    THEN the server must respond with a 400 Bad Request status.
    """
    # Arrange: Data with price as a string, which is invalid.
    invalid_data = {
        "name": "Invalid Product",
        "description": "A test description",
        "price": "not-a-number",  # Invalid data type
        "quantity": 5,
    }

    # Action: Send the POST request.
    response = client.post("/products", data=invalid_data)

    # Assert: Verify the status code is 400 (Bad Request).
    assert response.status_code == 400
    assert "error" in response.json
    assert "Invalid format for price or quantity" in response.json["error"]


def test_create_product_missing_fields(client: FlaskClient) -> None:
    """
    GIVEN a POST request to the /products endpoint.
    WHEN the request data is missing a required field (e.g., name).
    THEN the server must respond with a 400 Bad Request status.
    """
    # Arrange: Data missing the 'name' field.
    incomplete_data = {"price": 100.00, "quantity": 10}

    # Action: Send the POST request.
    response = client.post("/products", data=incomplete_data)

    # Assert: Verify the status code is 400 (Bad Request).
    assert response.status_code == 400
    assert "error" in response.json
    assert "Missing required fields" in response.json["error"]

def test_update_product_with_new_file(client: FlaskClient, app: Flask) -> None:
    """
    GIVEN a product that already has an associated file.
    WHEN a PUT request is sent to the product's endpoint with a new file.
    THEN the server must respond with 200 OK, replace the file, delete the
         old one, and update the filepath.
    """
    # Arrange: Create a product with an initial file.
    initial_file_content = b"old file content"
    initial_product_data = {
        "name": "Product with a file",
        "description": "A test description",
        "price": 100.00,
        "quantity": 10,
        "file": (io.BytesIO(initial_file_content), "old_file.txt"),
    }
    post_response = client.post(
        "/products",
        data=initial_product_data,
        content_type="multipart/form-data",
    )
    assert post_response.status_code == 201
    initial_data = post_response.json
    product_id = initial_data["id"]

    # Store the path of the old file for later verification
    with app.app_context():
        old_file_basename = os.path.basename(initial_data["filepath"])
        old_filepath = os.path.join(
            app.config["UPLOAD_FOLDER"], old_file_basename
        )
    assert os.path.exists(old_filepath)

    # Arrange: Prepare the new file and update data.
    new_file_content = b"new file content"
    update_data = {
        "name": "Updated Product Name",
        "file": (io.BytesIO(new_file_content), "new_file.txt"),
    }

    # Action: Send the PUT request to update the product with the new file.
    put_response = client.put(
        f"/products/{product_id}",
        data=update_data,
        content_type="multipart/form-data",
    )

    # Assert: Verify the request was successful.
    assert put_response.status_code == 200
    updated_data = put_response.json
    assert "new_file.txt" in updated_data["filepath"]
    assert "old_file.txt" not in updated_data["filepath"]

    # Verification: Check filesystem for new file and absence of old file.
    with app.app_context():
        new_file_basename = os.path.basename(updated_data["filepath"])
        new_filepath = os.path.join(
            app.config["UPLOAD_FOLDER"], new_file_basename
        )
        assert os.path.exists(new_filepath)
        assert not os.path.exists(old_filepath)


def test_add_file_to_product_without_file(
    client: FlaskClient, app: Flask
) -> None:
    """
    GIVEN a product that was created without a file.
    WHEN a PUT request is sent to the product's endpoint with a new file.
    THEN the server must respond with 200 OK, add the file, and update the
         filepath.
    """
    # Arrange: Create a product without a file.
    initial_product_data = {
        "name": "Product initially without a file",
        "description": "A test description",
        "price": 250.00,
        "quantity": 5,
    }
    post_response = client.post("/products", data=initial_product_data)
    assert post_response.status_code == 201
    initial_data = post_response.json
    product_id = initial_data["id"]
    assert initial_data["filepath"] is None

    # Arrange: Prepare the new file.
    new_file_content = b"just adding this file"
    update_data = {
        "file": (io.BytesIO(new_file_content), "added_file.txt"),
    }

    # Action: Send the PUT request to add the file to the product.
    put_response = client.put(
        f"/products/{product_id}",
        data=update_data,
        content_type="multipart/form-data",
    )

    # Assert: Verify the request was successful.
    assert put_response.status_code == 200
    updated_data = put_response.json
    assert updated_data["filepath"] is not None
    assert "added_file.txt" in updated_data["filepath"]

    # Verification: Check if the new file exists on the filesystem.
    with app.app_context():
        new_file_basename = os.path.basename(updated_data["filepath"])
        new_filepath = os.path.join(
            app.config["UPLOAD_FOLDER"], new_file_basename
        )
        assert os.path.exists(new_filepath)


@pytest.mark.parametrize(
    "invalid_data, error_message",
    [
        # Price validation
        (
            {"name": "Test", "description": "A test description", "price": -10, "quantity": 10},
            "Price must be greater than zero",
        ),
        (
            {"name": "Test", "description": "A test description", "price": 0, "quantity": 10},
            "Price must be greater than zero",
        ),
        # Quantity validation
        (
            {"name": "Test", "description": "A test description", "price": 10, "quantity": -1},
            "Quantity cannot be negative",
        ),
        # Name validation
        (
            {"name": "", "description": "A test description", "price": 10, "quantity": 10},
            "Name cannot be empty",
        ),
        (
            {"name": "a" * 129, "description": "A test description", "price": 10, "quantity": 10},
            "Name exceeds maximum length of 128 characters",
        ),
        (
            {"name": "Invalid!Name", "description": "A test description", "price": 10, "quantity": 10},
            "Name contains an invalid character: '!'. Use only letters, numbers, spaces, and underscores.",
        ),
        # Description validation
        (
            {
                "name": "Test",
                "description": "b" * 257,
                "price": 10,
                "quantity": 10,
            },
            "Description exceeds maximum length of 256 characters",
        ),
        (
            {
                "name": "Test",
                "description": "Invalid$Desc",
                "price": 10,
                "quantity": 10,
            },
            (
                "Description contains an invalid character: '$'. Use only letters, numbers, spaces, underscores, periods, and commas."
            ),
        ),
    ],
)
def test_create_product_invalid_values(
    client: FlaskClient, invalid_data: dict, error_message: str
) -> None:
    """
    GIVEN a POST request with invalid values for product fields.
    WHEN the price is zero/negative, quantity is negative, or strings are
         invalid.
    THEN the server must respond with a 400 Bad Request status.
    """
    # Action: Send the POST request with the invalid data.
    response = client.post("/products", data=invalid_data)

    # Assert: Check for a 400 status and the specific error message.
    assert response.status_code == 400, (
        f"Failed on: {invalid_data}. Expected 400, got {response.status_code}"
    )
    assert "error" in response.json
    assert error_message in response.json["error"]


@pytest.mark.parametrize(
    "malicious_filename, error_message",
    [
        (
            "../../../etc/passwd",
            "Filename contains invalid characters or path traversal.",
        ),
        (
            "file!@#.txt",
            "Filename contains an invalid character: '!'. Use only letters, numbers, underscores, and hyphens for the name.",
        ),
        (
            "script.sh",
            ("Invalid file extension. Allowed extensions are: gif, jpeg, jpg, "
            "pdf, png, txt."),
        ),
        (".sh", "Filename must have a name part."),
    ],
)
def test_create_product_with_malicious_filename(
    client: FlaskClient, malicious_filename: str, error_message: str
) -> None:
    """
    GIVEN a POST request with a malicious or invalid filename.
    WHEN the request is sent.
    THEN the server must reject it with a 400 Bad Request status.
    """
    product_data = {
        "name": "Malicious File Product",
        "description": "A test description",
        "price": 99.99,
        "quantity": 1,
        "file": (io.BytesIO(b"malicious content"), malicious_filename),
    }
    response = client.post(
        "/products", data=product_data, content_type="multipart/form-data"
    )
    assert response.status_code == 400
    assert "error" in response.json
    assert error_message in response.json["error"]


@pytest.mark.parametrize(
    "fake_content, filename", 
    [
        (b"\xff\xd8\xff\xe0 and the rest is garbage", "fake.jpg"),
        (b"\x89PNG\r\n\x1a\n and the rest is garbage", "fake.png"),
        (b"GIF89a and the rest is garbage", "fake.gif"),
        (b"%PDF-1.5 and the rest is garbage", "fake.pdf"),
        (b"\x80\x81\x82", "invalid_utf8.txt"),
    ],
)
def test_create_product_with_invalid_file_content(
    client: FlaskClient, fake_content: bytes, filename: str
) -> None:
    """
    GIVEN a file with the correct magic bytes but invalid structure.
    WHEN a POST request is sent with this file.
    THEN the server must reject it with a 400 Bad Request because the
         structural validation will fail.
    """
    product_data = {
        "name": "Fake File Product",
        "description": "A test description",
        "price": 99.99,
        "quantity": 1,
        "file": (io.BytesIO(fake_content), filename),
    }
    response = client.post(
        "/products", data=product_data, content_type="multipart/form-data"
    )
    assert response.status_code == 400
    assert "File content does not match the file extension" in response.json["error"]

@pytest.mark.parametrize(
    "fake_content, filename", 
    [
        (b"\xff\xd8\xff\xe0 and the rest is garbage", "fake.jpg"),
        (b"\x89PNG\r\n\x1a\n and the rest is garbage", "fake.png"),
        (b"GIF89a and the rest is garbage", "fake.gif"),
        (b"%PDF-1.5 and the rest is garbage", "fake.pdf"),
        (b"\x80\x81\x82", "invalid_utf8.txt"),
    ],
)
def test_update_product_with_invalid_file_content(
    client: FlaskClient, fake_content: bytes, filename: str
) -> None:
    """
    GIVEN a product that already exists.
    WHEN a PUT request is sent with a file that has correct magic bytes but
         invalid structure.
    THEN the server must reject it with a 400 Bad Request.
    """
    # Arrange: Create an initial product without a file
    post_response = client.post(
        "/products",
        data={"name": "Test Product", "description": "A test description", "price": 10, "quantity": 10}
    )
    assert post_response.status_code == 201
    product_id = post_response.json["id"]

    # Action: Attempt to update the product with a malicious file
    update_data = {"file": (io.BytesIO(fake_content), filename)}
    response = client.put(
        f"/products/{product_id}",
        data=update_data,
        content_type="multipart/form-data",
    )

    # Assert: The request should be rejected
    assert response.status_code == 400
    assert "File content does not match the file extension" in response.json["error"]
