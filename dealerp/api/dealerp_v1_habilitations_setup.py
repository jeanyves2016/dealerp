import frappe


DOCTYPE = "DealERP Habilitation"


def create_doctype():

    if frappe.db.exists("DocType", DOCTYPE):
        print(f"[EXISTE] DocType : {DOCTYPE}")
        return

    doc = frappe.get_doc({
        "doctype": "DocType",
        "name": DOCTYPE,
        "module": "Dealerp",
        "custom": 1,
        "autoname": "field:user",

        "fields": [
            {
                "fieldname": "user",
                "label": "Utilisateur",
                "fieldtype": "Link",
                "options": "User",
                "reqd": 1,
                "unique": 1,
            },
            {
                "fieldname": "permissions_section",
                "label": "Habilitations DealERP",
                "fieldtype": "Section Break",
            },
            {
                "fieldname": "dashboard_logistique",
                "label": "Dashboard Gestion Logistique",
                "fieldtype": "Check",
                "default": "0",
            },
            {
                "fieldname": "reporting_operationnel",
                "label": "Reporting opérationnel",
                "fieldtype": "Check",
                "default": "0",
            },
            {
                "fieldname": "reporting_financier",
                "label": "Reporting financier",
                "fieldtype": "Check",
                "default": "0",
            },
        ],

        "permissions": [
            {
                "role": "System Manager",
                "read": 1,
                "write": 1,
                "create": 1,
                "delete": 1,
                "share": 1,
            }
        ],
    })

    doc.insert(ignore_permissions=True)

    print(f"[CRÉÉ] DocType : {DOCTYPE}")


def create_api():

    path = "/home/frappe/frappe-bench/apps/dealerp/dealerp/api/dealerp_v1_habilitations.py"

    content = '''import frappe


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
'''

    with open(path, "w") as f:
        f.write(content)

    print(f"[CRÉÉ] API : {path}")


def run():

    print("")
    print("=" * 90)
    print("DEALERP V1 — SYSTÈME CENTRAL D'HABILITATIONS")
    print("=" * 90)

    create_doctype()

    frappe.db.commit()

    create_api()

    frappe.clear_cache()

    print("")
    print("===== TERMINÉ =====")
    print("DocType :", DOCTYPE)
    print("API     : dealerp.api.dealerp_v1_habilitations")


if __name__ == "__main__":
    run()
