from pydantic import HttpUrl, TypeAdapter

url_adapter = TypeAdapter(HttpUrl)


def validate_origins(origins: list[str]) -> list[str]:

    validated_origins = []

    for origin in origins:

        url = url_adapter.validate_python(origin)

        if (
            url.path not in ("", "/", None)
            or url.query is not None
            or url.fragment is not None
            or url.username is not None
            or url.password is not None
            or "*" in origin
        ):
            raise ValueError(f"Invalid origin: {origin}")

        normalized_origin = str(url).rstrip("/")

        if normalized_origin not in validated_origins:
            validated_origins.append(normalized_origin)

    return validated_origins
