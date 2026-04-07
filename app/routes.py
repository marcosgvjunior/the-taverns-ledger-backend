"""
This module defines the API routes for the application.

It uses a Flask Blueprint to organize the routes. Each route is responsible
for handling a specific API endpoint, processing requests, interacting with
the database models, and returning JSON responses.
"""

import logging
import os
# [MODIFIED] Use the 'regex' library for full Unicode support.
import regex as re
import uuid
from datetime import datetime

from flask import Blueprint, Response, current_app, jsonify, request
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename
from PIL import Image
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from . import db
from .models import Product, Category, get_or_create_category

ALLOWED_EXTENSIONS = {"txt", "pdf", "png", "jpg", "jpeg", "gif"}

# [MODIFIED] Use Unicode property \p{L} to match any letter from any language.
# This requires the 'regex' library, which is now a dependency.
VALID_STRING_PATTERN_REGEX = r"^[\p{L}0-9_ ]+$"
VALID_DESCRIPTION_PATTERN_REGEX = r"^[\p{L}0-9_ .,]+$"
VALID_FILENAME_BASE_PATTERN_REGEX = r"^[a-zA-Z0-9_-]+$"

VALID_STRING_PATTERN = re.compile(VALID_STRING_PATTERN_REGEX)
VALID_DESCRIPTION_PATTERN = re.compile(VALID_DESCRIPTION_PATTERN_REGEX)
VALID_FILENAME_BASE_PATTERN = re.compile(VALID_FILENAME_BASE_PATTERN_REGEX)

ERROR_MESSAGE = "File content does not match the file extension."


# [MODIFIED] This is now a function to include dynamic data
def get_business_rules() -> dict:
    """
    Constructs the business rules dictionary, including seed data.
    """
    return {
        "allowed_extensions": sorted(list(ALLOWED_EXTENSIONS)),
        "max_name_length": 128,
        "max_description_length": 256,
        "patterns": {
            "name": VALID_STRING_PATTERN_REGEX,
            "description": VALID_DESCRIPTION_PATTERN_REGEX,
            "filename_base": VALID_FILENAME_BASE_PATTERN_REGEX,
        },
        "seed_products": current_app.config.get("INITIAL_PRODUCTS", [])
    }


class ValidationError(Exception):
    """
    Raised when a request payload fails validation.
    """


class FileHandlingError(Exception):
    """
    Raised when a file operation fails.
    """


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

main_blueprint = Blueprint("main", __name__)


@main_blueprint.route("/config", methods=["GET"])
def get_config() -> tuple[Response, int]:
    """
    Provide frontend configuration and business rules.
    ---
    tags:
      - Configuration
    summary: Get application business rules and initial data.
    description: >
      Returns a JSON object with business rules and initial seed data for the client-side
      application. This allows the frontend to dynamically adapt to backend
      rules and have a set of initial products for mock mode.
    produces:
      - application/json
    responses:
      200:
        description: Configuration data retrieved successfully.
        schema:
          $ref: '#/definitions/Config'
    """
    return jsonify(get_business_rules()), 200


def is_valid_string(input_string: str) -> bool:
    """
    Check if a string contains only allowed characters (including Unicode letters).

    :param input_string: The string to validate.
    :type input_string: str
    :return: True if the string is valid, False otherwise.
    :rtype: bool
    """
    return VALID_STRING_PATTERN.match(input_string) is not None


def is_valid_description(input_string: str) -> bool:
    """
    Check if a description contains only allowed characters (including Unicode letters).

    :param input_string: The string to validate.
    :type input_string: str
    :return: True if the string is valid, False otherwise.
    :rtype: bool
    """
    return VALID_DESCRIPTION_PATTERN.match(input_string) is not None


