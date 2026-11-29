import re
import unicodedata


def normalize(text):
    """minúsculas, sin tildes, espacios simples."""
    if text is None:
        return ""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"\s+", " ", text.lower())
    return text.strip()


def split_list(value):
    """Convierte 'a; b | c' o una lista en ['a', 'b', 'c']."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        items = value
    else:
        items = re.split(r"[;|\n]", str(value))
    return [str(i).strip() for i in items if str(i).strip()]


def to_number(value):
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return value
    s = str(value).strip().replace("S/", "").replace("s/", "").replace(" ", "")
    # 1.200,50 -> 1200.50 ; 1,200 -> 1200
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "." if len(s.split(",")[-1]) != 3 else "")
    try:
        n = float(s)
    except ValueError:
        return None
    return int(n) if n.is_integer() else n


def contains_any(norm_text, keywords):
    """keywords ya normalizadas; coincidencia por palabra/frase completa."""
    found = []
    for kw in keywords:
        if re.search(r"(?<![a-z0-9])" + re.escape(kw), norm_text):
            found.append(kw)
    return found
