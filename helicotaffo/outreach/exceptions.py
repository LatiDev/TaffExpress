from rest_framework import status
from rest_framework.exceptions import APIException


class AlreadyApplied(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "An application was already sent to this company."


class MissingConfiguration(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


class ResumeRenderError(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "LaTeX compilation failed."
