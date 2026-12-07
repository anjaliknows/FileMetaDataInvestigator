
import hashlib
import hmac
import re


# ==========================================================
# STEP 1: CALCULATE FILE HASHES
# ==========================================================

def calculate_file_hashes(file_path, chunk_size=1024 * 1024):
    """
    Calculate MD5 and SHA-256 hashes of a file.

    The file is processed in chunks instead of being
    loaded entirely into memory.

    Args:
        file_path: Path of the evidence file.
        chunk_size: Number of bytes read in each iteration.
                    Default is 1 MB.

    Returns:
        Dictionary containing MD5, SHA-256 and file size.
    """

    result = {

        "readable": False,

        "file_size_bytes": None,

        "md5": None,

        "sha256": None,

        "warnings": []

    }

    # Validate chunk size
    if not isinstance(chunk_size, int) or chunk_size <= 0:

        result["warnings"].append(
            "Invalid chunk size. It must be a positive integer."
        )

        return result

    try:

        # Create hash objects
        md5_hash = hashlib.md5()

        sha256_hash = hashlib.sha256()

        total_bytes = 0

        # Open evidence file in binary read mode
        with open(file_path, "rb") as evidence_file:

            while True:

                # Read one chunk of data
                chunk = evidence_file.read(chunk_size)

                # Stop when the end of the file is reached
                if not chunk:
                    break

                # Update both hash calculations
                md5_hash.update(chunk)

                sha256_hash.update(chunk)

                # Track total bytes processed
                total_bytes += len(chunk)

        # Store extraction results
        result["readable"] = True

        result["file_size_bytes"] = total_bytes

        result["md5"] = md5_hash.hexdigest()

        result["sha256"] = sha256_hash.hexdigest()

        return result

    except (OSError, TypeError, ValueError) as error:

        result["warnings"].append(
            f"File hashing failed: {type(error).__name__}"
        )

        return result


# ==========================================================
# STEP 2: VERIFY SHA-256 FILE INTEGRITY
# ==========================================================

def verify_file_integrity(file_path, expected_sha256):
    """
    Verify a file by comparing its calculated SHA-256
    hash with a previously recorded reference hash.

    Returns:
        Verification status and calculated hash.
    """

    result = {

        "readable": False,

        "verified": None,

        "expected_sha256": expected_sha256,

        "calculated_sha256": None,

        "status": "NOT VERIFIED",

        "warnings": []

    }

    # Validate the reference hash
    if not isinstance(expected_sha256, str):

        result["warnings"].append(
            "The reference SHA-256 hash must be a string."
        )

        return result

    expected_sha256 = expected_sha256.strip().lower()

    if not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):

        result["warnings"].append(
            "Invalid SHA-256 reference hash. "
            "A SHA-256 hash must contain 64 hexadecimal characters."
        )

        return result

    # Calculate the current file hash
    hash_result = calculate_file_hashes(file_path)

    if not hash_result["readable"]:

        result["warnings"].extend(
            hash_result["warnings"]
        )

        return result

    calculated_sha256 = hash_result["sha256"]

    result["readable"] = True

    result["calculated_sha256"] = calculated_sha256

    # Compare the reference hash with the current hash
    matches = hmac.compare_digest(
        expected_sha256,
        calculated_sha256
    )

    result["verified"] = matches

    if matches:

        result["status"] = "INTEGRITY VERIFIED"

    else:

        result["status"] = "INTEGRITY MISMATCH"

    return result


# ==========================================================
# END OF FILE INTEGRITY MODULE
# ==========================================================
