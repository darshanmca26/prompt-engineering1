
import re
import time
import bcrypt
from collections import defaultdict


# Rate-limiting configuration
MAX_ATTEMPTS = 5
LOCKOUT_DURATION = 60  # Seconds
BCRYPT_ROUNDS = 12

# Store failed attempts for each email
failed_attempts = defaultdict(list)


def validate_email(email: str) -> bool:
    """
    Validate an email address using a regular expression.

    Args:
        email (str): Email address entered by the user.

    Returns:
        bool: True if the email format is valid, otherwise False.
    """
    email_pattern = (
        r"^[a-zA-Z0-9._%+-]+@"
        r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    )

    return bool(re.match(email_pattern, email))


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt with 12 salt rounds.

    Args:
        password (str): Plain-text password entered by the user.

    Returns:
        str: Bcrypt hashed password.

    Raises:
        ValueError: If the password is empty or exceeds bcrypt's
                    72-byte input limit.
    """
    if not password:
        raise ValueError("Password cannot be empty.")

    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Password cannot exceed 72 bytes.")

    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)

    hashed_password = bcrypt.hashpw(
        password_bytes,
        salt
    )

    return hashed_password.decode("utf-8")


def check_rate_limit(email: str) -> tuple:
    """
    Check whether an email address has exceeded the allowed
    number of failed login attempts.

    Args:
        email (str): Email address used for login.

    Returns:
        tuple: (bool, str) indicating whether login is allowed
               and an appropriate status message.
    """
    current_time = time.time()

    # Remove attempts outside the lockout window.
    failed_attempts[email] = [
        attempt
        for attempt in failed_attempts[email]
        if current_time - attempt < LOCKOUT_DURATION
    ]

    if len(failed_attempts[email]) >= MAX_ATTEMPTS:
        remaining_time = int(
            LOCKOUT_DURATION -
            (current_time - failed_attempts[email][0])
        )

        return (
            False,
            f"Account temporarily locked. Try again in "
            f"{remaining_time} seconds."
        )

    return True, "Rate limit check passed."


def record_failed_attempt(email: str) -> None:
    """
    Record a failed login attempt.

    Args:
        email (str): Email address associated with the attempt.

    Returns:
        None
    """
    failed_attempts[email].append(time.time())


def validate_login(email: str, password: str) -> dict:
    """
    Validate user input, check rate limits, and hash the password.

    Args:
        email (str): User's email address.
        password (str): User's plain-text password.

    Returns:
        dict: Contains success status, message, and password hash
              when successful.

    Raises:
        No exceptions are intentionally propagated. Expected
        input errors and unexpected errors are handled internally.
    """
    try:
        # Step 1: Check empty inputs.
        if not email or not password:
            return {
                "success": False,
                "message": "Email and password cannot be empty."
            }

        email = email.strip().lower()

        # Step 2: Validate email.
        if not validate_email(email):
            return {
                "success": False,
                "message": "Invalid email format."
            }

        # Step 3: Check rate limiting.
        allowed, message = check_rate_limit(email)

        if not allowed:
            return {
                "success": False,
                "message": message
            }

        # Step 4: Validate password length.
        if len(password) < 8:
            record_failed_attempt(email)

            return {
                "success": False,
                "message": "Password must contain at least 8 characters."
            }

        # Step 5: Hash password using bcrypt.
        password_hash = hash_password(password)

        # Step 6: Clear failed attempts after success.
        failed_attempts[email].clear()

        return {
            "success": True,
            "message": "Email validated and password hashed successfully.",
            "password_hash": password_hash
        }

    except (ValueError, TypeError, UnicodeError) as error:
        return {
            "success": False,
            "message": f"Input error: {error}"
        }

    except Exception:
        return {
            "success": False,
            "message": "Unexpected error occurred. Please try again."
        }


def main() -> None:
    """
    Main user interface for the login validation program.

    Takes email and password from the user, calls the login
    validation function, and displays the validation results.

    Returns:
        None
    """
    print("=" * 55)
    print("          USER LOGIN VALIDATION SYSTEM")
    print("=" * 55)

    try:
        email = input("\nEnter your email address: ")
        password = input("Enter your password: ")

        print("\nProcessing login...")
        print("-" * 55)

        # Validate login.
        result = validate_login(email, password)

        # Display email validation.
        if email.strip() and validate_email(email.strip()):
            print("[SUCCESS] Email format is valid.")
        else:
            print("[ERROR] Email format is invalid.")

        # Display final result.
        if result["success"]:
            print("[SUCCESS] Password hashed using bcrypt.")
            print("[INFO] Bcrypt salt rounds:", BCRYPT_ROUNDS)

            # Showcase generated password hash.
            print("\nGenerated Password Hash:")
            print(result["password_hash"])

            print("\n" + result["message"])

        else:
            print("\n[ERROR]", result["message"])

        # Display rate-limiting status.
        if email.strip() and validate_email(email.strip()):
            print("\nRate Limiting Information:")
            print("Maximum attempts:", MAX_ATTEMPTS)
            print("Lockout duration:", LOCKOUT_DURATION, "seconds")

            if len(failed_attempts[email.strip().lower()]) > 0:
                print(
                    "Failed attempts:",
                    len(failed_attempts[email.strip().lower()])
                )
            else:
                print("Failed attempts: 0")

    except KeyboardInterrupt:
        print("\nProgram interrupted by user.")

    except Exception:
        print("\nAn unexpected error occurred.")


if __name__ == "__main__":
    main()
