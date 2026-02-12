import difflib
import pandas as pd

def normalize_str(s):
    """Normalize string: strip whitespace, uppercase"""
    if s is None or pd.isna(s):
        return ""
    return str(s).strip().upper()

def find_id_by_name(ref_list, name, fuzzy_threshold=0.8, match_fields=None):
    """
    Flexible matcher for general fields:
      - exact match against candidate fields (configurable via match_fields)
      - case-insensitive, trimmed
      - fallback: fuzzy match on the 'name' field with difflib (threshold 0.8 default)
    
    Args:
        ref_list: List of dictionaries containing reference data
        name: Value to search for
        fuzzy_threshold: Minimum similarity score for fuzzy matching (0.0-1.0)
        match_fields: List of field names to check for exact match. 
                     If None, uses default: ("name", "code", "value1", "shortname", "value", "display", "value1_display")
                     For category matching, use: ("name",) to match only by name
    
    Returns id or None.
    """
    if not name or pd.isna(name):
        return None

    target = normalize_str(name)
    if not target:  # empty after normalization
        return None

    # Default fields if not specified
    if match_fields is None:
        match_fields = ("name", "code", "value1", "shortname", "value", "display", "value1_display")
    
    # Exact matches - check specified fields only
    for item in ref_list:
        for key in match_fields:
            val = item.get(key, "")
            if normalize_str(val) == target:
                return item.get("id")

    # Fuzzy match on 'name' field if no exact match
    names = []
    for it in ref_list:
        # For fuzzy matching, always use 'name' field first, then fallback to other fields
        name_val = it.get("name") or it.get("value1") or it.get("code") or ""
        normalized = normalize_str(name_val)
        if normalized:
            names.append((normalized, it))
    
    if not names:
        return None
    
    name_strings = [n[0] for n in names]
    matches = difflib.get_close_matches(target, name_strings, n=1, cutoff=fuzzy_threshold)
    
    if matches:
        best = matches[0]
        for normalized, item in names:
            if normalized == best:
                return item.get("id")
    
    return None