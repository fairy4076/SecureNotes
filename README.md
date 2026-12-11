# SecureNotes
![Pipeline](https://github.com/fairy4076/SecureNotes/actions/workflows/pipeline.yml/badge.svg)
A small notes API with a DevSecOps pipeline: tests, Bandit, pip-audit, Gitleaks and Trivy.

## Run
    docker build -t securenotes .
    docker run -p 127.0.0.1:8000:8000 securenotes

## API
- `POST /register`, `POST /login`: JSON `name`, `password`; login returns a token
- `POST /notes` (JSON `body`), `GET /notes/<id>`: send `Authorization: Bearer <token>`

## Security controls
Hashed passwords, parameterised SQL, per-user access checks, input and size limits, non-root container.

## Known limitations
No rate limiting, tokens do not expire and are stored unhashed, no TLS (use a reverse proxy).