def is_valid_filename(filename: str) -> tuple[bool, str]:
    """
    Validate a filename using security and format rules.

    The validation order is important to return the expected error message.

    :param filename: The filename to validate.
    :type filename: str
    :return: A tuple containing a boolean and a message.
    :rtype: tuple[bool, str]
    """
    if "/" in filename or "\\" in filename:
        return False, "Filename contains invalid characters or path traversal."

    allowed_ext_str = ", ".join(sorted(ALLOWED_EXTENSIONS))
    extension_error = (
        "Invalid file extension. Allowed extensions are: "
        f"{allowed_ext_str}."
    )

    if "." not in filename:
        return False, extension_error

    name_part, ext_part = filename.rsplit(".", 1)

    if not name_part:
        return False, "Filename must have a name part."

    if ext_part.lower() not in ALLOWED_EXTENSIONS:
        return False, extension_error

    # [MODIFIED] Check for invalid characters and provide a specific error message.
    match = VALID_FILENAME_BASE_PATTERN.match(name_part)
    if not match:
        invalid_char_match = re.search(r'[^a-zA-Z0-9_-]', name_part)
        char = invalid_char_match.group(0) if invalid_char_match else ""
        
        error_message = (
            f"Filename contains an invalid character: '{char}'. "
            "Use only letters, numbers, underscores, and hyphens for the name."
        )
        return False, error_message

    return True, "Filename is valid."


def validate_file_content(file_storage: FileStorage) -> None:
    """
    Validate that the file's content is structurally valid for its extension.

    This uses robust libraries like Pillow and pypdf to parse the file.
    If parsing fails, the file is considered invalid.

    :param file_storage: Uploaded file object from Flask.
    :raises ValidationError: If the file content is invalid.
    """
    extension = file_storage.filename.rsplit(".", 1)[-1].lower()
    stream = file_storage.stream

    # Always rewind the stream after any read operations
    try:
        if extension in ["jpg", "jpeg", "png", "gif"]:
            try:
                # Image.open() fully parses the image, ensuring it's valid.
                with Image.open(stream) as img:
                    img.verify()  # This checks for file integrity
            except Exception as exc:  # Catches all Pillow errors
                raise ValidationError(ERROR_MESSAGE) from exc

        elif extension == "pdf":
            try:
                # PdfReader will fail if the PDF is malformed.
                PdfReader(stream)
            except (PdfReadError, TypeError, KeyError, ValueError) as exc:
                raise ValidationError(ERROR_MESSAGE) from exc

        elif extension == "txt":
            try:
                # Read a chunk and try to decode it.
                stream.read(1024).decode("utf-8")
            except UnicodeDecodeError as exc:
                raise ValidationError(ERROR_MESSAGE) from exc

    finally:
        stream.seek(0)


def generate_unique_filename(filename: str) -> str:
    """
    Generate a unique filename.

    Example:
        'photo.jpg' becomes '20231027153000_a8b3d4_photo.jpg'

    :param filename: The original filename.
    :type filename: str
    :return: A unique filename.
    :rtype: str
    """
    prefix = (
        f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_"
        f"{uuid.uuid4().hex[:6]}"
    )
    return f"{prefix}_{filename}"


def ensure_upload_folder() -> str:
    """
    Ensure the upload folder exists and return its path.

    :return: The upload folder path.
    :rtype: str
    """
    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)
    return upload_folder


def build_upload_path(filepath: str) -> str:
    """
    Build the absolute filesystem path for a stored relative filepath.

    :param filepath: The stored relative filepath.
    :type filepath: str
    :return: The absolute filesystem path.
    :rtype: str
    """
    return os.path.join(
        current_app.config["UPLOAD_FOLDER"],
        os.path.basename(filepath),
    )


def remove_file_if_exists(file_path: str | None) -> None:
    """
    Remove a file if it exists.

    :param file_path: The absolute path of the file to remove.
    :type file_path: str | None
    """
    if file_path and os.path.exists(file_path):
        os.remove(file_path)


