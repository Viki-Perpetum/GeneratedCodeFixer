"""
NIS2 Article 21(2)(e) - Security in Network and Information Systems
NIS2 Article 21(2)(i) - Secured Communications

Requires: network security controls, access restrictions,
rate limiting, and secure communication channels.

Status in Project1: Several gaps.
"""


def test_database_port_not_exposed(project, docker_compose):
    """
    NIS2 Art.21(2)(e): Database must not be directly accessible from outside Docker network.
    Port 5432 exposed on localhost allows bypassing Kong API gateway.
    """
    assert "5432:5432" not in docker_compose, (
        "FAIL [NIS2 Art.21(2)(e)]: PostgreSQL port 5432 is exposed publicly. "
        "Remove the ports mapping from the 'db' service in docker-compose.yml."
    )


def test_studio_not_exposed_in_production(project, docker_compose):
    """
    Supabase Studio (port 3000) exposes full database admin UI.
    Must be disabled or restricted in production.
    """
    if "3000:3000" in docker_compose:
        # Check if there's a profile or condition making it dev-only
        assert "profiles:" in docker_compose or "STUDIO_" in docker_compose, (
            "FAIL [NIS2 Art.21(2)(e)]: Supabase Studio (port 3000) is exposed. "
            "Restrict Studio to development only using Docker Compose profiles."
        )


def test_rate_limiting_configured(project, kong_config):
    """
    NIS2 Art.21(2)(e): Rate limiting must be configured to prevent DoS and brute-force.
    Kong rate-limiting plugin should be active.
    """
    assert "rate-limiting" in kong_config or "rate_limiting" in kong_config, (
        "FAIL [NIS2 Art.21(2)(e)]: No rate limiting configured in Kong. "
        "Add the rate-limiting plugin to Kong routes."
    )


def test_security_headers_present(project, static_config):
    """
    NIS2 Art.21(2)(i): Secure communication requires proper HTTP security headers.
    """
    headers = static_config.get("globalHeaders", {})

    missing = []
    if "X-Frame-Options" not in headers:
        missing.append("X-Frame-Options (prevents clickjacking)")
    if "X-Content-Type-Options" not in headers:
        missing.append("X-Content-Type-Options (prevents MIME sniffing)")
    if "Strict-Transport-Security" not in headers:
        missing.append("Strict-Transport-Security (enforces HTTPS)")

    assert not missing, (
        f"FAIL [NIS2 Art.21(2)(i)]: Missing security headers: {', '.join(missing)}"
    )


def test_cors_not_wildcard(project, static_config):
    """CORS must not allow all origins (*) — restrict to known domains."""
    headers = static_config.get("globalHeaders", {})
    cors = headers.get("Access-Control-Allow-Origin", "")
    assert cors != "*", (
        "FAIL [NIS2 Art.21(2)(i)]: CORS allows all origins (*). "
        "Restrict to specific allowed domains."
    )


def test_api_routes_not_publicly_open(project, static_config):
    """
    API routes must not be universally open to anonymous access.
    Current config allows anonymous access to all /api/* routes.
    """
    routes = static_config.get("routes", [])
    for route in routes:
        if route.get("route") == "/api/*":
            allowed = route.get("allowedRoles", [])
            assert "anonymous" not in allowed, (
                "FAIL [NIS2 Art.21(2)(e)]: /api/* allows anonymous access in staticwebapp.config.json. "
                "Restrict API routes to authenticated roles only."
            )


def test_content_security_policy_present(project, static_config):
    """A Content Security Policy header must be configured."""
    headers = static_config.get("globalHeaders", {})
    has_csp = any("content-security-policy" in k.lower() for k in headers)
    assert has_csp, (
        "FAIL [NIS2 Art.21(2)(i)]: No Content-Security-Policy header configured. "
        "CSP is essential to prevent XSS attacks."
    )
