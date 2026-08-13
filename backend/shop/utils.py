def to_camel_case(snake_str: str) -> str:
    parts = snake_str.split("_")
    return parts[0] + "".join(word.capitalize() for word in parts[1:])


def camelize(data):
    if isinstance(data, list):
        return [camelize(item) for item in data]
    if isinstance(data, dict):
        return {to_camel_case(key): camelize(value) for key, value in data.items()}
    return data
