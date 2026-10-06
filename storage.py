import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename


def _get_folder(storage_type):
    """
    Return the configured local storage folder
    for a particular type of uploaded file.
    """

    folders = {
        "resume": "UPLOAD_FOLDER",
        "marketplace": "MARKETPLACE_UPLOAD_FOLDER",
        "lost_found": "LOST_FOUND_UPLOAD_FOLDER",
        "society": "SOCIETY_UPLOAD_FOLDER",
        "event_payment": "EVENT_PAYMENT_UPLOAD_FOLDER",
    }

    config_name = folders.get(storage_type)

    if not config_name:
        raise ValueError(
            f"Unknown storage type: {storage_type}"
        )

    return current_app.config[config_name]


def _allowed_extension(filename):
    """
    Check whether the uploaded filename has
    an allowed image extension.
    """

    if not filename:
        return False

    extension = (
        os.path.splitext(filename)[1]
        .lower()
        .lstrip(".")
    )

    allowed = current_app.config.get(
        "ALLOWED_IMAGE_EXTENSIONS",
        set()
    )

    return extension in allowed


def save_file(file, storage_type, prefix=None):
    """
    Save an uploaded file using the configured
    local storage folder.

    Returns only the stored filename.
    """

    if file is None or not file.filename:
        return None

    filename = secure_filename(
        file.filename
    )

    if not filename:
        raise ValueError(
            "Invalid filename."
        )

    extension = (
        os.path.splitext(filename)[1]
        .lower()
    )

    stored_name = (
        f"{uuid.uuid4().hex}"
        f"{extension}"
    )

    if prefix:

        safe_prefix = secure_filename(
            prefix
        )

        if safe_prefix:

            stored_name = (
                f"{safe_prefix}_"
                f"{stored_name}"
            )

    folder = _get_folder(
        storage_type
    )

    os.makedirs(
        folder,
        exist_ok=True
    )

    file.save(
        os.path.join(
            folder,
            stored_name
        )
    )

    return stored_name


def save_image(file, storage_type, prefix=None):
    """
    Save an image after checking its extension.
    """

    if file is None or not file.filename:
        return None

    if not _allowed_extension(
        file.filename
    ):

        raise ValueError(
            "Only JPG, JPEG, PNG and WEBP "
            "images are allowed."
        )

    return save_file(
        file,
        storage_type,
        prefix=prefix
    )


def delete_file(filename, storage_type):
    """
    Delete a stored file safely.

    Missing files are ignored.
    """

    if not filename:
        return False

    folder = _get_folder(
        storage_type
    )

    path = os.path.join(
        folder,
        filename
    )

    if not os.path.isfile(path):
        return False

    try:

        os.remove(path)

        return True

    except OSError:

        return False


def file_exists(filename, storage_type):
    """
    Check whether a stored file exists.
    """

    if not filename:
        return False

    folder = _get_folder(
        storage_type
    )

    path = os.path.join(
        folder,
        filename
    )

    return os.path.isfile(
        path
    )


def get_file_path(filename, storage_type):
    """
    Return the absolute local path of
    a stored file.
    """

    if not filename:
        return None

    folder = _get_folder(
        storage_type
    )

    return os.path.join(
        folder,
        filename
    )