def validate_invoice_data(data: dict, existing_invoice_numbers: set = None) -> dict:
    """Validate extracted invoice fields, check calculations, and flag records needing manual review."""
    errors = []
    warnings = []
    existing_invoice_numbers = existing_invoice_numbers or set()

    # 1. Check required fields
    required_fields = ["invoice_number", "invoice_date", "supplier_name", "total"]
    for field in required_fields:
        if data.get(field) is None or str(data.get(field)).strip() == "":
            errors.append(f"Missing required field: {field}")

    # 2. Check duplicate invoice number
    inv_num = data.get("invoice_number")
    if inv_num and str(inv_num).strip() in existing_invoice_numbers:
        errors.append(f"Duplicate invoice number detected: {inv_num}")

    # 3. Validate numeric values (must not be negative)
    subtotal = data.get("subtotal")
    tax = data.get("tax")
    total = data.get("total")

    for label, val in [("subtotal", subtotal), ("tax", tax), ("total", total)]:
        if val is not None:
            try:
                num_val = float(val)
                if num_val < 0:
                    errors.append(f"Invalid negative value for {label}: {val}")
            except (ValueError, TypeError):
                errors.append(f"Non-numeric value for {label}: {val}")

    # 4. Check subtotal + tax == total
    if subtotal is not None and tax is not None and total is not None:
        try:
            expected_total = round(float(subtotal) + float(tax), 2)
            actual_total = round(float(total), 2)
            if abs(expected_total - actual_total) > 0.05:
                errors.append(
                    f"Total mismatch: subtotal ({subtotal}) + tax ({tax}) = {expected_total}, but total is {actual_total}"
                )
        except (ValueError, TypeError):
            pass

    # 5. Check sum of line items vs subtotal (if available)
    line_items = data.get("line_items") or []
    if line_items and subtotal is not None:
        try:
            items_sum = 0.0
            for item in line_items:
                lt = item.get("line_total")
                if lt is not None:
                    items_sum += float(lt)
            items_sum = round(items_sum, 2)
            actual_subtotal = round(float(subtotal), 2)
            if items_sum > 0 and abs(items_sum - actual_subtotal) > 0.05:
                warnings.append(
                    f"Line items sum ({items_sum}) does not match subtotal ({actual_subtotal})"
                )
        except (ValueError, TypeError):
            warnings.append("Could not verify line items sum due to invalid numeric values.")

    is_valid = len(errors) == 0
    needs_manual_review = len(errors) > 0 or len(warnings) > 0

    return {
        "is_valid": is_valid,
        "needs_manual_review": needs_manual_review,
        "errors": errors,
        "warnings": warnings,
    }