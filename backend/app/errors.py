"""Erreurs API : toutes les réponses d'erreur ont le même format JSON.

    {"error": {"code": "validation_error", "message": "...", "details": {"champ": "..."}}}
"""
from flask import jsonify
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details


def error_response(status: int, code: str, message: str, details=None):
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return jsonify(body), status


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return error_response(err.status, err.code, err.message, err.details)

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        code = (err.name or "error").lower().replace(" ", "_")
        message = "Fichier trop volumineux." if err.code == 413 else (err.description or err.name)
        return error_response(err.code or 500, code, message)

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        app.logger.exception("Erreur inattendue")
        return error_response(500, "internal_error", "Erreur interne du serveur.")
