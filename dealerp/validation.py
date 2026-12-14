import frappe



def validate_invoice_analytic_link(invoice):
    """Interdit de rattacher une facture à une Expédition et une Prestation."""
    expedition = invoice.get("custom_expedition_shipment")
    prestation = invoice.get("custom_prestation")

    if expedition and prestation:
        frappe.throw(
            "Une facture ne peut pas être rattachée simultanément "
            "à une Expédition et à une Prestation. "
            "Veuillez choisir un seul rattachement analytique."
        )


def validate_same_company(invoice, expedition):

    if not expedition:
        return

    expedition_company = frappe.db.get_value(
        "Expedition",
        expedition,
        "custom_société"
    )

    if expedition_company and expedition_company != invoice.company:
        frappe.throw(
            f"""
La société de la facture ({invoice.company})
est différente de celle de l'expédition
({expedition_company}).

Veuillez corriger cette incohérence.
"""
        )


def validate_invoice_reference(invoice):
    """Vérifie les rattachements facultatifs à la Prestation et à l'Expédition."""
    dossier = invoice.get("custom_dossier")
    expedition = invoice.get("custom_expedition_shipment")
    prestation = invoice.get("custom_prestation")

    if prestation:
        prestation_dossier = frappe.db.get_value(
            "Prestation", prestation, "dossier"
        )
        if not prestation_dossier:
            frappe.throw(
                "La Prestation sélectionnée n'est rattachée à aucun Dossier."
            )
        if prestation_dossier != dossier:
            frappe.throw(
                "La Prestation sélectionnée appartient à un autre Dossier."
            )

    if expedition:
        expedition_dossier = frappe.db.get_value(
            "Expedition", expedition, "deal_dossier"
        )
        if not expedition_dossier:
            frappe.throw(
                "L'Expédition sélectionnée n'est rattachée à aucun Dossier."
            )
        if expedition_dossier != dossier:
            frappe.throw(
                "L'Expédition sélectionnée appartient à un autre Dossier."
            )


def validate_invoice_prestation_lines(invoice):
    """
    Vérifie la cohérence des lignes de facture avec la Prestation Ligne.

    Une ligne de facture peut être partielle : la quantité n'est donc
    volontairement pas comparée à celle de la Prestation Ligne.
    """

    prestation = invoice.get("custom_prestation")
    dossier = invoice.get("custom_dossier")

    for row in invoice.get("items") or []:
        prestation_ligne = row.get("custom_prestation_ligne")

        if not prestation_ligne:
            continue

        ligne = frappe.db.get_value(
            "Prestation Ligne",
            prestation_ligne,
            ["prestation", "item"],
            as_dict=True,
        )

        if not ligne:
            frappe.throw(
                f"La Prestation Ligne {prestation_ligne} "
                "n'existe pas."
            )

        if ligne.prestation != prestation:
            frappe.throw(
                f"La ligne de facture {row.idx} "
                "ne correspond pas à la Prestation de la facture."
            )

        prestation_dossier = frappe.db.get_value(
            "Prestation",
            ligne.prestation,
            "dossier",
        )

        if prestation_dossier != dossier:
            frappe.throw(
                f"La Prestation Ligne {prestation_ligne} "
                "n'appartient pas au Dossier de la facture."
            )

        if row.item_code and ligne.item and row.item_code != ligne.item:
            frappe.throw(
                f"La ligne de facture {row.idx} utilise l'article "
                f"{row.item_code}, alors que la Prestation Ligne "
                f"utilise {ligne.item}."
            )
