import frappe


def get_habilitation(user=None):

    user = user or frappe.session.user

    if not user or user == "Guest":
        return None

    return frappe.db.get_value(
        "DealERP Habilitation",
        {"user": user},
        [
            "dashboard_logistique",
            "reporting_operationnel",
            "reporting_financier",
        ],
        as_dict=True,
    )


def has_permission(permission, user=None):

    data = get_habilitation(user)

    if not data:
        return False

    mapping = {
        "DASHBOARD_LOGISTIQUE": "dashboard_logistique",
        "REPORTING_OPERATIONNEL": "reporting_operationnel",
        "REPORTING_FINANCIER": "reporting_financier",
    }

    fieldname = mapping.get(permission)

    if not fieldname:
        return False

    return bool(data.get(fieldname))


@frappe.whitelist()
def get_my_habilitations():

    data = get_habilitation()

    return {
        "dashboard_logistique": bool(
            data and data.get("dashboard_logistique")
        ),
        "reporting_operationnel": bool(
            data and data.get("reporting_operationnel")
        ),
        "reporting_financier": bool(
            data and data.get("reporting_financier")
        ),
    }