def parse_price(value: str) -> float:
    """
    Parse a price value.

    :param value: The raw value from the request.
    :type value: str
    :return: The parsed price.
    :rtype: float
    :raises ValidationError: If the value cannot be parsed.
    """
    try:
        return float(value)
    except ValueError as exc:
        raise ValidationError(
            "Invalid format for price or quantity. They must be numbers."
        ) from exc


def parse_quantity(value: str) -> int:
    """
    Parse a quantity value.

    :param value: The raw value from the request.
    :type value: str
    :return: The parsed quantity.
    :rtype: int
    :raises ValidationError: If the value cannot be parsed.
    """
    try:
        return int(value)
    except ValueError as exc:
        raise ValidationError(
            "Invalid format for price or quantity. They must be numbers."
        ) from exc


def validate_name(name: str | None) -> None:
    """
    Validate a product name.

    :param name: The name to validate.
    :type name: str | None
    :raises ValidationError: If the name is invalid.
    """
    if name is None:
        return

    rules = [
        (not name.strip(), "NAME_EMPTY"),
        (len(name) > 128, "NAME_TOO_LONG"),
        (not is_valid_string(name), "NAME_INVALID_CHAR"),
    ]

    error_code = next((code for condition, code in rules if condition), None)

    if error_code:
        # [MODIFIED] Use a dictionary to map error codes to messages or lambdas
        # for dynamic message generation, avoiding multiple ifs.
        def get_invalid_char_message(pattern, text, allowed_chars):
            invalid_char_match = re.search(pattern, text)
            char = invalid_char_match.group(0) if invalid_char_match else "unknown"
            return f"Name contains an invalid character: '{char}'. Use only {allowed_chars}."

        error_messages = {
            "NAME_EMPTY": "Name cannot be empty",
            "NAME_TOO_LONG": "Name exceeds maximum length of 128 characters",
            "NAME_INVALID_CHAR": lambda: get_invalid_char_message(
                r"[^\p{L}0-9_ ]", name, "letters, numbers, spaces, and underscores"
            ),
        }

        message = error_messages.get(error_code)
        if callable(message):
            message = message()
        
        raise ValidationError(message)


def validate_description(description: str | None) -> None:
    """
    Validate a product description.

    :param description: The description to validate.
    :type description: str | None
    :raises ValidationError: If the description is invalid.
    """
    # [MODIFIED] The check for whether the description is required is handled elsewhere.
    if description is None:
        return

    # [MODIFIED] Use error codes in rules and build specific messages dynamically.
    rules = [
        (not description.strip(), "DESC_EMPTY"),
        (len(description) > 256, "DESC_TOO_LONG"),
        (not is_valid_description(description), "DESC_INVALID_CHAR"),
    ]

    error_code = next((code for condition, code in rules if condition), None)

    if error_code:
        # [MODIFIED] Use a dictionary for clean, scalable error message handling.
        def get_invalid_char_message(pattern, text, allowed_chars):
            invalid_char_match = re.search(pattern, text)
            char = invalid_char_match.group(0) if invalid_char_match else "unknown"
            return f"Description contains an invalid character: '{char}'. Use only {allowed_chars}."

        error_messages = {
            "DESC_EMPTY": "Description cannot be empty",
            "DESC_TOO_LONG": "Description exceeds maximum length of 256 characters",
            "DESC_INVALID_CHAR": lambda: get_invalid_char_message(
                r"[^\p{L}0-9_ .,]",
                description,
                "letters, numbers, spaces, underscores, periods, and commas",
            ),
        }
        
        message = error_messages.get(error_code)
        if callable(message):
            message = message()

        raise ValidationError(message)


def validate_price(price: float | None) -> None:
    """
    Validate a product price.

    :param price: The price to validate.
    :type price: float | None
    :raises ValidationError: If the price is invalid.
    """
    if price is not None and price <= 0:
        raise ValidationError("Price must be greater than zero")


def validate_quantity(quantity: int | None) -> None:
    """
    Validate a product quantity.

    :param quantity: The quantity to validate.
    :type quantity: int | None
    :raises ValidationError: If the quantity is invalid.
    """
    if quantity is not None and quantity < 0:
        raise ValidationError("Quantity cannot be negative")


