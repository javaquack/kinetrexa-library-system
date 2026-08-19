class LibraryException(Exception):
    """Base exception class for the Library Management System."""
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class EntityNotFoundException(LibraryException):
    """Exception raised when a requested database entity is not found."""
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)


class DuplicateEntityException(LibraryException):
    """Exception raised when trying to create a resource that already exists."""
    def __init__(self, message: str = "Resource already exists"):
        super().__init__(message, status_code=409)


class AuthenticationException(LibraryException):
    """Exception raised for credential errors, invalid tokens, etc."""
    def __init__(self, message: str = "Could not validate credentials"):
        super().__init__(message, status_code=401)


class AuthorizationException(LibraryException):
    """Exception raised when a user doesn't have permissions for an operation."""
    def __init__(self, message: str = "Access denied: insufficient permissions"):
        super().__init__(message, status_code=403)


class ValidationException(LibraryException):
    """Exception raised for invalid fields or configuration constraints."""
    def __init__(self, message: str):
        super().__init__(message, status_code=422)


class BorrowLimitExceededException(LibraryException):
    """Exception raised when a member has reached their borrowing threshold."""
    def __init__(self, message: str = "Borrowing limit exceeded"):
        super().__init__(message, status_code=400)


class AccountSuspendedException(LibraryException):
    """Exception raised when a suspended member tries to borrow books."""
    def __init__(self, message: str = "Account is suspended due to unpaid fines or overdue books"):
        super().__init__(message, status_code=403)


class BookNotAvailableException(LibraryException):
    """Exception raised when trying to borrow a book with 0 available copies."""
    def __init__(self, message: str = "No available copies of this book"):
        super().__init__(message, status_code=400)


class ActiveFinesException(LibraryException):
    """Exception raised when trying to borrow books with outstanding unpaid fines."""
    def __init__(self, message: str = "Outstanding fines must be paid before borrowing books"):
        super().__init__(message, status_code=400)
