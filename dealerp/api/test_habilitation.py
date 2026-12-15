import frappe

@frappe.whitelist()
def check_test_user():
    user = "test@dealtonsite.ci"

    data = frappe.db.get_value(
        "DealERP Habilitation",
        {"user": user},
        [
            "dashboard_logistique",
            "reporting_operationnel",
            "reporting_financier",
        ],
        as_dict=True,
    )

    return {
        "user": user,
        "habilitation": data,
        "dashboard_logistique": bool(
            data and data.get("dashboard_logistique")
        ),
    }