def validate_product_fields(
    *,
    name: str | None = None,
    description: str | None = None,
    price: float | None = None,
    quantity: int | None = None,
) -> None:
    """
    Validate product fields.

    :param name: The product name.
    :type name: str | None
    :param description: The product description.
    :type description: str | None
    :param price: The product price.
    :type price: float | None
    :param quantity: The product quantity.
    :type quantity: int | None
    :raises ValidationError: If any field is invalid.
    """
    validators = (
        lambda: validate_name(name),
        lambda: validate_description(description),
        lambda: validate_price(price),
        lambda: validate_quantity(quantity),
    )

    for validator in validators:
        validator()


def parse_create_payload(form_data) -> dict:
    """
    Parse and validate a create payload.

    :param form_data: The request form data.
    :return: A parsed payload dictionary.
    :rtype: dict
    :raises ValidationError: If the payload is invalid.
    """
    # [MODIFIED] Description is now a required field.
    required_fields = ["name", "description", "price", "quantity"]

    if not all(field in form_data for field in required_fields):
        raise ValidationError(
            f"Missing required fields: {required_fields}"
        )

    payload = {
        "name": form_data["name"],
        "description": form_data["description"],
        "price": parse_price(form_data["price"]),
        "quantity": parse_quantity(form_data["quantity"]),
    }

    validate_product_fields(**payload)
    return payload


def parse_update_payload(form_data) -> dict:
    """
    Parse and validate an update payload.

    :param form_data: The request form data.
    :return: A parsed payload dictionary.
    :rtype: dict
    :raises ValidationError: If the payload is invalid.
    """
    field_parsers = {
        "name": lambda value: value,
        "description": lambda value: value,
        "price": parse_price,
        "quantity": parse_quantity,
    }

    payload = {
        key: field_parsers[key](value)
        for key, value in form_data.items()
        if key in field_parsers
    }

    validate_product_fields(
        name=payload.get("name"),
        description=payload.get("description"),
        price=payload.get("price"),
        quantity=payload.get("quantity"),
    )

    return payload


def store_uploaded_file(file_storage: FileStorage) -> tuple[str | None, str | None]:
    """
    Store an uploaded file.

    :param file_storage: The uploaded file object.
    :return: A tuple with relative filepath and absolute saved path.
    :rtype: tuple[str | None, str | None]
    :raises ValidationError: If the filename is invalid.
    :raises FileHandlingError: If the file cannot be saved.
    """
    if not file_storage or not file_storage.filename:
        return None, None

    is_valid, message = is_valid_filename(file_storage.filename)
    if not is_valid:
        raise ValidationError(message)

    validate_file_content(file_storage)

    original_filename = secure_filename(file_storage.filename)
    if not original_filename:
        raise ValidationError("Invalid or empty filename")

    upload_folder = ensure_upload_folder()
    unique_filename = generate_unique_filename(original_filename)
    absolute_path = os.path.join(upload_folder, unique_filename)

    try:
        file_storage.save(absolute_path)
    except IOError as exc:
        raise FileHandlingError("Failed to save file.") from exc

    relative_path = os.path.join("uploads", unique_filename)
    return relative_path, absolute_path


def prepare_updated_file(
    product: Product,
    file_storage,
) -> tuple[str | None, str | None]:
    """
    Prepare a new uploaded file for a product update.

    :param product: The product being updated.
    :type product: Product
    :param file_storage: The uploaded file object.
    :return: A tuple with the new saved file path and the old file path.
    :rtype: tuple[str | None, str | None]
    :raises ValidationError: If the filename is invalid.
    :raises FileHandlingError: If the file cannot be saved.
    """
    if not file_storage or not file_storage.filename:
        return None, None

    old_file_path = (
        build_upload_path(product.filepath)
        if product.filepath
        else None
    )

    relative_path, new_file_path = store_uploaded_file(file_storage)
    product.filepath = relative_path

    return new_file_path, old_file_path


