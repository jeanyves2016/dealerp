import frappe
from frappe.utils import flt


def get_base_amount(rule):
    """Retourne la base financière HT d'une règle."""

    if not rule.base_item:
        return 0

    if not rule.get("article_concerne"):
        if rule.base_type == "Prestation":
            return flt(
                frappe.db.get_value(
                    "Prestation",
                    rule.base_item,
                    "invoiced_revenue"
                )
            )

        return 0

    if rule.base_type == "Prestation":
        filters = {
            "prestation": rule.base_item,
            "item": rule.article_concerne,
        }

    else:
        return 0

    lignes = frappe.get_all(
        "Prestation Ligne",
        filters=filters,
        fields=["name"],
    )

    if not lignes:
        return 0

    total = 0

    for ligne in lignes:
        total += flt(
            frappe.db.sql("""
                SELECT COALESCE(SUM(sii.net_amount), 0)
                FROM `tabSales Invoice Item` sii
                INNER JOIN `tabSales Invoice` si
                    ON si.name = sii.parent
                WHERE si.docstatus = 1
                  AND sii.custom_prestation_ligne = %s
            """, ligne.name)[0][0]
        )

    return flt(total)


def calculate_rule(rule):
    """Calcule le montant d'une règle de facturation."""

    base = get_base_amount(rule)

    if rule.calculation_type == "Pourcentage":
        montant = base * flt(rule.percentage) / 100

    elif rule.calculation_type == "Montant fixe":
        montant = flt(rule.fixed_amount)

    else:
        return {
            "ok": False,
            "message": f"Type de calcul inconnu : {rule.calculation_type}"
        }

    if rule.minimum_amount and montant < flt(rule.minimum_amount):
        montant = flt(rule.minimum_amount)

    if rule.maximum_amount and montant > flt(rule.maximum_amount):
        montant = flt(rule.maximum_amount)

    return {
        "ok": True,
        "rule": rule.name,
        "target_item": rule.target_item,
        "base_type": rule.base_type,
        "base_reference": rule.base_item,
        "base": base,
        "percentage": flt(rule.percentage),
        "montant": montant,
    }


def get_billing_rules_for_reference(base_type, base_name):
    """Retourne les règles actives liées à une Prestation."""

    return frappe.get_all(
        "Deal Billing Rule",
        filters={
            "is_active": 1,
            "base_type": base_type,
            "base_item": base_name,
        },
        fields=[
            "name",
            "target_item",
            "calculation_type",
            "base_type",
            "base_item",
            "percentage",
            "fixed_amount",
            "minimum_amount",
            "maximum_amount",
            "article_concerne",
        ],
    )


@frappe.whitelist()
def calculate_honoraires(base_type, base_name):
    """Calcule les honoraires applicables à une Prestation."""

    rules = get_billing_rules_for_reference(
        base_type,
        base_name
    )

    result = []

    for rule_data in rules:
        rule = frappe._dict(rule_data)
        calculation = calculate_rule(rule)

        if calculation.get("ok") and calculation["montant"] > 0:
            result.append({
                "item_code": calculation["target_item"],
                "qty": 1,
                "rate": calculation["montant"],
                "billing_rule": calculation["rule"],
                "base_type": calculation["base_type"],
                "base_reference": calculation["base_reference"],
                "article_concerne": rule.get("article_concerne"),
            })

    return result

@frappe.whitelist()
def create_honoraires_prestation_ligne(prestation, item_code, montant, expedition=None):
    if not prestation or not frappe.db.exists("Prestation", prestation):
        frappe.throw("La Prestation sélectionnée n'existe pas.")

    if not item_code or not frappe.db.exists("Item", item_code):
        frappe.throw("L'article d'honoraire sélectionné n'existe pas.")

    if expedition:
        prestation_dossier = frappe.db.get_value(
            "Prestation",
            prestation,
            "dossier",
        )
        expedition_dossier = frappe.db.get_value(
            "Expedition",
            expedition,
            "deal_dossier",
        )

        if not expedition_dossier or prestation_dossier != expedition_dossier:
            frappe.throw(
                "L'Expédition et la Prestation doivent appartenir au même Dossier."
            )

    ligne = frappe.get_doc({
        "doctype": "Prestation Ligne",
        "prestation": prestation,
        "item": item_code,
        "nature": "Honoraire",
        "refacturable": 1,
        "expedition": expedition,
        "qty": 1,
        "vente_unitaire_prevue": montant,
    })

    ligne.insert()

    return ligne.name

