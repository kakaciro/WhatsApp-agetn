import json
import os
import phonenumbers

_lid_to_phone: dict[str, str] | None = None


def _load_lid_mappings(auth_dir: str = "baileys-sidecar/auth_info") -> dict[str, str]:
    mapping: dict[str, str] = {}
    if not os.path.isdir(auth_dir):
        return mapping
    for fname in os.listdir(auth_dir):
        if fname.startswith("lid-mapping-") and fname.endswith("_reverse.json"):
            lid = fname[len("lid-mapping-"):-len("_reverse.json")]
            try:
                with open(os.path.join(auth_dir, fname)) as f:
                    phone = json.load(f)
                mapping[lid] = f"+{phone}"
            except (json.JSONDecodeError, OSError):
                pass
    return mapping


def resolve_lid(phone: str, auth_dir: str = "baileys-sidecar/auth_info") -> str:
    global _lid_to_phone
    if "@lid" not in phone:
        return phone
    lid_part = phone.replace("@lid", "").replace("+", "")
    if _lid_to_phone is None:
        _lid_to_phone = _load_lid_mappings(auth_dir)
    return _lid_to_phone.get(lid_part, phone)


def normalize_phone(phone: str, default_region: str = "CN") -> str:
    phone = resolve_lid(phone)
    try:
        parsed = phonenumbers.parse(phone, default_region)
        if not phonenumbers.is_valid_number(parsed):
            return phone
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except phonenumbers.NumberParseException:
        return phone