@main_blueprint.route("/products", methods=["GET"])
def get_products() -> tuple[Response, int]:
    """
    Retrieve all products.
    ---
    tags:
      - Products
    summary: Get all products.
    description: Returns a list of all products in the inventory.
    produces:
      - application/json
    responses:
      200:
        description: A list of products.
        schema:
          type: array
          items:
            $ref: '#/definitions/Product'
    """
    try:
        # SQL: SELECT * FROM products;
        products = Product.query.all()
        return jsonify([product.to_dict() for product in products]), 200
    except SQLAlchemyError as e:
        logging.error(f"Database error on GET /products: {e}")
        return jsonify({"error": "A database error occurred."}), 500


@main_blueprint.route("/products", methods=["POST"])
def create_product() -> tuple[Response, int]:
    """
    Create a new product, optionally with a file upload.
    ---
    tags:
      - Products
    summary: Add a new product to the inventory.
    consumes:
      - multipart/form-data
    parameters:
      - name: name
        in: formData
        type: string
        required: true
        description: Name of the product.
      - name: description
        in: formData
        type: string
        required: true
        description: Description of the product.
      - name: price
        in: formData
        type: number
        required: true
        description: Price of the product.
      - name: quantity
        in: formData
        type: integer
        required: true
        description: Quantity in stock.
      - name: file
        in: formData
        type: file
        required: false
        description: The file to upload.
    produces:
      - application/json
    responses:
      201:
        description: Product created successfully.
        schema:
          $ref: '#/definitions/Product'
      400:
        description: Bad request (e.g., missing fields, invalid data).
      500:
        description: Internal server error.
    """
    saved_file_path = None

    try:
        payload = parse_create_payload(request.form)
        filepath, saved_file_path = store_uploaded_file(
            request.files.get("file")
        )

        # [MODIFIED] Get or create category based on file extension
        category = get_or_create_category(filepath)

        new_product = Product(
            name=payload["name"],
            description=payload["description"],
            price=payload["price"],
            quantity=payload["quantity"],
            filepath=filepath,
            category=category  # [MODIFIED] Associate with category
        )

        # SQL: INSERT INTO products (name, ..., filepath) VALUES (?, ..., ?);
        db.session.add(new_product)
        db.session.commit()  # SQL: COMMIT;
        logging.info(
            f"Product created: {new_product.id} - {new_product.name}"
        )
        return jsonify(new_product.to_dict()), 201

    except ValidationError as e:
        logging.warning(f"Create product failed: {e}")
        return jsonify({"error": str(e)}), 400
    except FileHandlingError as e:
        logging.error(f"Failed to save file during product creation: {e}")
        return jsonify({"error": str(e)}), 500
    except SQLAlchemyError as e:
        db.session.rollback()  # SQL: ROLLBACK;
        logging.error(f"DB error during product creation: {e}")

        try:
            remove_file_if_exists(saved_file_path)
        except IOError as cleanup_error:
            logging.warning(
                "Could not delete file after failed create operation: "
                f"{cleanup_error}"
            )

        error_msg = (
            "A database error occurred while creating the product."
        )
        return jsonify({"error": error_msg}), 500


@main_blueprint.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id: int) -> tuple[Response, int]:
    """
    Retrieve a single product by its ID.
    ---
    tags:
      - Products
    summary: Get a single product by ID.
    parameters:
      - in: path
        name: product_id
        required: true
        type: integer
        description: The ID of the product to retrieve.
    produces:
      - application/json
    responses:
      200:
        description: Product details.
        schema:
          $ref: '#/definitions/Product'
      404:
        description: Product not found.
    """
    # SQL: SELECT * FROM products WHERE id = ?;
    product = db.get_or_404(Product, product_id)
    return jsonify(product.to_dict()), 200


@main_blueprint.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id: int) -> tuple[Response, int]:
    """
    Update an existing product.
    ---
    tags:
      - Products
    summary: Update a product by ID.
    consumes:
      - multipart/form-data
    parameters:
      - in: path
        name: product_id
        required: true
        type: integer
        description: The ID of the product to update.
      - name: name
        in: formData
        type: string
        required: false
        description: Name of the product.
      - name: description
        in: formData
        type: string
        required: false
        description: Description of the product.
      - name: price
        in: formData
        type: number
        required: false
        description: Price of the product.
      - name: quantity
        in: formData
        type: integer
        required: false
        description: Quantity in stock.
      - name: file
        in: formData
        type: file
        required: false
        description: The file to upload.
    produces:
      - application/json
    responses:
      200:
        description: Product updated successfully.
        schema:
          $ref: '#/definitions/Product'
      400:
        description: Bad request (e.g., invalid data format).
      404:
        description: Product not found.
      500:
        description: Internal server error.
    """
    # SQL: SELECT * FROM products WHERE id = ?;
    product = db.get_or_404(Product, product_id)

    saved_file_path = None
    old_file_path = None
    original_filepath = product.filepath

    try:
        payload = parse_update_payload(request.form)

        for field, value in payload.items():
            setattr(product, field, value)

        saved_file_path, old_file_path = prepare_updated_file(
            product,
            request.files.get("file"),
        )

        # [MODIFIED] If the filepath has changed, update the category as well.
        if product.filepath != original_filepath:
            product.category = get_or_create_category(product.filepath)

        # SQL: UPDATE products SET name = ?, ..., WHERE id = ?;
        db.session.commit()
        logging.info(f"Product updated: {product.id} - {product.name}")

        try:
            remove_file_if_exists(old_file_path)
        except IOError as cleanup_error:
            logging.warning(
                f"Could not delete old file {old_file_path}: "
                f"{cleanup_error}"
            )

        return jsonify(product.to_dict()), 200

    except ValidationError as e:
        logging.warning(f"Update product {product_id} failed: {e}")
        return jsonify({"error": str(e)}), 400
    except FileHandlingError as e:
        logging.error(
            f"Failed to save new file for product {product_id}: {e}"
        )
        return jsonify({"error": "Failed to save new file."}), 500
    except SQLAlchemyError as e:
        db.session.rollback()
        product.filepath = original_filepath
        logging.error(f"DB error during product {product_id} update: {e}")

        try:
            remove_file_if_exists(saved_file_path)
        except IOError as cleanup_error:
            logging.warning(
                "Could not delete new file after failed update operation: "
                f"{cleanup_error}"
            )

        error_msg = (
            "A database error occurred while updating the product."
        )
        return jsonify({"error": error_msg}), 500


@main_blueprint.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id: int) -> tuple[Response, int]:
    """
    Delete a product.
    ---
    tags:
      - Products
    summary: Delete a product by ID.
    parameters:
      - in: path
        name: product_id
        required: true
        type: integer
        description: The ID of the product to delete.
    responses:
      204:
        description: Product deleted successfully. No content.
      404:
        description: Product not found.
      500:
        description: Internal server error.
    """
    # SQL: SELECT * FROM products WHERE id = ?;
    product = db.get_or_404(Product, product_id)

    file_path = (
        build_upload_path(product.filepath)
        if product.filepath
        else None
    )

    try:
        # SQL: DELETE FROM products WHERE id = ?;
        db.session.delete(product)
        db.session.commit()
        logging.info(f"Product deleted: {product_id}")

        try:
            remove_file_if_exists(file_path)
        except IOError as cleanup_error:
            logging.warning(
                f"Could not delete file {file_path} during deletion "
                f"of product {product_id}: {cleanup_error}"
            )

        return Response(status=204)
    except SQLAlchemyError as e:
        db.session.rollback()
        logging.error(f"DB error during product {product_id} deletion: {e}")
        error_msg = (
            "A database error occurred while deleting the product."
        )
        return jsonify({"error": error_msg}), 500
